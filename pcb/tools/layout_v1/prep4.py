"""Prepare the optimizer input from geom.json and a placement csv. usage: prep4.py folder_with_geom start.csv in.txt"""
import csv, json, sys, re
S = sys.argv[1]; place = {r['ref']: r for r in csv.DictReader(open(sys.argv[2]))}; out = open(sys.argv[3], 'w')
g = json.load(open(S + '/geom.json'))
refs = sorted(g)
place['J1'].update(x_mm='22.65', y_mm='3.65'); place['J21'].update(x_mm='11.45'); place['U14'].update(x_mm='22.9', y_mm='11.2', angle_deg='90', side='bottom'); place['C39'].update(x_mm='21.0', y_mm='11.05', angle_deg='180', side='top')
ROW = 0.8
# --- net weights. GND and +3V3 go to planes: pulled only through the pin pairs below.
W = {'GND': 0, '+3V3': 0.04, 'VSW': 2.2, 'VSYS': 2.5, 'BAT+': 2.2, 'BAT-': 3.5, 'VIN5': 1.0, 'VBUS': 1.0, '+5V_S': 1.8, '+5V_L': 1.3, '+1V2_CAM': 0.8, '+2V8_CAM': 0.8}
H = {'U9_SW': 8, 'U10_SW': 8, 'U8_SW': 8, 'U8_BST': 3, 'U8_BST_C': 3, 'PROT_D': 5, 'PROT_OD': 1, 'PROT_OC': 1, 'U8_FB': 3, 'U8_DIV': 2, 'U9_FB': 4, 'U10_FB': 4,
     'U9_DIV': 1.5, 'U10_DIV': 1.5, 'U8_DIV_L': 1.5, 'U8_AAM': 2, 'U8_VCC': 2, 'U8_EN': 1.5, 'DRV_VINT': 2, 'DRV_VCP': 3, '5V_S_BOOST': 1.5, '3V3_BUCK': 1.5, 'DOCK_5V': 1.5,
     'MOTOR_L_P': 1.5, 'MOTOR_L_N': 1.5, 'MOTOR_R_P': 1.5, 'MOTOR_R_N': 1.5, 'USB_D+': 3, 'USB_D-': 3, 'AUD_3V3': 1.5, 'CAM_XCLK': 1.5, 'CAM_PCLK_J': 2, 'CAM_XCLK_J': 1.2}
nets = {}
for r in refs:
    for i, p in enumerate(g[r]['pads']):
        n = p[1]
        if n and not n.startswith('unconnected'): nets.setdefault(n, []).append((r, i))
nets = {n: v for n, v in nets.items() if len(v) > 1}
nid = {n: i for i, n in enumerate(nets)}
def weight(n):
    if n in W: return W[n]
    return H.get(n.split('/')[-1], 1.0)
