"""Report how close the critical pads are. usage: quality.py place.csv"""
import csv, json, sys, math, re
g = json.load(open('geom2.json')); pl = {r['ref']: r for r in csv.DictReader(open(sys.argv[1]))}
def rot(x, y, r): return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[r]
def pad(s):
    r, n = s.split('.'); p = pl[r]; q = next(q for q in g[r]['cu'] if q['n'] == n); fl = ('B' if p['side'] == 'bottom' else 'T') != g[r]['side']
    x, y = rot(q['x'], -q['y'] if fl else q['y'], int(float(p['angle_deg'])) % 360); w, h = (q['w'], q['h']) if int(float(p['angle_deg'])) % 180 == 0 else (q['h'], q['w'])
    return float(p['x_mm']) + x, float(p['y_mm']) + y, w, h, p['side'][0]
def dist(a, b):
    a, b = pad(a), pad(b); dx = max(0, abs(a[0]-b[0])-(a[2]+b[2])/2); dy = max(0, abs(a[1]-b[1])-(a[3]+b[3])/2); return math.hypot(dx, dy), a[4] != b[4]
G = {'boost A': 'U9.1-L1.2 U9.1-D6.2 D6.1-C7.1 C7.2-U9.2 C6.1-U9.5 C6.2-U9.2 R12.2-U9.3 R13.1-U9.3', 'boost B': 'U10.1-L2.2 U10.1-D7.2 D7.1-C12.1 C12.2-U10.2 C11.1-U10.5 C11.2-U10.2 R15.2-U10.3 R16.1-U10.3',
     'buck': 'U8.3-L3.1 C8.1-U8.2 C8.2-U8.4 C40.1-U8.2 C40.2-U8.4 L3.2-C9.1 C9.2-U8.4 C10.1-L3.2 C41.2-U8.3 R20.1-U8.5 C42.1-U8.7 R24.2-U8.8 R25.2-U8.8',
     'decoupling': 'C46.1-U1.2 C13.1-U1.2 C44.1-U12.12 C18.1-U12.12 C27.1-U12.14 C28.1-U12.14 C45.1-U12.11 C37.1-U11.5 C25.1-U32.1 C26.1-U32.5 C22.1-U33.3 C4.1-U33.2 C50.1-J21.4 C51.1-J21.11 C52.1-J21.10 C5.1-U2.4 C17.1-U2.5 C53.1-J8.2 C47.1-MOD2.6 C48.1-J2.1 C19.1-J2.1 C49.1-MOD1.9 C20.1-MOD1.9 C21.1-MOD1.8',
     'rules': 'R36.1-J21.17 R37.1-U1.35 R53.1-U1.15 C43.1-U1.30 R1.1-U2.2 C29.1-U1.3'}
for k, v in G.items(): print(k + ':', ' '.join('%s=%.1f%s' % (s, dist(*s.split('-'))[0], '*' if dist(*s.split('-'))[1] else '') for s in v.split()))
