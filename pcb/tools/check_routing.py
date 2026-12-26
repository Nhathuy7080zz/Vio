"""Routing style check of a finished board: the rules of docs/07_pcb_routing_rules.md that DRC does not know.
usage: kicad-python check_routing.py board.kicad_pcb [-v]"""
import sys, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; verbose = '-v' in sys.argv
LAY = {pcbnew.F_Cu: 'F.Cu', pcbnew.In1_Cu: 'In1.Cu', pcbnew.In2_Cu: 'In2.Cu', pcbnew.B_Cu: 'B.Cu'}
xy = lambda p: (mm(p.x), mm(p.y)); short = lambda n: n.split('/')[-1]
T = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']; ARC = [t for t in b.GetTracks() if t.GetClass() == 'PCB_ARC']; VI = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']; PADS = [(f, p) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()]
bad = collections.defaultdict(list); key = lambda t, p: (t.GetNetname(), t.GetLayer(), round(p[0], 2), round(p[1], 2))
PLANE = ('GND', '+3V3')

# 1. directions
for t in T:
    a, c = xy(t.GetStart()), xy(t.GetEnd()); dx, dy = abs(a[0] - c[0]), abs(a[1] - c[1])
    if min(dx, dy) > .004 and abs(dx - dy) > .004: bad['1 angle other than 0/45/90'].append((short(t.GetNetname()), LAY[t.GetLayer()], *[round(v, 2) for v in a + c]))
for t in ARC: bad['1 curved track'].append((short(t.GetNetname()), *xy(t.GetStart())))
# 2. joints of two or more segments
J = collections.defaultdict(list)
for t in T:
    a, c = xy(t.GetStart()), xy(t.GetEnd()); L = math.dist(a, c)
    if L < .005: continue
    J[key(t, a)].append((math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), L, t)); J[key(t, c)].append((math.degrees(math.atan2(a[1] - c[1], a[0] - c[0])), L, t))
BYNET = collections.defaultdict(list)
for f, p in PADS: BYNET[p.GetNetname()].append((f, p))
inpad = lambda net, lay, x, y: any(p.IsOnLayer(lay) and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))) for _, p in BYNET[net])
bends = 0
for (net, lay, x, y), e in J.items():
    if len(e) < 2: continue
    for i in range(len(e)):
        for j in range(i):
            d = abs((e[i][0] - e[j][0] + 180) % 360 - 180)
            if d < 89 and not inpad(net, lay, x, y): bad['2 corner sharper than 90'].append((short(net), LAY[lay], x, y, round(d)))
            if len(e) == 2 and d < 179: bends += 1
            if len(e) == 2 and 89 < d < 91 and not inpad(net, lay, x, y): bad['2 square corner without a 45 chamfer'].append((short(net), LAY[lay], x, y))
# 3. stair steps
N = collections.defaultdict(list)
for t in T: N[t.GetNetname(), t.GetLayer()].append(t)
for (net, lay), ts in N.items():
    nxt = collections.defaultdict(list)
    for t in ts:
        for p in (xy(t.GetStart()), xy(t.GetEnd())): nxt[round(p[0], 2), round(p[1], 2)].append(t)
    for t in ts:
        L = mm(t.GetLength())
        if L < .18:
            ends = [nxt[round(p[0], 2), round(p[1], 2)] for p in (xy(t.GetStart()), xy(t.GetEnd()))]
            if all(len(e) == 2 for e in ends) and not any(inpad(net, lay, *xy(p)) for p in (t.GetStart(), t.GetEnd())): bad['3 step shorter than 0.18 mm between two bends'].append((short(net), LAY[lay], *[round(v, 2) for v in xy(t.GetStart())], round(L, 2)))
