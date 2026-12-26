"""Silkscreen: names of sockets, wire rows and test pads, then every reference that fits. usage: kicad-python silk.py in.kicad_pcb out.kicad_pcb"""
import sys, math, numpy as np, pcbnew
from pcbnew import FromMM as mm, ToMM, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1]); G = .1; NX, NY = 581, 391; SIDE = {'T': (pcbnew.F_Cu, pcbnew.F_SilkS, pcbnew.F_CrtYd), 'B': (pcbnew.B_Cu, pcbnew.B_SilkS, pcbnew.B_CrtYd)}
FP = {f.GetReference(): f for f in b.GetFootprints()}; side = lambda f: 'B' if f.IsFlipped() else 'T'
for d in list(b.GetDrawings()):
    if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS): b.Delete(d)
def blank(): return {s: np.zeros((NY, NX), bool) for s in 'TB'}
HARD, BODY, HOLE, OWN = blank(), blank(), blank(), {}
def rect(a, x0, y0, x1, y1, m=0.):
    i0, i1, j0, j1 = [max(0, int(v)) for v in (math.floor((y0 - m) / G + .5), math.ceil((y1 + m) / G + .5), math.floor((x0 - m) / G + .5), math.ceil((x1 + m) / G + .5))]; a[i0:i1, j0:j1] = True
def poly(a, P, m=0.):
    Q = pcbnew.SHAPE_POLY_SET(P)
    if m: Q.Inflate(mm(m), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, mm(.02))
    for i in range(Q.OutlineCount()):
        o = Q.Outline(i); n = o.PointCount(); X = np.array([ToMM(o.CPoint(k).x) for k in range(n)]); Y = np.array([ToMM(o.CPoint(k).y) for k in range(n)])
        for r in range(max(0, int(Y.min() / G)), min(NY, int(Y.max() / G) + 2)):
            y = r * G; k = (Y > y) != (np.roll(Y, -1) > y)
            if not k.any(): continue
            xs = np.sort(X[k] + (np.roll(X, -1)[k] - X[k]) * (y - Y[k]) / (np.roll(Y, -1)[k] - Y[k]))
            for u, v in zip(xs[::2], xs[1::2]): a[r, max(0, int(math.ceil(u / G))):max(0, int(v / G) + 1)] = True
def bb(o): q = o.GetBoundingBox(); return [ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom())]
def ink(t): q = t.GetEffectiveTextShape().BBox(); return [ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom())]
for s, (cu, si, cr) in SIDE.items():
    rect(HARD[s], -1, -1, 59, .3); rect(HARD[s], -1, 38.7, 59, 40); rect(HARD[s], -1, -1, .3, 40); rect(HARD[s], 57.7, -1, 59, 40)
    for r, f in FP.items():
        P = pcbnew.SHAPE_POLY_SET(f.GetCourtyard(cr))
        if P.OutlineCount():
            P.Inflate(-mm(.2), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, mm(.02)); poly(BODY[s], P); a = np.zeros((NY, NX), bool); poly(a, P); OWN[r, s] = a
        for p in f.Pads():
            if p.HasHole() or p.IsOnLayer(cu): rect(HARD[s], *bb(p), .17)
        for g in f.GraphicalItems():
            if g.GetLayer() != si: continue
            if g.GetClass() == 'PCB_TEXT': rect(HARD[s], *ink(g), .12)
            else: Q = pcbnew.SHAPE_POLY_SET(); g.TransformShapeToPolygon(Q, si, mm(.17), mm(.02), pcbnew.ERROR_INSIDE); poly(HARD[s], Q)
    for v in b.GetTracks():
        if v.GetClass() == 'PCB_VIA': x, y = ToMM(v.GetPosition().x), ToMM(v.GetPosition().y); h = ToMM(v.GetDrillValue()) / 2; rect(HOLE[s], x - h, y - h, x + h, y + h)
