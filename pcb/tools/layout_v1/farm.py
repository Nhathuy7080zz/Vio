"""Reserve via clusters at high-current pads before routing. usage: farm.py place.csv farm.json"""
import csv, json, math, sys, os
os.environ['FARM'] = 'none'
from pre import PRE
g = json.load(open('geom2.json')); pl = {r['ref']: r for r in csv.DictReader(open(sys.argv[1]))}
def rot(x, y, r): return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[r]
P = []
for ref, v in g.items():
    p = pl[ref]; X, Y, a = float(p['x_mm']), float(p['y_mm']), int(float(p['angle_deg'])) % 360; fl = ('B' if p['side'] == 'bottom' else 'T') != v['side']
    for q in v['cu']:
        if q['lay'] == '-': continue
        x, y = rot(q['x'], -q['y'] if fl else q['y'], a); w, h = (q['w'], q['h']) if a % 180 == 0 else (q['h'], q['w'])
        P.append(dict(ref=ref, n=q['n'], net=q['net'] or '-', x=X + x, y=Y + y, w=w, h=h, lay=q['lay'] if q['lay'] == 'A' else ('T' if (q['lay'] == 'T') != fl else 'B'), hole=max(q['dx'], q['dy'])))
STRIP = []
for r in ('J2', 'J3', 'J4', 'J5'):
    p = pl[r]; a = int(float(p['angle_deg'])) % 360
    for sx in (-1, 1):
        c = [rot(x, -y if p['side'] == 'bottom' else y, a) for x, y in ((sx * 3.15, -1.6), (sx * 4.45, 2.9))]; X, Y = float(p['x_mm']), float(p['y_mm'])
        STRIP.append((min(c[0][0], c[1][0]) + X, min(c[0][1], c[1][1]) + Y, max(c[0][0], c[1][0]) + X, max(c[0][1], c[1][1]) + Y))
VI = [(q[2], q[3], (.45, .6)[q[4]], (.2, .3)[q[4]], q[1]) for q in PRE if q[0] == 'V']; SG = [(q[2], *q[3:8], q[1]) for q in PRE if q[0] == 'S']; OUT = []
rd = lambda p, x, y: math.hypot(max(0, abs(x - p['x']) - p['w'] / 2), max(0, abs(y - p['y']) - p['h'] / 2))
def sd(s, x, y):
    _, x1, y1, x2, y2, w, _ = s; L = (x2 - x1) ** 2 + (y2 - y1) ** 2; t = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / L)) if L else 0
    return math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) - w / 2
def okv(net, x, y, d, h):
    r = d / 2
    if min(x, y, 58 - x, 39 - y) < .35 + r: return False
    for p in P:
        q = rd(p, x, y)
        if p['net'] != net and q < r + .17: return False
        if p['lay'] != 'A' and q < r + .08: return False
        if p['hole'] and math.hypot(x - p['x'], y - p['y']) < p['hole'] / 2 + h / 2 + .3: return False
    for vx, vy, vd, vh, vn in VI:
        c = math.hypot(x - vx, y - vy)
        if c < (vh + h) / 2 + .27 or c < (vd + d) / 2 + (.02 if vn == net else .17): return False
    if any(s[6] != net and sd(s, x, y) < r + .17 for s in SG): return False
    if any(a - r < x < c + r and b - r < y < e + r for a, b, c, e in STRIP): return False
    return all(math.hypot(x - float(pl[k]['x_mm']), y - float(pl[k]['y_mm'])) > 2.45 + r for k in ('H1', 'H2'))
def oks(net, lay, x1, y1, x2, y2, w):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / .1) + 1)
    for i in range(n):
        x, y = x1 + (x2 - x1) * i / (n - 1), y1 + (y2 - y1) * i / (n - 1)
        if any(p['net'] != net and p['lay'] in ('A', lay) and rd(p, x, y) < w / 2 + .17 for p in P): return False
        if any(v[4] != net and math.hypot(x - v[0], y - v[1]) < v[2] / 2 + w / 2 + .17 for v in VI): return False
        if any(s[6] != net and s[0] == (0 if lay == 'T' else 3) and sd(s, x, y) < w / 2 + .17 for s in SG): return False
    return True
def oki(net, x1, y1, x2, y2, w):   # a strip on In1
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / .1) + 1)
    for i in range(n):
        x, y = x1 + (x2 - x1) * i / (n - 1), y1 + (y2 - y1) * i / (n - 1)
        if any(p['net'] != net and p['hole'] and rd(p, x, y) < w / 2 + .17 for p in P) or any(v[4] != net and math.hypot(x - v[0], y - v[1]) < v[2] / 2 + w / 2 + .17 for v in VI) or any(s[6] != net and s[0] == 1 and sd(s, x, y) < w / 2 + .17 for s in SG): return False
        if 9.5 < x < 22.1 and 14.7 < y < 17.65: return False   # ground patch under the USB pair
    return True