# 4. pad exits: a track that ends in an SMD pad starts at its centre line and leaves along an axis
for f, p in PADS:
    c = xy(p.GetPosition()); w, h = mm(p.GetSizeX()), mm(p.GetSizeY()); ang = round(p.GetOrientationDegrees()) % 180
    if ang == 90: w, h = h, w
    if p.HasHole() or p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE: continue
    for t in N[p.GetNetname(), pcbnew.F_Cu] + N[p.GetNetname(), pcbnew.B_Cu]:
        if not p.IsOnLayer(t.GetLayer()): continue
        ends = [xy(t.GetStart()), xy(t.GetEnd())]
        for a, o in (ends, ends[::-1]):
            if abs(a[0] - c[0]) < w / 2 - .01 and abs(a[1] - c[1]) < h / 2 - .01:
                dx, dy = o[0] - a[0], o[1] - a[1]
                if abs(o[0] - c[0]) < w / 2 and abs(o[1] - c[1]) < h / 2: continue
                name = f"{f.GetReference()}.{p.GetNumber()}"
                if abs(dx) > .004 and abs(dy) > .004: bad['4 leaves a pad at an angle'].append((name, short(p.GetNetname()), LAY[t.GetLayer()]))
                elif min(abs(a[0] - c[0]) if abs(dx) < .005 else 9, abs(a[1] - c[1]) if abs(dy) < .005 else 9) > .03: bad['4 leaves a pad off its centre line'].append((name, short(p.GetNetname()), round(a[0] - c[0], 3), round(a[1] - c[1], 3)))
                elif max(w, h) > 1.3 * min(w, h) and (abs(dx) > abs(dy)) != (w > h) and short(p.GetNetname()) not in PLANE: bad['4 leaves a long pad across its short axis'].append((name, short(p.GetNetname())))
# 5. vias
P = [(xy(v.GetPosition()), v.GetNetname(), v) for v in VI]
for (x, y), net, v in P:
    r = mm(v.GetWidth(pcbnew.F_Cu)) / 2
    for f, p in PADS:
        if p.HasHole(): continue
        c = xy(p.GetPosition())
        if abs(c[0] - x) > 5 or abs(c[1] - y) > 5: continue
        w, h = mm(p.GetBoundingBox().GetWidth()), mm(p.GetBoundingBox().GetHeight()); d = math.dist(c, (x, y)) - w / 2 if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else math.hypot(max(0, abs(x - c[0]) - w / 2), max(0, abs(y - c[1]) - h / 2))
        if d < r - .001: bad['5 via touches an SMD pad'].append((f"{f.GetReference()}.{p.GetNumber()}", short(net), round(x, 2), round(y, 2)))
al = sum(any(u is not v and (abs(q[0] - p[0]) < .011 and abs(q[1] - p[1]) < 4 or abs(q[1] - p[1]) < .011 and abs(q[0] - p[0]) < 4) for q, _, u in P) for p, _, v in P)
# 6. signal copper on the inner layers
for t in T:
    if t.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu): bad['6 track on an inner layer'].append((short(t.GetNetname()), LAY[t.GetLayer()]))

L = collections.Counter(); D = collections.Counter()
for t in T:
    a, c = xy(t.GetStart()), xy(t.GetEnd()); l = math.dist(a, c); L[LAY[t.GetLayer()]] += l; D[LAY[t.GetLayer()], 'H' if abs(a[1] - c[1]) < .004 else 'V' if abs(a[0] - c[0]) < .004 else '45'] += l
sig = [v for _, n, v in P if short(n) not in PLANE]
print(f"vias {len(VI)} (ground {sum(short(n) == 'GND' for _, n, _ in P)}, +3V3 {sum(short(n) == '+3V3' for _, n, _ in P)}, other nets {len(sig)}), in a row or column with another via within 4 mm: {100 * al // max(1, len(VI))} %")
print('track length mm', round(sum(L.values())), {k: round(v) for k, v in sorted(L.items())}, 'segments', len(T), 'bends', bends)
for l in ('F.Cu', 'B.Cu'):
    s = sum(v for k, v in D.items() if k[0] == l) or 1; print(' ', l, {k[1]: f'{100 * v / s:.0f}%' for k, v in sorted(D.items()) if k[0] == l})
n = 0
for k in sorted(bad):
    n += len(bad[k]); print(f'{len(bad[k]):4d}  {k}')
    if verbose: [print('        ', *q) for q in bad[k][:200]]
print('RESULT', 'all routing rules met' if not n else f'{n} finding(s)')
