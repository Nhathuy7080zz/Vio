"""placement csv + geom2.json -> router input. usage: FARM=farm.json EXTRA=extra.json mkroute3.py place.csv out.txt [grid]"""
import csv, json, sys
g = json.load(open('geom2.json')); place = {r['ref']: r for r in csv.DictReader(open(sys.argv[1]))}
from pre import PRE, DM, DP, USB_ISLAND
KMAX = {'BAT+': 5, 'BAT-': 5, 'PROT_D': 5, 'VSYS': 5, 'VSW': 5, '+5V_S': 4, '5V_S_BOOST': 4, 'U10_SW': 4, 'U9_SW': 4, '+5V_L': 4, 'U8_SW': 3, '3V3_BUCK': 4, 'VIN5': 3, 'VBUS': 3, 'DOCK_5V': 3,
        'MOTOR_L_P': 2, 'MOTOR_L_N': 2, 'MOTOR_R_P': 2, 'MOTOR_R_N': 2, '+1V2_CAM': 2, '+2V8_CAM': 1, 'AUD_3V3': 2, 'IR_SW': 1, 'IR_LED_K': 1, 'DRV_VINT': 1, 'DRV_VCP': 1, 'U8_BST': 1, 'U8_BST_C': 1, 'U8_VCC': 1, 'GND': 2, '+3V3': 2}
def rot(x, y, r): return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[r]
pads = []; keep = []; names = {}
for ref, v in g.items():
    p = place[ref]; X, Y, a = float(p['x_mm']), float(p['y_mm']), int(float(p['angle_deg'])) % 360
    s = 'B' if p['side'] == 'bottom' else 'T'; fl = s != v['side']
    for q in v['cu']:
        if q['lay'] == '-': continue
        x, y = rot(q['x'], -q['y'] if fl else q['y'], a); w, h = (q['w'], q['h']) if a % 180 == 0 else (q['h'], q['w'])
        lay = q['lay'] if q['lay'] == 'A' else ('T' if (q['lay'] == 'T') != fl else 'B')
        net = q['net'] if q['net'] and not q['net'].startswith('unconnected') else ''
        if net: names.setdefault(net, len(names))
        pads.append((round(X + x, 4), round(Y + y, 4), w, h, {'T': 0, 'B': 3, 'A': 9}[lay], names.get(net, -1), q['dx'], q['dy'] if a % 180 == 0 else q['dx'], q['np'], int(q['shape'] in (0, 2)), ref + '.' + q['n']))
    def box(x0, y0, x1, y1, lay, kind):
        c = [rot(x, -y if s == 'B' else y, a) for x, y in ((x0, y0), (x1, y1))]
        keep.append((min(c[0][0], c[1][0]) + X, min(c[0][1], c[1][1]) + Y, max(c[0][0], c[1][0]) + X, max(c[0][1], c[1][1]) + Y, lay, kind))
    L = 0 if s == 'T' else 3
    if ref in ('J2', 'J3', 'J4', 'J5'):
        for sx in (-1, 1): box(min(sx * 3.15, sx * 4.45), -1.6, max(sx * 3.15, sx * 4.45), 2.9, L, 1)      # metal strips
    if ref in ('H1', 'H2'): keep.append((X, Y, 2.45, 0, 9, 2))
out = open(sys.argv[2], 'w'); G = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
order = sorted(names, key=names.get)
PRE = [q for q in PRE if q[1] in names]
print(G, len(order), len(pads), len(keep), len(PRE), *USB_ISLAND, file=out)
for n in order: print(n.replace(' ', '~'), KMAX.get(n.split('/')[-1], 0), 1 if n == 'GND' else 2 if n == '+3V3' else 9 if n in (DM, DP) else 0, file=out)
for p in pads: print(*p, file=out)
for k in keep: print(*k, file=out)
for q in PRE: print(*([0, names[q[1]], *q[2:]] if q[0] == 'S' else [1, names[q[1]], 0, q[2], q[3], q[2], q[3], q[4]]), file=out)