def setup(t, s, rot, size): t.SetTextSize(VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(.15)); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER); t.SetTextAngleDegrees(rot); t.SetMirrored(s == 'B')
probe = pcbnew.PCB_TEXT(b); placed = {}; missing = []
BOX = {}
def spot(text, s, box, block, maxd, size, center=False, own=None, ref=False):
    best = None; H = block; S = np.pad(H.cumsum(0).cumsum(1), ((1, 0), (1, 0))); Z = np.pad(HOLE[s].cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    for rot in (0, 90):
        probe.SetText(text); probe.SetLayer(SIDE[s][1]); setup(probe, s, rot, size); probe.SetPosition(VECTOR2I(0, 0)); x0, y0, x1, y1 = ink(probe)
        n, m = int(math.ceil((x1 - x0) / G)) + 1, int(math.ceil((y1 - y0) / G)) + 1; c = S[m:, n:] - S[:-m, n:] - S[m:, :-n] + S[:-m, :-n]; z = Z[m:, n:] - Z[:-m, n:] - Z[m:, :-n] + Z[:-m, :-n]
        ys, xs = np.nonzero(c == 0)
        if not len(ys): continue
        X, Y = xs * G, ys * G; W, h = (n - 1) * G, (m - 1) * G; X0, Y0, X1, Y1 = box
        d = np.hypot(np.maximum(0, np.maximum(X0 - X - W, X - X1)), np.maximum(0, np.maximum(Y0 - Y - h, Y - Y1))); off = np.hypot(X + W / 2 - (X0 + X1) / 2, Y + h / 2 - (Y0 + Y1) / 2)
        cost = (off if center else d + .05 * off) + .04 * z[ys, xs] + (.15 if rot else 0); cost[d > maxd] = 1e9
        if center and not own: cost[(X < X0 - .1) | (X + W > X1 + .1) | (Y < Y0 - .1) | (Y + h > Y1 + .1)] = 1e9
        if own:   # the name must sit closer to its own part than to any other
            if s not in BOX: BOX[s] = {r: court(f, s) for r, f in FP.items() if f.GetCourtyard(SIDE[s][2]).OutlineCount()}
            for r, (a0, b0, a1, b1) in BOX[s].items():
                if r == own or (own.startswith('TP') and not r.startswith(('TP', 'J', 'SV', 'M', 'SW', 'RT'))): continue
                o = np.hypot(np.maximum(0, np.maximum(a0 - X - W, X - a1)), np.maximum(0, np.maximum(b0 - Y - h, Y - b1))); ow = np.minimum(X + W, a1) - np.maximum(X, a0); oh = np.minimum(Y + h, b1) - np.maximum(Y, b0); c1 = np.hypot(np.maximum(0, np.maximum(a0 - X - W / 2, X + W / 2 - a1)), np.maximum(0, np.maximum(b0 - Y - h / 2, Y + h / 2 - b1))); c0 = np.hypot(np.maximum(0, np.maximum(X0 - X - W / 2, X + W / 2 - X1)), np.maximum(0, np.maximum(Y0 - Y - h / 2, Y + h / 2 - Y1)))
                if center:
                    if r[0] == own[0]: cost[c0 > c1 - .35] = 1e9
                    continue
                cost[(d > o + (-.25 if ref and own.startswith('TP') and r.startswith('TP') else .1)) | (c0 > c1 + .05)] = 1e9
                if ref and r.startswith('TP' if own.startswith('TP') else ('TP', 'J', 'SV', 'M', 'SW', 'RT')): cost[o < .4] = 1e9
                if ref and r[0] == own[0] and not own.startswith('TP'): cost[c0 > c1 - .35] = 1e9   # never nearer to a part of the same kind
            if ref and not center: cost[~(((X + W / 2 > X0 - .2) & (X + W / 2 < X1 + .2)) | ((Y + h / 2 > Y0 - .2) & (Y + h / 2 < Y1 + .2)))] = 1e9
        i = int(cost.argmin())
        if cost[i] < 1e8 and (best is None or cost[i] < best[0]): best = (float(cost[i]), rot, float(X[i]) - x0, float(Y[i]) - y0, (float(X[i]), float(Y[i]), float(X[i]) + W, float(Y[i]) + h))
    return best
def court(f, s=None):
    q = f.GetCourtyard(SIDE[s or side(f)][2]).BBox(); return [ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom())]
def name(text, r, maxd=1.6, size=1., s=None, inner=False, must=True, ref=False):
    f = FP[r]; s = s or side(f); q = spot(text, s, court(f, s), HARD[s] | BODY[s], maxd, size, own=r, ref=ref) or (spot(text, s, court(f, s), HARD[s] | BODY[s], maxd, size) if must else None)
    if q is None and inner: q = spot(text, s, court(f, s), HARD[s] | (BODY[s] & ~OWN[r, s]), 0, size, True)
    if q is None: missing.append(text + '@' + r); return
    t = pcbnew.PCB_TEXT(b); t.SetText(text); t.SetLayer(SIDE[s][1]); setup(t, s, q[1], size); t.SetPosition(VECTOR2I(mm(q[2]), mm(q[3]))); b.Add(t); rect(HARD[s], *q[4], .35); placed[text + '@' + r] = (s, round(q[2], 1), round(q[3], 1), round(q[0], 2))
# names that must be readable after assembly
for r, t in (('J4', 'CLIFF R'), ('J3', 'CLIFF L'), ('J2', 'TOF'), ('J5', 'HEAD'), ('J8', 'LCD'), ('J12', 'BAT'), ('M1', 'MOT L'), ('M2', 'MOT R'), ('SV1', 'HEAD'), ('SV2', 'LIFT'), ('J6', 'DOCK'), ('SW3', 'RST'), ('SW2', 'BOOT'), ('RT1', 'NTC'), ('SW1', 'SW'), ('JP1', 'JP1')): name(t, r)
KEEP = HARD['T'].copy()
for g in FP['MOD1'].GraphicalItems():
    if g.GetClass() == 'PCB_TEXT' and g.GetLayer() == pcbnew.F_SilkS: rect(HARD['T'], *ink(g), 1.0)