def farm(ref, num, n, k, reach=1.6):
    mine = []
    d, h = ((.45, .2), (.6, .3))[k]; r = d / 2; got = 0
    pads = [p for p in P if p['ref'] == ref and p['n'] == num]
    for p in pads:
        net, lay = p['net'], p['lay'] if p['lay'] != 'A' else 'B'; w = min(.6, p['w'], p['h']) if k else min(.4, p['w'], p['h']); c = []
        for sx, sy in SIDE.get(f'{ref}.{num}', ((1, 0), (-1, 0), (0, 1), (0, -1))):
            for o in [i * .1 for i in range(0, int(reach * 10))]:
                L = p['h'] / 2 if sx else p['w'] / 2
                for t in [i * .1 for i in range(-int(L * 10) - 2, int(L * 10) + 3)]:
                    x = p['x'] + (sx * (p['w'] / 2 + r + .09 + o) if sx else t); y = p['y'] + (sy * (p['h'] / 2 + r + .09 + o) if sy else t); x, y = round(x, 2), round(y, 2)
                    cl = max(-L + w / 2, min(L - w / 2, t)) if L > w / 2 else 0
                    c.append((o + abs(t) * .25, x, y, (x, y, p['x'] + sx * (p['w'] / 2 - .15), y) if sx else (x, y, x, p['y'] + sy * (p['h'] / 2 - .15))))
        for _, x, y, s in sorted(c):
            if got >= n: break
            if okv(net, x, y, d, h) and oks(net, lay, *s, w):
                s = tuple(round(q, 3) for q in s); VI.append((x, y, d, h, net)); L = 0 if lay == 'T' else 3; SG.append((L, *s, w, net)); OUT.append(('V', net, x, y, k)); OUT.append(('S', net, L, *s, round(w, 3))); got += 1; mine.append((x, y))
    if len(mine) > 1 and net not in ('GND', '+3V3'):   # tie the cluster together on In1, so that the router lands on it
        left = mine[1:]; done = mine[:1]
        while left:
            a, c = min(((a, c) for a in done for c in left), key=lambda t: math.hypot(t[0][0] - t[1][0], t[0][1] - t[1][1])); left.remove(c); done.append(c)
            for m in ((a[0], c[1]), (c[0], a[1])):
                S = [s for s in ((*a, *m), (*m, *c)) if s[:2] != s[2:]]
                if all(oki(net, *s, .6) for s in S): [(SG.append((1, *s, .6, net)), OUT.append(('S', net, 1, *s, .6))) for s in S]; break
            else: print('no In1 tie', ref, a, c)
    print(f'{ref}.{num} {pads[0]["net"].split("/")[-1]} {got}/{n}', end=' | ')
JOBS = """Q9.3 3 1|Q10.3 3 1|JP1.2 4 1|JP1.1 3 1|U8.4 3 0|U9.2 2 0|U10.2 2 0|C40.2 3 0|J21.15 2 0|C7.2 2 0|C12.2 2 0|C9.2 2 0|Q9.6 2 1|Q9.7 2 1|Q10.6 2 1|Q10.7 2 1|L2.1 3 1|C44.1 2 0|C7.1 3 1|C8.1 3 1|D7.1 2 1|F2.1 3 1|F2.2 2 1|D1.1 2 1|D1.2 2 1|D3.2 2 1|D2.1 2 1
C6.2 2 0|C11.2 1 0|C8.2 2 0|C10.2 1 0|C1.2 2 0|C2.2 1 0|C3.2 1 0|C4.2 1 0|C5.2 2 0|C14.2 2 0|C14.1 1 1|C13.2 1 0|C46.2 1 0|C18.2 1 0|C28.2 1 0|C27.2 1 0|D5.2 2 0|U33.1 1 0|U32.2 1 0|C22.2 1 0|C20.2 1 0|C49.2 1 0""".replace('\n', '|').split('|')
SIDE = {'L2.1': ((1, 0),)}
FAR = {'L2.1': 2, 'D1.1': 2.2, 'D1.2': 2.2, 'D2.1': 2.2, 'D3.2': 2.2, 'Q9.3': 3, 'Q10.3': 3, 'C40.2': 2.2, 'U8.4': 2.2, 'J21.15': 2.2, 'C18.1': 3, 'C7.1': 2.4, 'C8.1': 2.4, 'C11.1': 2.4, 'Q9.6': 3.5, 'Q9.7': 3.5, 'U10.2': 2.6, 'C9.2': 2.6, 'JP1.2': 4, 'C14.1': 4, 'Q10.6': 3.5, 'Q10.7': 3.5, 'C44.1': 3, 'U9.2': 2.4}
for j in JOBS: a, n, k = j.split(); farm(*a.split('.'), int(n), int(k), FAR.get(a, 1.6))
json.dump(OUT, open(sys.argv[2], 'w')); print('\nvias', sum(q[0] == 'V' for q in OUT))
