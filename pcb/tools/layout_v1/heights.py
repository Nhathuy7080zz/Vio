"""Height of every part above its board side, from an STL export. usage: heights.py all.stl board.stl dump.txt docs/03.json"""
import sys, re, json, numpy as np
def load(f):
    r = open(f, 'rb').read()
    if r[:5] == b'solid' and b'facet' in r[:400]: return np.array([[float(v) for v in l.split()[1:]] for l in r.decode().splitlines() if l.strip().startswith('vertex')]).reshape(-1, 3, 3)
    n = int(np.frombuffer(r[80:84], '<u4')[0]); return np.frombuffer(r[84:], np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), n)['v'].astype(float)
A, B = load(sys.argv[1]), load(sys.argv[2]); z0, z1 = B[:, :, 2].min(), B[:, :, 2].max(); print(f'board body z {z0:.3f} to {z1:.3f}, x {B[:,:,0].min():.2f}..{B[:,:,0].max():.2f}, y {B[:,:,1].min():.2f}..{B[:,:,1].max():.2f}; everything z {A[:,:,2].min():.3f} to {A[:,:,2].max():.3f}, x {A[:,:,0].min():.2f}..{A[:,:,0].max():.2f}')
H = {}
for c in json.load(open(sys.argv[4], encoding='utf8'))['components']:
    for part in str(c.get('designators', '')).split(','):
        m = re.match(r'^\s*([A-Z]+)(\d+)(?:\s*-\s*[A-Z]*(\d+))?\s*$', part)
        if m: [H.__setitem__(m[1] + str(i), c.get('height_mm')) for i in range(int(m[2]), int(m[3] or m[2]) + 1)]
P = A.reshape(-1, 3); rows = []; none = []
for l in open(sys.argv[3], encoding='utf8'):
    m = re.match(r'^(\S+) \| .*? \| (\S+) \| (top|bottom) \| ([-\d.]+) ([-\d.]+) \| \S+ \| \[(.*?)\]', l)
    if not m: continue
    a = [float(v) for v in m[6].split(',')]; cx, cy = (a[0] + a[2]) / 2, -(a[1] + a[3]) / 2; w, h = (a[2] - a[0]) / 2 + .05, (a[3] - a[1]) / 2 + .05; T = A
    lo, hi = T.min(1), T.max(1); k = (lo[:, 0] < cx + w * .8) & (hi[:, 0] > cx - w * .8) & (lo[:, 1] < cy + h * .8) & (hi[:, 1] > cy - h * .8); z = T[k][:, :, 2]
    up = (hi[k][:, 2].max() - z1) if m[3] == 'top' else (z0 - lo[k][:, 2].min())
    if up < .1: none.append(m[1])
    else: rows.append((m[1], m[3], up, H.get(m[1])))
for s in ('top', 'bottom'): r = sorted((q for q in rows if q[1] == s), key=lambda q: -q[2]); print(s, 'parts', len(r), 'highest:', ' '.join(f'{q[0]}={q[2]:.2f}' for q in r[:12]))
print('no model:', ' '.join(none)); bad = [q for q in rows if q[3] and abs(q[2] - q[3]) > .25]; print('differs from docs/03 by more than 0.25 mm:', ' '.join(f'{q[0]} {q[2]:.2f} vs {q[3]}' for q in bad) or 'none')