name('AUDIO', 'MOD1', 5); z = placed.get('AUDIO@MOD1'); HARD['T'] = KEEP
if z: t = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'AUDIO'][0]; rect(HARD['T'], *ink(t), .35)
name('IMU', 'MOD2', 2, inner=True)
TP = {'TP9': '5VL', 'TP22': '3VB', 'TP7': 'BAT+', 'TP11': '3V3', 'TP21': 'GND', 'TP12': '2V8', 'TP13': '1V2', 'TP8': 'VSW', 'TP10': '5VS', 'TP3': 'TXD', 'TP4': 'RXD', 'TP5': 'EN', 'TP6': 'BOOT',
      'TP1': 'JD-', 'TP2': 'JD+', 'TP14': 'SCL0', 'TP15': 'SDA0', 'TP16': 'SCL1', 'TP17': 'SDA1', 'TP18': 'XCK', 'TP19': 'IO60', 'TP20': 'TINT'}
for r, t in TP.items():
    n = len(missing); name(t, r, .8, must=False, ref=True)
    if len(missing) > n: missing.pop(); name(t, r, 1.4, must=False, ref=True)
    if len(missing) > n: missing.pop(); name(r, r, .8, must=False, ref=True)
for n, t in (('1', '+'), ('2', '-')):   # battery polarity on the solder side too
    p = [p for p in FP['J12'].Pads() if p.GetNumber() == n][0]; x, y = ToMM(p.GetPosition().x), ToMM(p.GetPosition().y); z = spot(t, 'T', (x - .9, y - .9, x + .9, y + .9), HARD['T'] | (BODY['T'] & ~OWN['J12', 'T']), .6, 1.)
    if z: g = pcbnew.PCB_TEXT(b); g.SetText(t); g.SetLayer(pcbnew.F_SilkS); setup(g, 'T', 0, 1.); g.SetPosition(VECTOR2I(mm(z[2]), mm(z[3]))); b.Add(g); rect(HARD['T'], *z[4], .4); placed[t + '@J12top'] = z[2:4]
    else: missing.append(t + '@J12top')
name('CAM', 'J21', 1.5, inner=True); name('USB', 'J1', 1.5, inner=True); 
# references: outside the parts if there is room, else on the bare board under a large part (seen while soldering)
import re
NAMED = {'J2', 'J3', 'J4', 'J5', 'J8', 'J12', 'M1', 'M2', 'SV1', 'SV2', 'J6', 'SW1', 'SW2', 'SW3', 'RT1', 'MOD1', 'MOD2', 'JP1', 'J21', 'J1', 'H1', 'H2'} | set(TP)
order = lambda r: ('UQDLFCR'.find(r[0]), int(re.sub(r'\D', '', r))); shown = []; hidden = []
for r, f in FP.items():
    f.Value().SetVisible(False); f.Reference().SetVisible(False)
for r in sorted((r for r in FP if r not in NAMED), key=order):
    f = FP[r]; s = side(f); q = spot(r, s, court(f), HARD[s] | BODY[s], .55 if r[0] in 'RC' else 1.2, 1., own=r, ref=True)
    if q is None and (r, s) in OWN: q = spot(r, s, court(f), HARD[s] | (BODY[s] & ~OWN[r, s]), 0, 1., True, own=r, ref=True)
    if q is None: hidden.append(r); continue
    t = f.Reference(); t.SetLayer(SIDE[s][1]); t.SetVisible(True); setup(t, s, 0, 1.); t.SetKeepUpright(False); t.SetTextAngleDegrees(q[1]); t.SetPosition(VECTOR2I(mm(q[2]), mm(q[3]))); rect(HARD[s], *q[4], .35); shown.append(r)
for t, r in (('VIO REV A', 'MOD2'), ('VIO REV A', 'U1')):
    s = 'T' if r == 'MOD2' else 'B'; q = spot(t, s, (0, 0, 58, 39), HARD[s] | BODY[s], 0, 1., True) or spot(t, s, court(FP[r]), HARD[s] | (BODY[s] & ~OWN[r, s]), 0, 1., True)
    if q: p = pcbnew.PCB_TEXT(b); p.SetText(t); p.SetLayer(SIDE[s][1]); setup(p, s, q[1], 1.); p.SetPosition(VECTOR2I(mm(q[2]), mm(q[3]))); b.Add(p); rect(HARD[s], *q[4], .35)
pcbnew.SaveBoard(sys.argv[2], b)
print('missing names', missing); print('refs shown', len(shown), 'hidden', len(hidden), ' '.join(hidden)); print(placed)
