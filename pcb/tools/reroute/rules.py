"""Check the fixed layout rules that DRC does not know. usage: kicad-python rules.py board docs/03_component_dimensions.json"""
import sys, json, re, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; FP = {f.GetReference(): f for f in b.GetFootprints()}; bad = 0
def ck(name, fails, info=''):
    global bad; fails = list(fails); bad += bool(fails); print(('PASS ' if not fails else 'FAIL ') + name + (f'  ({info})' if info else '')); [print('      ', x) for x in fails[:8]]
bb = lambda o: [mm(v) for v in (o.GetLeft(), o.GetTop(), o.GetRight(), o.GetBottom())]
def court(f, both=False):
    out = []
    for l in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = f.GetCourtyard(l)
        if c.OutlineCount() and (both or (l == pcbnew.B_CrtYd) == f.IsFlipped()): out.append((l == pcbnew.B_CrtYd, bb(c.BBox())))
    return out
hit = lambda a, r: a[0] < r[2] and a[2] > r[0] and a[1] < r[3] and a[3] > r[1]
pads = lambda r, n=None: [p for p in FP[r].Pads() if n is None or p.GetNumber() in n]; pos = lambda p: (mm(p.GetPosition().x), mm(p.GetPosition().y))
e = bb(b.GetBoardEdgesBoundingBox()); ck('outline 58 x 39 mm, corner at 0,0, 4 layers', [e] if abs(e[2] - 58) > .06 or abs(e[3] - 39) > .06 or abs(e[0]) > .06 or b.GetCopperLayerCount() != 4 else [], f'{b.GetDesignSettings().GetBoardThickness()/1e6} mm')
# heights
H = {}
for c in json.load(open(sys.argv[2], encoding='utf8'))['components']:
    for part in str(c.get('designators', '')).split(','):
        m = re.match(r'^\s*([A-Z]+)(\d+)(?:\s*-\s*[A-Z]*(\d+))?\s*$', part)
        if m: [H.__setitem__(m[1] + str(i), c.get('height_mm') or 0) for i in range(int(m[2]), int(m[3] or m[2]) + 1)]
miss = [r for r in FP if r not in H and r[0] != 'H' and not r.startswith(('TP', 'JP', 'M1', 'M2', 'SV', 'SW1', 'J6', 'RT', 'MOD1'))]
ck('top side: no part above 3.0 mm', [(r, H[r]) for r, f in FP.items() if not f.IsFlipped() and H.get(r, 0) > 3.0 and not r.startswith(('M1', 'M2', 'SV', 'SW1', 'RT', 'MOD1'))], 'heights unknown: ' + ' '.join(miss))
ck('bottom side: no part above 3.5 mm outside the tall strip', [(r, H[r]) for r, f in FP.items() if f.IsFlipped() and H.get(r, 0) > 3.5 and r not in ('J8', 'J12') and not r.startswith(('M1', 'M2', 'SV', 'SW1', 'RT', 'MOD1'))])
def body(f): g = [bb(s.GetBoundingBox()) for s in f.GraphicalItems() if s.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and s.GetClass() != 'PCB_TEXT']; return [min(v[0] for v in g), min(v[1] for v in g), max(v[2] for v in g), max(v[3] for v in g)]
ck('J8 and J12 bodies between x = 31 and 45.2 mm', [(r, body(FP[r])) for r in ('J8', 'J12') if body(FP[r])[0] < 31 or body(FP[r])[2] > 45.2], ' '.join(f'{r} {body(FP[r])[0]:.2f}..{body(FP[r])[2]:.2f}' for r in ('J8', 'J12')))
# module
z = [z for z in FP['U1'].Zones()][0]; q = bb(z.GetBoundingBox()); ck('antenna area starts at the x = 0 edge, 6 mm outside', [q] if abs(q[2]) > .01 or abs(q[0] + 6) > .01 else [], f'y {q[1]:.2f}..{q[3]:.2f}')
inner = [bb(p.GetBoundingBox()) for p in pads('U1') if p.GetNumber().isdigit() and 42 <= int(p.GetNumber()) <= 61]; R = [min(p[0] for p in inner), min(p[1] for p in inner), max(p[2] for p in inner), max(p[3] for p in inner)]
ck('no part opposite the inner pads 42 to 61', [r for r, f in FP.items() for s, c in court(f, True) if not s and hit(c, R)], 'area x %.1f..%.1f y %.1f..%.1f' % (R[0], R[2], R[1], R[3]))
V = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']; inpad = []; near = 9
for f in FP.values():
    for p in f.Pads():
        if p.HasHole(): continue
        c = bb(p.GetBoundingBox())
        for v in V:
            x, y = pos(v); d = (math.hypot(x - pos(p)[0], y - pos(p)[1]) - mm(p.GetSizeX()) / 2 if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else math.hypot(max(0, c[0] - x, x - c[2]), max(0, c[1] - y, y - c[3]))) - mm(v.GetWidth(pcbnew.F_Cu)) / 2; near = min(near, d)
            if d < 0: inpad.append((f.GetReference(), p.GetNumber(), round(x, 2), round(y, 2), round(d, 3)))