# --- pin pairs: ref.pad ref.pad weight
P = """U9.1 L1.2 8|U9.1 D6.2 15|D6.1 C7.1 22|C7.2 U9.2 22|C6.1 U9.5 9|C6.2 U9.2 7|L1.1 C6.1 5|R12.2 U9.3 4|R13.1 U9.3 5|R13.2 U9.2 2
U10.1 L2.2 8|U10.1 D7.2 15|D7.1 C12.1 22|C12.2 U10.2 22|C11.1 U10.5 9|C11.2 U10.2 7|L2.1 C11.1 5|R15.2 U10.3 4|R16.1 U10.3 5|R16.2 U10.2 2
C8.1 U8.2 9|C8.2 U8.4 8|C40.1 U8.2 22|C40.2 U8.4 22|U8.3 L3.1 10|L3.2 C9.1 7|C9.2 U8.4 5|C10.1 L3.2 3|C41.2 U8.3 5|R20.1 U8.5 4|C42.1 U8.7 6|C42.2 U8.4 3
R24.2 U8.8 4|R25.2 U8.8 3|R19.1 U8.1 2|R59.1 U8.1 2|R18.2 U8.6 1.5|JP1.1 C9.1 2|C14.1 JP1.2 3|R21.1 C9.1 1
C46.1 U1.2 6|C13.1 U1.2 4|C46.2 U1.1 3|C47.1 MOD2.6 2|C19.1 J2.1 2|C48.1 J2.1 3|C51.1 J21.11 5|C50.1 J21.4 5|C52.1 J21.10 5|C51.2 J21.8 1|C50.2 J21.2 1|C52.2 J21.8 1
C20.1 MOD1.9 2.5|C49.1 MOD1.9 3|C21.1 MOD1.8 3|C53.1 J8.2 4|C25.1 U32.1 5|C26.1 U32.5 5|C25.2 U32.2 2|C26.2 U32.2 2|C22.1 U33.3 4|C4.1 U33.2 4|C22.2 U33.1 1|C4.2 U33.1 2
C17.1 U2.5 4|C5.1 U2.4 4|C38.1 U2.4 2|C39.1 U14.5 5|C39.2 U14.2 2|C44.1 U12.12 8|C44.2 U12.13 4|C18.1 U12.12 5|C18.2 U12.13 3|C45.2 U12.12 3|C27.1 U12.14 4|C28.1 U12.14 6|C28.2 U12.13 3
C45.1 U12.11 4|C37.1 U11.5 4|C37.2 U11.6 4|R4.1 U11.2 2|C1.1 SW1.1 2|C1.1 Q1.2 2|D3.1 Q1.2 2|C2.1 SV2.2 1.5|C3.1 SV1.2 1.5|D5.1 D1.1 2|D5.2 J1.A12 0.5|U14.1 J1.A6 5|U14.3 J1.A7 5|R26.1 J1.A5 2|R27.1 J1.B5 2
R37.1 U1.35 5|R53.1 U1.15 5|R36.1 J21.17 5|C31.1 J21.6 2|C30.1 J8.5 2|C29.1 U1.3 6|C29.2 U1.1 1|R28.2 U1.3 2|C10.2 U8.4 1.5|C43.1 U1.30 3|C43.2 U1.40 0.5|R1.1 U2.2 3|R2.2 U2.1 1|R50.2 C21.1 2|R48.1 J5.6 1|F2.1 C12.1 3""".replace('\n', '|').split('|')
def pad(s):
    r, n = s.rsplit('.', 1); return refs.index(r), next(i for i, p in enumerate(g[r]['pads']) if p[0] == n)
