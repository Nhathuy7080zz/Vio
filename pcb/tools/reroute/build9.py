"""Router output + power board -> board with tracks. Lines that end on a pad are moved onto the exact pad centre.
usage: kicad-python build9.py pw.kicad_pcb in9.txt routes.txt out.kicad_pcb"""
import sys, pcbnew
from pcbnew import FromMM as mm, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1]); G = .05; LAY = [pcbnew.F_Cu, pcbnew.B_Cu]
names, pads = {}, []
for l in open(sys.argv[2]):
    t = l.split()
    if t[0] == 'N': names[int(t[1])] = t[2].replace('~', ' ')
    elif t[0] == 'P': pads.append((float(t[3]), float(t[4])))
NET = {n.GetNetname().split('/')[-1]: n for n in b.GetNetInfo().NetsByNetcode().values()}
V = lambda x, y: VECTOR2I(mm(round(x, 4)), mm(round(y, 4)))


def lines(v):
    """vertices -> points and [layer, direction, offset] per segment; direction 0 H, 1 diagonal down, 2 V, 3 diagonal up; None marks a via"""
    P = [(l, x * G, y * G) for l, x, y in v]
    seg = []
    for p, q in zip(P, P[1:]):
        if p[0] != q[0]: seg.append(None); continue
        dx, dy = round((q[1] - p[1]) / G), round((q[2] - p[2]) / G)
        d = 0 if dy == 0 else 2 if dx == 0 else 1 if (dx > 0) == (dy > 0) else 3
        seg.append([p[0], d, OFF[d](p[1], p[2])])
    return P, seg


OFF = {0: lambda x, y: y, 2: lambda x, y: x, 1: lambda x, y: y - x, 3: lambda x, y: y + x}
on = lambda p, s: {0: (p[1], s[2]), 2: (s[2], p[2]), 1: (p[1], p[1] + s[2]), 3: (p[1], s[2] - p[1])}[s[1]]


def cross(s, t):
    """intersection of two lines of different direction"""
    A = {0: (0, 1), 2: (1, 0), 1: (-1, 1), 3: (1, 1)}; a, c = A[s[1]], A[t[1]]; D = a[0] * c[1] - a[1] * c[0]
    return ((s[2] * c[1] - a[1] * t[2]) / D, (a[0] * t[2] - s[2] * c[0]) / D)


def solve(v, a, c):
    P, seg = lines(v); real = [s for s in seg if s]
    if not real: return [], [p[1:] for p in P[:1]]
    # consecutive lines of the same direction, also through a via, share one offset
    grp = [[real[0]]]
    for s in real[1:]: grp[-1].append(s) if s[1] == grp[-1][-1][1] else grp.append([s])
    if a:
        o = OFF[grp[0][0][1]](*a)
        for s in grp[0]: s[2] = o
    if c and (len(grp) > 1 or not a):
        o = OFF[grp[-1][0][1]](*c)
        for s in grp[-1]: s[2] = o
    pts = []
    for i, p in enumerate(P):
        before = next((s for s in reversed(seg[:i]) if s), None); after = next((s for s in seg[i:] if s), None)
        if before is None: q = a or on(p, after)
        elif after is None: q = c if c and i == len(P) - 1 else on(p, before)
        elif before[1] != after[1]: q = cross(before, after)
        else: q = on(p, before)
        pts.append((p[0], *q))
    if a and pts[0][1:] == tuple(a) and len(pts) > 1 and pts[1][0] != pts[0][0]: pts.insert(1, pts[0])
    T = [(p[0], p[1:], q[1:]) for p, q in zip(pts, pts[1:]) if p[0] == q[0]]; W = [p[1:] for p, q in zip(pts, pts[1:]) if p[0] != q[0]]
    return T, W


def centre(p, e):
    """grid point of the pad centre, on the exit line that ends at e"""
    x, y = round(p[0] / G), round(p[1] / G); dx, dy = e[1] - x, e[2] - y
    if abs(dx) <= 1 < abs(dy): return e[1], y
    if abs(dy) <= 1 < abs(dx): return x, e[2]
    k = min(abs(dx), abs(dy)); return (e[1] - (k if dx > 0 else -k), e[2] - (k if dy > 0 else -k))


def tidy(v):
    o = []
    for p in v:
        if o and p == o[-1]: continue
        if len(o) > 1 and o[-1][0] == o[-2][0] == p[0]:
            u, w = (o[-1][1] - o[-2][1], o[-1][2] - o[-2][2]), (p[1] - o[-1][1], p[2] - o[-1][2])
            if u[0] * w[1] == u[1] * w[0] and u[0] * w[0] + u[1] * w[1] > 0: o.pop()
        o.append(p)
    return o


nt = nv = 0
for l in open(sys.argv[3]):
    t = l.split(); net = NET[names[int(t[2])]]; w = float(t[4]); pa, pb, n = int(t[5]), int(t[6]), int(t[7]); q = list(map(int, t[8:])); v = [tuple(q[3 * k:3 * k + 3]) for k in range(n)]
    a, c = (pads[pa] if pa >= 0 else None), (pads[pb] if pb >= 0 else None)
    # the straight exit from the pad centre is part of the path
    if a: v = [(v[0][0], *centre(a, v[0]))] + v
    if c: v = v + [(v[-1][0], *centre(c, v[-1]))]
    v = tidy(v); T, W = solve(v, a, c)
    for lay, p, r in T:
        if abs(p[0] - r[0]) + abs(p[1] - r[1]) < 1e-3: continue
        k = pcbnew.PCB_TRACK(b); k.SetStart(V(*p)); k.SetEnd(V(*r)); k.SetWidth(mm(w)); k.SetLayer(LAY[lay]); k.SetNet(net); b.Add(k); nt += 1
    for x, y in W:
        k = pcbnew.PCB_VIA(b); k.SetPosition(V(x, y)); k.SetWidth(mm(.45)); k.SetDrill(mm(.2)); k.SetNet(net); b.Add(k); nv += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[4], b); print('segments', nt, 'vias', nv)