ck('no via touches an SMD pad', inpad, f'closest ring {near:.3f} mm from a pad')
# converters
loops = {'U9': 'U9.1-D6.2 D6.1-C7.1 C7.2-U9.2 U9.1-L1.2 C6.1-U9.5', 'U10': 'U10.1-D7.2 D7.1-C12.1 C12.2-U10.2 U10.1-L2.2 C11.1-U10.5', 'U8': 'U8.3-L3.1 C40.1-U8.2 C40.2-U8.4 C8.1-U8.2 C8.2-U8.4 L3.2-C9.1'}
def gap(s):
    a, c = [pads(*[x.split('.')[0]], [x.split('.')[1]])[0] for x in s.split('-')]; a, c = bb(a.GetBoundingBox()), bb(c.GetBoundingBox()); return math.hypot(max(0, a[0] - c[2], c[0] - a[2]), max(0, a[1] - c[3], c[1] - a[3]))
G = {s: gap(s) for v in loops.values() for s in v.split()}; ck('converter loops within 5 mm', [(s, round(d, 1)) for s, d in G.items() if d > 5], ' '.join(f'{s} {d:.1f}' for s, d in G.items()))
ck('converter parts on the bottom', [r for r in 'U8 U9 U10 L1 L2 L3 D6 D7 C6 C7 C8 C9 C10 C11 C12 C40'.split() if not FP[r].IsFlipped()])
# connectors
c = court(FP['J1'])[0][1]; ck('J1 on the low-y edge, 8 mm or more from the antenna edge', [c] if c[0] < 8 or c[1] > .5 or not FP['J1'].IsFlipped() else [], f'x {c[0]:.1f}..{c[2]:.1f}')
E = {'J2': 1, 'J3': 1, 'J4': 1, 'J5': 1, 'J21': 1}; out = []
for r in E:
    ys = [pos(p)[1] for p in pads(r, ['1'])][0]; ym = [pos(p)[1] for p in pads(r, ['MP'])][0]; edge = 0 if ym < 19.5 else 39; tip = [c for _, c in court(FP[r])][0]; tip = tip[1] if edge == 0 else 39 - tip[3]
    if not (abs(ym - edge) < abs(ys - edge)) or tip > .6: out.append((r, 'pins', round(ys, 1), 'tabs', round(ym, 1), 'mouth to edge', round(tip, 2)))
ck('J2 to J5 and J21: mouth at a long edge', out); ck('J21 faces up', [] if FP['J21'].IsFlipped() else ['J21 on top'])
out = []
for r in ('J2', 'J3', 'J4', 'J5'):
    f = FP[r]; lay = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu; X = pos(f)[0]; ys = pos(pads(r, ['1'])[0])[1]; ym = pos(pads(r, ['MP'])[0])[1]; y0, y1 = sorted((ys + (.4 if ys < ym else -.4), ym + (1.0 if ys < ym else -1.0)))
    for s in (-1, 1):
        x0, x1 = sorted((X + s * 3.15, X + s * 4.45)); S = [x0, y0, x1, y1]
        for t in b.GetTracks():
            if t.GetClass() == 'PCB_VIA':
                if hit([v + d for v, d in zip(pos(t) * 2, (-.22, -.22, .22, .22))], S): out.append((r, 'via', t.GetNetname(), *[round(v, 2) for v in pos(t)]))
            elif t.GetLayer() == lay and t.GetNetname() != 'GND' and pcbnew.SHAPE_POLY_SET() is not None:
                P = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(P, lay, 0, 5000, pcbnew.ERROR_INSIDE); Q = pcbnew.SHAPE_POLY_SET(); Q.NewOutline(); [Q.Append(pcbnew.FromMM(x), pcbnew.FromMM(y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; P.BooleanIntersection(Q)
                if P.OutlineCount(): out.append((r, 'track', t.GetNetname(), [round(v, 2) for v in S]))
ck('no via and no foreign track under the SH1.0 metal strips', out)
ck('H1 and H2 at the front', [r for r in ('H1', 'H2') if pos(FP[r])[0] < 50]); T = ([-.1, .4, 1.2, 6.4], [-.1, 32.6, 1.2, 38.6])
ck('two rear strips 6 x 1.2 mm free of parts and wire holes', [(r, 'bottom' if s else 'top', [round(v, 2) for v in c]) for r, f in FP.items() for s, c in court(f, True) for t in T if hit(c, t)])
if FP['MOD2'].IsFlipped(): ck('BMI160 on the battery side', ['MOD2'])
off = [r for r, f in FP.items() if r not in ('U1', 'J1', 'J2', 'J3', 'J4', 'J5', 'J21', 'J12') for _, c in court(f) if c[0] < -.02 or c[1] < -.02 or c[2] > 58.02 or c[3] > 39.02]; ck('no other part over the board edge', off)
print('RESULT', 'all rules met' if not bad else f'{bad} rule(s) broken')
