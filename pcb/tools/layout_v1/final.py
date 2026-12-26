"""placement + routes -> finished board: power copper, extra vias, planes. usage: kicad-python final.py place.csv route.out out.kicad_pcb"""
import sys, math, heapq, json, collections, numpy as np, pcbnew
from pcbnew import FromMM as mm, ToMM, VECTOR2I
PLACE, ROUTE, OUT = sys.argv[1:4]
sys.argv = [sys.argv[0], 'vio.net', PLACE, OUT]
import base; base.main()
from pre import PRE, USB_ISLAND
b = pcbnew.LoadBoard(OUT); F, I1, I2, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu; LAY = [F, I1, I2, B]
nets = {n.GetNetname(): n for n in b.GetNetInfo().NetsByNetcode().values()}; short = lambda n: n.split('/')[-1]; full = {short(n): n for n in nets}
V = lambda x, y: VECTOR2I(mm(round(float(x), 3)), mm(round(float(y), 3))); VIAS = ((0.45, 0.2), (0.6, 0.3))
def track(net, lay, x1, y1, x2, y2, w):
    if (x1, y1) == (x2, y2): return
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(LAY[lay]); t.SetNet(nets[net]); b.Add(t)
def via(net, x, y, k):
    t = pcbnew.PCB_VIA(b); t.SetPosition(V(x, y)); t.SetWidth(mm(VIAS[k][0])); t.SetDrill(mm(VIAS[k][1])); t.SetNet(nets[net]); b.Add(t)
for l in open(ROUTE):
    t = l.split(); n = t[1].replace('~', ' ')
    if t[0] == 'V': via(n, float(t[2]), float(t[3]), int(t[4]))
    else: track(n, int(t[2]), *map(float, t[3:8]))
for q in PRE:
    if q[0] == 'V': via(q[1], *q[2:5])
    else: track(q[1], *q[2:8])

# ------------------------------------------------------------------ power copper
HEAVY = {'U8_SW': (0, 0), 'U9_SW': (0, 0), 'U10_SW': (0, 0), 'BAT-': (1.1, 1.3), 'BAT+': (1.1, 1.3), 'PROT_D': (1.0, 1.3), 'VSYS': (1.1, 1.3), 'VSW': (1.1, 1.4), '5V_S_BOOST': (.9, 1.0), '+5V_S': (.8, 1.1),
         '+5V_L': (.9, 1.0), '3V3_BUCK': (.9, 1.0), 'VIN5': (.7, .9), 'VBUS': (.6, .7), 'DOCK_5V': (.7, .7), '+1V2_CAM': (.4, .3), 'AUD_3V3': (.4, .3), 'MOTOR_L_P': (.3, .3), 'MOTOR_L_N': (.3, .3), 'MOTOR_R_P': (.3, .3), 'MOTOR_R_N': (.3, .3)}
TR = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']; VI = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']; PADS = [p for f in b.GetFootprints() for p in f.Pads()]
def poly_of(net, lay, r, padr=.35):
    P = pcbnew.SHAPE_POLY_SET()
    for t in TR:
        if t.GetLayer() == lay and t.GetNetname() == net and ToMM(t.GetWidth()) >= .24: t.TransformShapeToPolygon(P, lay, mm(r), mm(.02), pcbnew.ERROR_INSIDE)
    if P.OutlineCount() or lay != I1:
        for p in PADS:
            if p.GetNetname() == net and p.IsOnLayer(lay) and (lay != I1 or not p.HasHole()): p.TransformShapeToPolygon(P, lay, mm(min(r, padr)), mm(.02), pcbnew.ERROR_INSIDE)
    P.Simplify(); return P
