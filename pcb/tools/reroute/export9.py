"""Board with power copper -> router input. usage: kicad-python export9.py board out.txt [KEY=VALUE options]"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; F, I1, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu; sh = lambda n: n.split('/')[-1]
GR = {}
for g, ns in enumerate(('CAM_D0 CAM_D1 CAM_D2 CAM_D3 CAM_D4 CAM_D5 CAM_D6 CAM_D7 CAM_PCLK CAM_PCLK_J CAM_XCLK CAM_XCLK_J CAM_VSYNC CAM_HREF CAM_RESETB', 'LCD_SCLK LCD_SCLK_J LCD_MOSI LCD_CS LCD_DC LCD_RES LCD_BACKLIGHT', 'I2S_MCLK I2S_BCLK I2S_WS I2S_DOUT I2S_DIN',
  'I2C1_SDA I2C1_SCL TOF_INT TOF_LPN', 'I2C0_SDA I2C0_SCL', 'MOTOR_R_IN1 MOTOR_R_IN2 MOTOR_L_IN1 MOTOR_L_IN2', 'ENC_L_A ENC_L_B', 'ENC_R_A ENC_R_B', 'LED_FL_K LED_RL_K CLIFF_LEFT', 'LED_FR_K LED_RR_K CLIFF_RIGHT', 'MOTOR_L_P MOTOR_L_N MOTOR_R_P MOTOR_R_N'), 1):
    for n in ns.split(): GR[n] = g
W = {**{n: '2 4 3' for n in ('MOTOR_L_P', 'MOTOR_L_N', 'MOTOR_R_P', 'MOTOR_R_N')}, '+1V2_CAM': '2 3 2', '+2V8_CAM': '2 3 2', 'IR_LED_K': '1 3', 'IR_SW': '1 3', 'BAT+': '2 3 2', **{n: '2 2 1' for n in ('DRV_VINT', 'DRV_VCP', 'U8_BST', 'U8_BST_C', 'U8_VCC', 'VIN5', '5V_S_BOOST', '3V3_BUCK', '+5V_L', 'VBUS')}, 'GND': '2 3 0', '+3V3': '2 3 0'}
names = ['GND', '+3V3'] + sorted({p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() and sh(p.GetNetname()) not in ('GND', '+3V3')}); ID = {n: i for i, n in enumerate(names)}
o = open(sys.argv[2], 'w'); P = lambda *a: print(*a, file=o)
for a in sys.argv[3:]: P('O', *a.split('='))
for n in names: P('N', ID[n], sh(n).replace(' ', '~'), GR.get(sh(n), 0), {'GND': 1, '+3V3': 2}.get(sh(n), 0), W.get(sh(n), '1 0'))
def opoly(z): o_ = z.Outline(); c = o_.Outline(0); return [(mm(c.CPoint(k).x), mm(c.CPoint(k).y)) for k in range(c.PointCount())]
def inp(p, x, y):
    r = False; j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]: r = not r
        j = i
    return r
FULLN = ('GND plane', '+3V3 plane', 'GND pour F.Cu', 'GND pour B.Cu'); ZN = [(z.GetNetname(), z.GetLayer(), opoly(z)) for z in b.Zones() if z.GetZoneName() not in FULLN]
items = []; pads = []; seen = {}
for f in b.GetFootprints():
    for p in f.Pads():
        x, y = mm(p.GetPosition().x), mm(p.GetPosition().y); a = p.GetBoundingBox(); w, h = mm(a.GetWidth()), mm(a.GetHeight()); q = p.GetSize(); ang = round(p.GetOrientationDegrees()) % 180; w, h = (mm(q.x), mm(q.y)) if ang == 0 else (mm(q.y), mm(q.x))
        if p.GetNetname() == '' and not p.HasHole() and p.GetNumber() == '': continue     # paste apertures
        lay = 9 if p.HasHole() else 0 if p.IsOnLayer(F) else 1; r = int(p.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL)); circ = p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE
        dirs = 255 if circ else (17 if w > 1.3 * h else 68 if h > 1.3 * w else 85)
        if r and not circ: dirs = 85
        k = (round(x, 3), round(y, 3), lay, p.GetNetname())
        if k in seen: continue
        seen[k] = 1; pads.append(dict(x=x, y=y, w=w, h=h, lay=lay, r=r, dirs=dirs, net=p.GetNetname(), id=f.GetReference() + '.' + p.GetNumber(), hole=p.HasHole()))
par = {}
def find(a):
    while par.setdefault(a, a) != a: a = par[a]
    return a
def join(a, c): par[find(a)] = find(c)
L = {F: 0, B: 1, I1: 2}; TR = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']; VI = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
pin = lambda p, x, y: abs(x - p['x']) <= p['w'] / 2 + .02 and abs(y - p['y']) <= p['h'] / 2 + .02
for i, p in enumerate(pads):
    for j, (n, l, q) in enumerate(ZN):
        if n == p['net'] and (p['lay'] == 9 or p['lay'] == L[l]) and any(inp(q, p['x'] + dx * p['w'] * .4, p['y'] + dy * p['h'] * .4) for dx in (-1, 0, 1) for dy in (-1, 0, 1)): join(('p', i), ('z', j))
for i, v in enumerate(VI):
    x, y = mm(v.GetPosition().x), mm(v.GetPosition().y)
    for j, (n, l, q) in enumerate(ZN):
        if n == v.GetNetname() and inp(q, x, y): join(('v', i), ('z', j))
for i, t in enumerate(TR):
    for e in (t.GetStart(), t.GetEnd()):
        x, y = mm(e.x), mm(e.y); n = t.GetNetname()
        for j, p in enumerate(pads):
            if p['net'] == n and p['lay'] in (9, L[t.GetLayer()]) and (pin(p, x, y) or t.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(p['x']), pcbnew.FromMM(p['y'])))): join(('t', i), ('p', j))
        for j, v in enumerate(VI):
            if v.GetNetname() == n and math.hypot(mm(v.GetPosition().x) - x, mm(v.GetPosition().y) - y) < .1: join(('t', i), ('v', j))
        for j, (m, l, q) in enumerate(ZN):
            if m == n and l == t.GetLayer() and inp(q, x, y): join(('t', i), ('z', j))
        for j, u in enumerate(TR):
            if u.GetNetname() == n and j != i and u.GetLayer() == t.GetLayer() and u.HitTest(e): join(('t', i), ('t', j))
cl = {}; ents = []
for i, p in enumerate(pads):
    n = p['net']
    if not n: P('P', -1, p['lay'], p['x'], p['y'], p['w'], p['h'], p['r'], 0, 0, p['id'].replace(' ', '~') or '-'); continue
    m = cl.setdefault(n, {}); c = m.setdefault(find(('p', i)), len(m)); P('P', ID[n], p['lay'], round(p['x'], 4), round(p['y'], 4), round(p['w'], 3), round(p['h'], 3), p['r'], p['dirs'], c, p['id'])
hole_ref = {p['id'] for p in pads if p['hole']}
for i, p in enumerate(pads):
    s = sh(p['net'])
    if s in ('GND', '+3V3') and not p['hole'] and p['id'] not in hole_ref and not p['id'].startswith('U1.41'):
        root = find(('p', i))
        if any(find(('v', j)) == root for j in range(len(VI))): continue       # already on a via
        ents.append((ID[p['net']], i))
for n in names:
    if sh(n) not in ('GND', '+3V3') and len(cl.get(n, {})) > 1: ents.append((ID[n], -1))
for e in ents: P('E', *e)
for t in TR: P('T', ID[t.GetNetname()], L[t.GetLayer()], *[round(mm(v), 4) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetWidth())])
for v in VI: P('V', ID[v.GetNetname()], round(mm(v.GetPosition().x), 4), round(mm(v.GetPosition().y), 4), mm(v.GetWidth(F)))
for n, l, q in ZN: P('Z', ID[n], L[l], len(q), *[f'{v:.3f}' for c in q for v in c])
for r in ('J2', 'J3', 'J4', 'J5'):
    f = b.FindFootprintByReference(r); X = mm(f.GetPosition().x); ys = [mm(p.GetPosition().y) for p in f.Pads() if p.GetNumber() == '1'][0]; ym = [mm(p.GetPosition().y) for p in f.Pads() if p.GetNumber() == 'MP'][0]; y0, y1 = sorted((ys + (.4 if ys < ym else -.4), ym + (1.0 if ys < ym else -1.0)))
    for s in (-1, 1): x0, x1 = sorted((X + s * 3.15, X + s * 4.45)); P('K', int(f.IsFlipped()), round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3), 1)
P('K', 1, 18.0, 0, 27.3, 6.4, 3)      # nothing but ground on B.Cu under the USB-C shell
for r in ('H1', 'H2'): f = b.FindFootprintByReference(r); x, y = mm(f.GetPosition().x), mm(f.GetPosition().y); P('K', 0, x - 2.6, y - 2.6, x + 2.6, y + 2.6, 2)
print('nets', len(names), 'entities', len(ents), 'signal', sum(e[1] < 0 for e in ents), {n: len(m) for n, m in cl.items() if sh(n) in ('VIN5', 'VBUS', 'BAT+', 'BAT-', 'VSW', '+5V_S', '+5V_L', '5V_S_BOOST', '3V3_BUCK', 'VSYS', 'DOCK_5V', 'PROT_OC', 'PROT_OD', 'USB_D+', 'USB_D-') or 'SW' in n or 'PROT' in n})
