"""Copper resistance of the main power paths, milliohm. usage: irsolve.py dump.json"""
import json, sys, math, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from PIL import Image, ImageDraw
D = json.load(open(sys.argv[1])); RS = [.491, 1.13, 1.13, .491]
JOB = [('BAT+', 'J12.1', 'Q1.3', 2.1), ('BAT-', 'J12.2', 'Q9.2 Q9.3 Q10.2 Q10.3', 2.1), ('VSYS', 'Q1.2', 'SW1.1', 2.1), ('VSW', 'SW1.2', 'L2.1', 1.9), ('VSW', 'SW1.2', 'U12.12', .8), ('VSW', 'SW1.2', 'L1.1', .9), ('5V_S_BOOST', 'D7.1', 'F2.1', 1.3), ('+5V_S', 'F2.2', 'SV1.2', .65), ('+5V_S', 'F2.2', 'SV2.2', .8),
       ('+5V_L', 'D6.1', 'U8.2', .7), ('3V3_BUCK', 'L3.2', 'JP1.1', 1.0), ('+3V3', 'JP1.2', 'U1.2', .48), ('+3V3', 'JP1.2', 'MOD1.9', .27), ('+3V3', 'JP1.2', 'J5.1', .2), ('VIN5', 'D2.1', 'D3.2', 1.4), ('VIN5', 'D1.1', 'D3.2', 1.4), ('VIN5', 'D1.1', 'U2.4', .5), ('VBUS', 'J1.A4 J1.A9 J1.B4 J1.B9', 'D1.2', 1.5)]
out = []; tot = 0; cache = {}
def build(net):
    G = .1 if net == '+3V3' else .05; NX, NY = int(58 / G) + 1, int(39 / G) + 1; d = D[net]; ids = []; n = 0
    for i in range(4):
        im = Image.new('1', (NX, NY)); dr = ImageDraw.Draw(im)
        for rings in d['poly'][str(i)]:
            t = Image.new('1', (NX, NY)); q = ImageDraw.Draw(t); q.polygon([(x / G, y / G) for x, y in rings[0]], fill=1)
            for h in rings[1:]: q.polygon([(x / G, y / G) for x, y in h], fill=0)
            im.paste(1, mask=t)
        a = np.array(im); m = -np.ones(a.shape, int); m[a] = np.arange(n, n + a.sum()); n += int(a.sum()); ids.append(m)
    r, c, v = [], [], []
    def link(a, b, g): r.extend((a, b, a, b)); c.extend((b, a, a, b)); v.extend((-g, -g, g, g))
    for i, m in enumerate(ids):
        for a, b in ((m[:, :-1], m[:, 1:]), (m[:-1], m[1:])):
            k = (a >= 0) & (b >= 0); A, B = a[k], b[k]; g = np.full(len(A), 1 / RS[i]); r += [A, B, A, B]; c += [B, A, A, B]; v += [-g, -g, g, g]
    r2, c2, v2 = [], [], []; vl = []
    for x, y, h in d['vias']:
        k = [(i, ids[i][round(y / G), round(x / G)]) for i in range(4)]; k = [(i, q) for i, q in k if q >= 0]
        for (i, a), (j, b) in zip(k, k[1:]):
            L = {(0, 1): .21, (1, 2): 1.07, (2, 3): .21}; z = sum(w for (p, q), w in L.items() if i <= p and q <= j); g = math.pi * h * .018 / (1.72e-2 * z); vl.append((a, b, g, x, y, h)); r2 += [a, b, a, b]; c2 += [b, a, a, b]; v2 += [-g, -g, g, g]
    M = sp.csr_matrix((np.concatenate(v + [np.array(v2, float)]), (np.concatenate(r + [np.array(r2, int)]), np.concatenate(c + [np.array(c2, int)]))), (n, n)); return G, ids, M, vl
for net, s, t, I in JOB:
    if net not in cache: cache[net] = build(net)
    G, ids, M, vl = cache[net]; n = M.shape[0]
    def nodes(refs):
        o = []
        for q in refs.split():
            for x, y, l in D[net]['pads'][q]:
                for i in range(4):
                    if l in (9, i):
                        k = ids[i][max(0, round(y / G) - 3):round(y / G) + 4, max(0, round(x / G) - 3):round(x / G) + 4]; o += list(k[k >= 0])
        return np.unique(o)
    S, T = nodes(s), nodes(t); u = np.zeros(n); fix = np.zeros(n, bool); fix[S] = fix[T] = True; u[S] = 1
    ncomp, lab = sp.csgraph.connected_components(M, directed=False); live = (lab == lab[S[0]]) & ~fix
    A = M[live][:, live].tocsc(); rhs = -M[live][:, fix] @ u[fix]; u[live] = sl.spsolve(A, rhs) if live.any() else 0
    cur = (M @ u)[S].sum(); R = 1 / cur if cur > 1e-12 else 9999; top = max(((abs(u[a] - u[c]) * g / cur * I, x, y, h) for a, c, g, x, y, h in vl if h < .5), default=(0, 0, 0, 0)); J = (0, 0, 0, 0)
    for i, m in enumerate(ids):   # highest sheet current, averaged over 0.3 mm, outside the end pads
        gx = np.zeros(m.shape); gy = np.zeros(m.shape); U = np.where(m >= 0, u[np.maximum(m, 0)], np.nan)
        gx[:, :-1] = np.nan_to_num(np.abs(U[:, 1:] - U[:, :-1])); gy[:-1] = np.nan_to_num(np.abs(U[1:] - U[:-1])); D2 = np.hypot(gx, gy) / RS[i] / cur * I / G if cur > 1e-12 else gx * 0
        k = max(1, round(.3 / G)); C = np.pad(D2.cumsum(0).cumsum(1), ((1, 0), (1, 0))); D2 = (C[k:, k:] - C[:-k, k:] - C[k:, :-k] + C[:-k, :-k]) / k / k
        for r in (S, T):
            yy, xx = np.nonzero(np.isin(m, r)); 
            for y, x in set(zip((yy * G // .5), (xx * G // .5))): D2[max(0, int((y * .5 - 1) / G)):int((y * .5 + 1.5) / G), max(0, int((x * .5 - 1) / G)):int((x * .5 + 1.5) / G)] = 0
        w = np.unravel_index(D2.argmax(), D2.shape)
        if D2[w] * (2 if i in (1, 2) else 1) > J[0]: J = (D2[w] * (2 if i in (1, 2) else 1), i, w[1] * G + .15, w[0] * G + .15)
    out.append(f'{net}:{s.split()[0]}>{t.split()[0]} {R:.1f}mR {R*I:.0f}mV via {top[0]:.2f}A@{top[1]:.1f},{top[2]:.1f}/{top[3]} dens {J[0]:.1f}A/mm@{J[2]:.1f},{J[3]:.1f} L{J[1]}'); tot += R * I * I
print(sys.argv[1], f'sum I2R {tot:.0f} mW |', ' | '.join(out))