def rectp(x0, y0, x1, y1):
    P = pcbnew.SHAPE_POLY_SET(); P.NewOutline(); [P.Append(mm(x), mm(y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; return P
EDGE = rectp(.35, .35, 57.65, 38.65)
polys = {}   # (net, layer) -> polygon
for k, (ro, ri) in HEAVY.items():
    n = full[k]
    for lay, r in ((F, ro), (B, ro), (I1, ri)):
        if not r: continue
        P = poly_of(n, lay, r); P.BooleanIntersection(EDGE)
        if P.OutlineCount(): polys[n, lay] = P

# keep the +3V3 plane on In1 whole: every 3V3 via and hole must still reach the main island past the widened power copper
G = .1; NX, NY = 581, 391
def raster(items):   # items: (x1,y1,x2,y2,halfwidth)
    a = np.zeros((NY, NX), bool)
    for x1, y1, x2, y2, h in items:
        i0, i1, j0, j1 = max(0, int((min(y1, y2) - h) / G)), min(NY, int((max(y1, y2) + h) / G) + 2), max(0, int((min(x1, x2) - h) / G)), min(NX, int((max(x1, x2) + h) / G) + 2)
        if i0 >= i1 or j0 >= j1: continue
        Y, X = np.mgrid[i0:i1, j0:j1] * G; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy; t = np.clip(((X - x1) * dx + (Y - y1) * dy) / L, 0, 1) if L else 0
        a[i0:i1, j0:j1] |= np.hypot(X - x1 - t * dx, Y - y1 - t * dy) <= h
    return a
xy = lambda p: (ToMM(p.x), ToMM(p.y)); P3 = '+3V3'; NECK = .22
def seg(t, m): return (*xy(t.GetStart()), *xy(t.GetEnd()), ToMM(t.GetWidth()) / 2 + m)
obst = [seg(t, .15 + NECK) for t in TR if t.GetLayer() == I1 and t.GetNetname() != P3] + [(*xy(v.GetPosition()), *xy(v.GetPosition()), .15 + NECK + ToMM(v.GetWidth(I1)) / 2) for v in VI if v.GetNetname() != P3]
obst += [(*xy(p.GetPosition()), *xy(p.GetPosition()), .15 + NECK + ToMM(max(p.GetBoundingBox().GetWidth(), p.GetBoundingBox().GetHeight())) / 2) for p in PADS if p.HasHole() and p.GetNetname() != P3]
free = ~raster(obst); Y, X = np.mgrid[0:NY, 0:NX] * G; free &= (X > .3 + NECK) & (X < 57.7 - NECK) & (Y > .3 + NECK) & (Y < 38.7 - NECK); u = USB_ISLAND; free &= ~((X > u[0] - .15 - NECK) & (X < u[2] + .15 + NECK) & (Y > u[1] - .15 - NECK) & (Y < u[3] + .15 + NECK))
want = raster([seg(t, HEAVY[short(t.GetNetname())][1] + .15 + NECK) for t in TR if t.GetLayer() == I1 and short(t.GetNetname()) in HEAVY and HEAVY[short(t.GetNetname())][1]])
def comps(a):
    lab = np.zeros(a.shape, int); sizes = [0]
    for s in zip(*np.nonzero(a)):
        if lab[s]: continue
        k = len(sizes); lab[s] = k; st = [s]; c = 0
        while st:
            i, j = st.pop(); c += 1
            for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= q[0] < NY and 0 <= q[1] < NX and a[q] and not lab[q]: lab[q] = k; st.append(q)
        sizes.append(c)
    return lab, sizes
lab, sizes = comps(free & ~want); main = lab == int(np.argmax(sizes)); protect = []
seeds = [xy(v.GetPosition()) for v in VI if v.GetNetname() == P3] + [xy(p.GetPosition()) for p in PADS if p.HasHole() and p.GetNetname() == P3]
for sx, sy in seeds:
    s = (round(sy / G), round(sx / G))
    if main[s]: continue
    dist = {s: 0}; prev = {}; h = [(0, s)]; end = None
    while h:
        d, q = heapq.heappop(h)
        if d > dist[q]: continue
        if main[q]: end = q; break
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                w = (q[0] + di, q[1] + dj)
                if (di or dj) and 0 <= w[0] < NY and 0 <= w[1] < NX and (free[w] or math.hypot(w[0] * G - sy, w[1] * G - sx) < .5):
                    nd = d + math.hypot(di, dj) * (3 if want[w] else 1)
                    if nd < dist.get(w, 1e9): dist[w] = nd; prev[w] = q; heapq.heappush(h, (nd, w))
    if end is None: print('3V3 island at', sx, sy); continue
    path = [end]
    while path[-1] in prev: path.append(prev[path[-1]])
    protect += [(p[1] * G, p[0] * G, q[1] * G, q[0] * G) for p, q in zip(path, path[1:])]
    new = raster([(*c, .12) for c in protect[-len(path):]]); main |= new & free
if protect:
    cut = pcbnew.SHAPE_POLY_SET()
    for x1, y1, x2, y2 in protect:
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(mm(2 * NECK + .3)); t.SetLayer(I1); t.TransformShapeToPolygon(cut, I1, 0, mm(.02), pcbnew.ERROR_INSIDE)
    for x, y in [(q[2], q[3]) for q in PRE if q[0] == 'V' and q[1] == P3]:   # a wide mouth for the 3.3 V entry at JP1
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x, y)); t.SetEnd(V(x, y + 1.6)); t.SetWidth(mm(1.5)); t.SetLayer(I1); t.TransformShapeToPolygon(cut, I1, 0, mm(.02), pcbnew.ERROR_INSIDE)
    cut.Simplify()
    for (n, lay), P in polys.items():
        if lay == I1: P.BooleanSubtract(cut)
def zone(lay, net, prio, P, i=0, clr=.15, spoke=.3, gap=.2, minw=.2):
    z = pcbnew.ZONE(b); z.SetLayer(lay); z.SetNet(nets[net]); z.SetAssignedPriority(prio); o = z.Outline(); o.NewOutline(); c = P.Outline(i)
    for k in range(c.PointCount()): o.Append(c.CPoint(k).x, c.CPoint(k).y)
    z.SetLocalClearance(mm(clr)); z.SetMinThickness(mm(minw)); z.SetThermalReliefGap(mm(gap)); z.SetThermalReliefSpokeWidth(mm(spoke)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(f'{short(net)} {b.GetLayerName(lay)}'); b.Add(z); return z
FULL = rectp(.3, .3, 57.7, 38.7); PRI = list(HEAVY)
zone(I2, 'GND', 0, FULL, minw=.25); zone(I1, P3, 0, FULL, minw=.25); zone(F, 'GND', 0, FULL, clr=.2); zone(B, 'GND', 0, FULL, clr=.2); zone(I1, 'GND', 90, rectp(*USB_ISLAND))
# +3V3 enters the plane at JP1 and C14: local copper so that several vias can share the current
JP = pcbnew.SHAPE_POLY_SET()
for r, n in (('JP1', '2'), ('C14', '1')):
    for p in b.FindFootprintByReference(r).Pads():
        if p.GetNumber() == n: p.TransformShapeToPolygon(JP, F, mm(1.3), mm(.02), pcbnew.ERROR_INSIDE)
JP.Simplify(); JP.BooleanIntersection(EDGE)
for i in range(JP.OutlineCount()): zone(F, P3, 10, JP, i, spoke=.6)
for (n, lay), P in polys.items():
    P.Simplify()
    for i in range(P.OutlineCount()): zone(lay, n, 80 - 2 * PRI.index(short(n)), P, i, spoke=.6 if HEAVY[short(n)][0] > .5 else .4)
fill = lambda: pcbnew.ZONE_FILLER(b).Fill(b.Zones())
fill()
# drop reserved vias that ended up with copper on one layer only, their stubs, and loose track ends
def touches(net, lay, x, y, skip):
    p = V(x, y)
    if any(t is not skip and t.GetNetname() == net and t.IsOnLayer(lay) and t.HitTest(p, mm(.07)) for t in LIVE): return True
    if any(q.GetNetname() == net and q.IsOnLayer(lay) and q.HitTest(p, mm(.07)) for q in PADS): return True
    return any(z.GetNetname() == net and z.GetLayer() == lay and z.GetFilledPolysList(lay).Contains(p) for z in b.Zones())
LIVE = list(b.GetTracks()); gone = 0; STUB = {(round(q[2], 2), round(q[3], 2)) for q in PRE if q[0] == 'V' and q[1] not in ('GND', P3)}
while True:
    dead = []
    for t in LIVE:
        n = t.GetNetname()
        if t.GetClass() == 'PCB_VIA':
            if n not in ('GND', P3):
                x, y = xy(t.GetPosition()); on = [l for l in LAY if touches(n, l, x, y, t)]
                if len(on) < 2: dead.append(t)
        elif ToMM(t.GetLength()) < .5 or tuple(round(c, 2) for c in xy(t.GetStart())) in STUB:
            for e in (t.GetStart(), t.GetEnd()):
                if not touches(n, t.GetLayer(), *xy(e), t): dead.append(t); break
    if not dead: break
    for t in dead: print('prune', t.GetClass(), t.GetNetname(), b.GetLayerName(t.GetLayer()), xy(t.GetStart()), xy(t.GetEnd())); LIVE.remove(t); b.Delete(t); gone += 1
TR = [t for t in LIVE if t.GetClass() == 'PCB_TRACK']; VI = [t for t in LIVE if t.GetClass() == 'PCB_VIA']

# ------------------------------------------------------------------ extra vias
SEG = np.array([(*xy(t.GetStart()), *xy(t.GetEnd()), ToMM(t.GetWidth()) / 2) for t in TR]); SN = np.array([t.GetNetname() for t in TR])
PR = np.array([[ToMM(q) for q in (p.GetBoundingBox().GetLeft(), p.GetBoundingBox().GetTop(), p.GetBoundingBox().GetRight(), p.GetBoundingBox().GetBottom())] for p in PADS]); PN = np.array([p.GetNetname() if p.GetNetname() else '-' for p in PADS])
PH = np.array([p.HasHole() for p in PADS]); PXY = np.array([xy(p.GetPosition()) for p in PADS]); PD = np.array([ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) for p in PADS])
VX = [(*xy(v.GetPosition()), ToMM(v.GetWidth(F)), ToMM(v.GetDrillValue()), v.GetNetname()) for v in VI]
KEEP = []
for r in ('J2', 'J3', 'J4', 'J5'):
    f = b.FindFootprintByReference(r)
    for p in f.Pads():
        if p.GetNumber() == 'MP': c = p.GetBoundingBox(); KEEP.append([ToMM(q) for q in (c.GetLeft(), c.GetTop(), c.GetRight(), c.GetBottom())])
STRIP = []
for r in ('J2', 'J3', 'J4', 'J5'):
    f = b.FindFootprintByReference(r); X0, Y0 = xy(f.GetPosition()); s = 1 if int(round(f.GetOrientationDegrees())) % 360 == 0 else -1
    if f.IsFlipped(): s = -s if False else s
    for sx in (-1, 1):
        xs = sorted((X0 + sx * 3.15, X0 + sx * 4.45)); 
        mp = [p for p in f.Pads() if p.GetNumber() == 'MP'][0]; sig = [p for p in f.Pads() if p.GetNumber() == '1'][0]; ym, y1 = ToMM(mp.GetPosition().y), ToMM(sig.GetPosition().y)
        STRIP.append((xs[0], min(ym, y1) - 1.1, xs[1], max(ym, y1) + .4))
HOLES = [xy(b.FindFootprintByReference(r).GetPosition()) for r in ('H1', 'H2')]
def rd(R, x, y): return np.hypot(np.maximum(0, np.maximum(R[:, 0] - x, x - R[:, 2])), np.maximum(0, np.maximum(R[:, 1] - y, y - R[:, 3])))
def ok(net, x, y, k, slack=0.0):
    d, h = VIAS[k]; r = d / 2
    if min(x, y, 58 - x, 39 - y) < .3 + r + .05: return False
    dx, dy = SEG[:, 2] - SEG[:, 0], SEG[:, 3] - SEG[:, 1]; t = np.clip(((x - SEG[:, 0]) * dx + (y - SEG[:, 1]) * dy) / np.maximum(dx * dx + dy * dy, 1e-9), 0, 1); q = np.hypot(x - SEG[:, 0] - t * dx, y - SEG[:, 1] - t * dy) - SEG[:, 4]
    if (q[SN != net] < r + .152 + slack).any(): return False
    q = rd(PR, x, y)
    if (q[PN != net] < r + .16 + slack).any() or (q[~PH] < r + .08).any(): return False
    q = np.hypot(PXY[:, 0] - x, PXY[:, 1] - y)
    if (q[PH] < PD[PH] / 2 + h / 2 + .3).any() or (q[PH & (PN != net)] < PD[PH & (PN != net)] / 2 + r + .3).any(): return False
    for vx, vy, vd, vh, vn in VX:
        c = math.hypot(vx - x, vy - y)
        if c < (vh + h) / 2 + .27 or c < (vd + d) / 2 + (.02 if vn == net else .152 + slack): return False
    if any(x0 - r < x < x1 + r and y0 - r < y < y1 + r for x0, y0, x1, y1 in STRIP): return False
    return all(math.hypot(x - a, y - c) > 2.45 + r for a, c in HOLES)
ZN = collections.defaultdict(list)
for z in b.Zones(): ZN[z.GetNetname(), z.GetLayer()].append(z)
def inside(net, lay, x, y, r):
    pts = [(x, y)] + [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.arange(0, 6.28, .785)]
    for z in ZN[net, lay]:
        P = z.GetFilledPolysList(lay)
        if all(P.Contains(V(*p)) for p in pts): return True
    return False
def foreign(net, x, y, r):   # inside the wanted copper of another power net
    return any(n != net and P.Contains(V(x, y), -1, mm(r)) for (n, lay), P in polys.items())
added = collections.Counter()
def add(net, x0, y0, n, R, lays, k, why, avoid=True, slack=0.0):
    got = 0
    c = sorted((math.hypot(i * .1, j * .1), i, j) for i in range(-int(R * 10), int(R * 10) + 1) for j in range(-int(R * 10), int(R * 10) + 1) if math.hypot(i * .1, j * .1) <= R)
    for _, i, j in c:
        if got >= n: break
        x, y = round(x0 + i * .1, 2), round(y0 + j * .1, 2)
        for kk in ((k, 0) if k else (0,)):
            if ok(net, x, y, kk, slack) and all(inside(net, l, x, y, VIAS[kk][0] / 2 - .02) for l in lays) and not (avoid and foreign(net, x, y, .1)):
                via(net, x, y, kk); VX.append((x, y, *VIAS[kk], net)); got += 1; added[why] += 1; break
    return got
rep = []
# 1. parallel vias where a power net changes layer
LV = {'BAT+': 3, 'BAT-': 3, 'VSW': 3, 'PROT_D': 3, 'VSYS': 3, '+5V_S': 2, '5V_S_BOOST': 2, '+5V_L': 2, '3V3_BUCK': 2, 'VIN5': 1, 'VBUS': 1, 'U8_SW': 0}
for v in VI:
    s = short(v.GetNetname())
    if LV.get(s):
        x, y = xy(v.GetPosition()); ls = {t.GetLayer() for t in TR if t.GetNetname() == v.GetNetname() and min(math.hypot(ToMM(e.x) - x, ToMM(e.y) - y) for e in (t.GetStart(), t.GetEnd())) < .35}
        ls |= {l for l in (F, B) for p in PADS if p.GetNetname() == v.GetNetname() and p.IsOnLayer(l) and rd(np.array([[ToMM(q) for q in (p.GetBoundingBox().GetLeft(), p.GetBoundingBox().GetTop(), p.GetBoundingBox().GetRight(), p.GetBoundingBox().GetBottom())]]), x, y)[0] < .5}
        if len(ls) < 2: rep.append((s, x, y, 'one layer', [b.GetLayerName(l) for l in ls])); continue
        g = add(v.GetNetname(), x, y, LV[s], 1.9, ls, 1, 'power'); rep.append((s, x, y, f'{g}/{LV[s]}', [b.GetLayerName(l) for l in ls]))
# 2. the 3.3 V entry and the ground side of the converters, protection and bulk capacitors
def padxy(r, n): return [(xy(p.GetPosition()), F if p.IsOnLayer(F) else B) for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n]
for r, n, c in (('JP1', '2', 4), ('C14', '1', 2)):
    (x, y), l = padxy(r, n)[0]; rep.append((r, n, '3V3', add(P3, x, y, c, 2.6, (l,), 1, '3V3')))
for r, n, c in (('U9', '2', 2), ('C7', '2', 2), ('C6', '2', 1), ('U10', '2', 2), ('C12', '2', 2), ('C11', '2', 1), ('U8', '4', 2), ('C40', '2', 1), ('C8', '2', 1), ('C9', '2', 2), ('C10', '2', 1), ('Q9', '6', 2), ('Q9', '7', 2), ('Q10', '6', 2), ('Q10', '7', 2),
                ('C1', '2', 1), ('C2', '2', 1), ('C3', '2', 1), ('C4', '2', 1), ('D5', '2', 2), ('C5', '2', 1), ('U33', '1', 1), ('C44', '2', 1), ('C18', '2', 1), ('C14', '2', 1), ('C13', '2', 1)):
    for (x, y), l in padxy(r, n):
        if b.GetNetsByName is None: pass
        q = [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n][0]
        if q.GetNetname() != 'GND': rep.append((r, n, 'not GND', q.GetNetname())); continue
        g = add('GND', x, y, c, 2.2, (l,), 0, 'gnd'); rep.append((r, n, 'GND', f'{g}/{c}'))
# 3. ground stitching on a loose grid, only where both outer pours are present
for gx in np.arange(1.2, 57.5, 2.4):
    for gy in np.arange(1.2, 38.5, 2.4):
        if min((math.hypot(vx - gx, vy - gy) for vx, vy, _, _, n in VX if n == 'GND'), default=9) > 1.5: add('GND', gx, gy, 1, 1.0, (F, B), 0, 'stitch', slack=.1)
fill()
b.GetTitleBlock().SetTitle('Vio Rev A main board'); b.GetTitleBlock().SetRevision('A'); b.GetTitleBlock().SetDate('2026-12-25')
b.GetDesignSettings().SetBoardThickness(mm(1.6)); b.SetLayerType(I2, pcbnew.LT_POWER); b.SetLayerType(I1, pcbnew.LT_MIXED)
pcbnew.SaveBoard(OUT, b)
print('pruned', gone, 'added vias', dict(added), 'protected 3V3 paths', len(protect)); [print('  ', *r) for r in rep]