FIXED = set('U1 J21 H1 H2 J1 U14 C39'.split())
# region of the part CENTRE: x0 y0 x1 y1, rotations, sides
def region(r):
    p = place[r]; x, y, a = float(p['x_mm']), float(p['y_mm']), int(float(p['angle_deg'])) % 360
    s = 'B' if p['side'] == 'bottom' else 'T'
    if r in FIXED: return (x, y, x, y, [a], s)
    if r == 'J1': return (24.0, y, 30.5, y, [a], s)
    if r == 'J12': return (35.1, 7.55, 41.0, 7.8, [a], s)
    if r == 'J8': return (33.56, 6.0, 42.55, 33.02, [90, 270], s)
    if r == 'J5': return (41.0, y, 47.5, y, [a], s)
    if r in ('J2', 'J4'): return (6.3, y, 47.8, y, [a], s)
    if r == 'J3': return (6.3, y, 47.8, y, [a], s)
    if r == 'J6': return (2.3, 1.3, 25, 37.7, [0, 90, 180, 270], 'TB')
    if r == 'MOD1': return (x, 11.5, x, 26, [90, 270], 'TB')
    if r in ('SV1', 'SV2', 'SW1', 'RT1'): return (0, 0, 58, 39, [0, 90, 180, 270], 'TB')
    if r == 'M1': return (26, 33, 50, 37.95, [0, 180], 'TB')
    if r == 'M2': return (7, 1.05, 50, 11.2, [0, 180], 'TB')
    if r in ('L1', 'L2', 'L3', 'U8', 'U9', 'U10', 'D6', 'D7', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12', 'C40', 'SW2', 'SW3'): return (0, 0, 58, 39, [0, 90, 180, 270], s)
    if r in ('U2', 'U12', 'MOD2', 'J1', 'JP1'): return (0, 0, 58, 39, [0, 90, 180, 270], s)
    return (0, 0, 58, 39, [0, 90, 180, 270], 'TB')
print(len(refs), len(nets), file=out)
cls = {}
for r in refs:
    q = g[r]; p = place[r]; flip = q['side'] == 'B'
    # express geometry as if on top: undo the y mirror of bottom parts
    t = lambda rc: [rc[0], -rc[3], rc[2], -rc[1]] if flip else rc
    own = [t(c) for c in q['court']['B' if flip else 'T']]
    opp = [t(c) for c in q['court']['T' if flip else 'B']]
    pads = [[p2[2], -p2[3] if flip else p2[3], p2[4], p2[5], p2[6], p2[1]] for p2 in q['pads']]
    LBL = {'MOD1': 2.65, 'M1': 2.65, 'M2': 2.65, 'SV1': 2.55, 'SV2': 2.55, 'J6': 2.6}
    if r in LBL:
        xs = [a[0] for a in pads]; own.append([min(xs) - .5, 0.95, max(xs) + .5, 0.85 + LBL[r]])
    if r == 'J12': own.append([-1.7, -2.35, 1.7, -1.1])
    # room for the names printed beside sockets and wire rows
    NAME = {'J2': (3.1, -4.35), 'J3': (6.0, -4.35), 'J4': (6.2, -4.35), 'J5': (4.2, -4.35)}
    if r in NAME: w, y = NAME[r]; own.append([-w / 2, y, w / 2, -2.8])
    if r in ('SV1', 'SV2'): own.append([2.95, -0.9, 4.25, 3.2])
    if r == 'J6': own.append([2.25, -0.95, 3.55, 3.15])
    if not opp:
        opp = [[x - w / 2 - .25, y - h / 2 - .25, x + w / 2 + .25, y + h / 2 + .25] for x, y, w, h, hole, _ in pads if hole]
    x0, y0, x1, y1, rots, sides = region(r)
    k = cls.setdefault((q['fp'], sides, tuple(rots), x0 == x1 or y0 == y1), len(cls))
    print(r, float(p['x_mm']), float(p['y_mm']), int(float(p['angle_deg'])) % 360, 0 if p['side'] == 'top' else 1, k, 1 if r in FIXED else 0, file=out)
    print(x0, y0, x1, y1, len(rots), *rots, (1 if 'T' in sides else 0) + (2 if 'B' in sides else 0), file=out)
    print(len(own), *[v for c in own for v in c], file=out)
    print(len(opp), *[v for c in opp for v in c], file=out)
    print(len(pads), *[f'{a[0]} {a[1]} {nid.get(a[5], -1)}' for a in pads], file=out)
print(*[weight(n) for n in nets], file=out)
prs = [(pad(a), pad(b), float(w)) for a, b, w in (s.split() for s in P)]
print(len(prs), file=out)
for a, b, w in prs: print(*a, *b, w, file=out)
# static keepouts: side(0 top,1 bottom) rect
KO = [(0, -1, .4, 1.2, 6.5), (1, -1, .4, 1.2, 6.5), (0, -1, 32.5, 1.2, 38.6), (1, -1, 32.5, 1.2, 38.6), (0, 5.2, 16.65, 12.8, 24.85), (0, 10.3, 15.7, 21.0, 16.65), (0, 20.3, 15.3, 21.8, 16.8), (1, 20.4, 13.3, 22.65, 16.8), (1, 22.6, 13.0, 24.1, 14.8), (0, 22.4, 10.7, 23.3, 11.4), (0, 22.55, 13.05, 23.25, 13.75)]
print(len(KO), file=out)
for k in KO: print(*k, file=out)
json.dump(list(nets), open(S + '/nets.json', 'w'))
print('parts', len(refs), 'nets', len(nets), 'classes', len(cls))
