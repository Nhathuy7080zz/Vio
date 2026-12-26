"""Shapes of the flexible parts between body and head (camera flat cable, wire looms) for every head tilt.
Each one is an elastic strip or wire seen from the side (X, Z): fixed length, fixed at the body end, turning with the head at
the other end, pushed out of circles and convex polygons. solve() finds the bending shape of least energy from +45 deg down
to -22 deg, each tilt starting from the one before. Results are cached in flex.json (key = all inputs)."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import hashlib, json, math, pathlib, subprocess, sys, tempfile
import datums as D

CACHE = pathlib.Path(__file__).parent / "flex.json"
TILTS = [-22 + 2.75 * k for k in range(25)] + [45.0]
RAD = math.pi / 180

def rot(p, h):
    c, s = math.cos(h * RAD), math.sin(h * RAD); x, z = p[0] - D.PX, p[1] - D.PZ
    return (D.PX + c * x - s * z, D.PZ + s * x + c * z)

def halfplanes(P):
    """convex polygon -> rows (nx, nz, c), inside where n.p <= c"""
    n = len(P); k = 1 if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(n)) > 0 else -1; out = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz); u = (dz / l * k, -dx / l * k)
        out.append((u[0], u[1], u[0] * a[0] + u[1] * a[1]))
    return out

def _solve(q, tilts, ds, warm=None):
    """q: start, start_deg, end (head frame), end_deg, rmin, guess [[x, z, head_frame]] at the first tilt,
    circles [[x, z, r, head]], polys [[head, [x, z], ...]] both already grown by half the thickness and the wanted gap"""
    import numpy as np
    from scipy.optimize import minimize
    ds = np.array(ds); n = len(ds); L2 = (ds[1:] + ds[:-1]) / 2; out = {}; t = warm
    for h in tilts:
        C = np.array([(*(rot(c[:2], h) if c[3] else c[:2]), c[2]) for c in q["circles"]])
        PL = [np.array(halfplanes([rot(p, h) if P[0] else p for p in P[1:]])) for P in q["polys"]]
        end = rot(q["end"], h); a1 = None if q["end_deg"] is None else (q["end_deg"] + h) * RAD
        x0, z0 = q["start"]; a0 = None if q["start_deg"] is None else q["start_deg"] * RAD
        if t is None:
            g = np.array([rot(p[:2], h) if p[2] else p[:2] for p in q["guess"]]); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(g, axis=0).T))])
            S = np.concatenate([[0], np.cumsum(ds)]); S = S * l[-1] / S[-1]
            t = np.unwrap(np.arctan2(np.diff(np.interp(S, l, g[:, 1])), np.diff(np.interp(S, l, g[:, 0])))); ws = (300, 3000, 30000, 100000)
        else: ws = (1000, 10000, 100000)
        def pts(t): return x0 + np.concatenate([[0], np.cumsum(np.cos(t) * ds)]), z0 + np.concatenate([[0], np.cumsum(np.sin(t) * ds)])
        def f(t, w):
            x, z = pts(t); gx, gz, gt = np.zeros(n + 1), np.zeros(n + 1), np.zeros(n)
            k = np.diff(t) / L2; E = 0.5 * np.sum(k * k * L2); gt[1:] += k; gt[:-1] -= k
            v = np.maximum(0, np.abs(k) - 1 / q["rmin"]); E += 20 * w * np.sum(v * v); g = 40 * w * v * np.sign(k) / L2; gt[1:] += g; gt[:-1] -= g
            for a, i in ((a0, 0), (a1, -1)):
                if a is not None:
                    e = (t[i] - a + math.pi) % (2 * math.pi) - math.pi if i == -1 else t[i] - a
                    E += 20 * w * e * e; gt[i] += 40 * w * e
            ex, ez = x[-1] - end[0], z[-1] - end[1]; E += w * (ex * ex + ez * ez); gx[-1] += 2 * w * ex; gz[-1] += 2 * w * ez
            if len(C):
                dx, dz = x[:, None] - C[None, :, 0], z[:, None] - C[None, :, 1]; r = np.hypot(dx, dz) + 1e-9
                v = np.maximum(0, C[None, :, 2] - r); E += w * np.sum(v * v); gx -= np.sum(2 * w * v * dx / r, 1); gz -= np.sum(2 * w * v * dz / r, 1)
            for R in PL:
                m = np.outer(x, R[:, 0]) + np.outer(z, R[:, 1]) - R[:, 2]; i = np.argmax(m, 1); v = np.maximum(0, -m[np.arange(n + 1), i])
                E += w * np.sum(v * v); gx -= 2 * w * v * R[i, 0]; gz -= 2 * w * v * R[i, 1]
            Sx, Sz = np.cumsum(gx[::-1])[::-1][1:], np.cumsum(gz[::-1])[::-1][1:]
            return E, gt + ds * (-np.sin(t) * Sx + np.cos(t) * Sz)
        for w in ws: t = minimize(f, t, args=(w,), jac=True, method="L-BFGS-B", options=dict(maxiter=3000, maxfun=4000, ftol=1e-13, gtol=1e-8)).x
        x, z = pts(t); err = math.hypot(x[-1] - end[0], z[-1] - end[1]); bad = 0.0
        if len(C): bad = max(bad, float((C[None, :, 2] - np.hypot(x[:, None] - C[None, :, 0], z[:, None] - C[None, :, 1])).max()))
        for R in PL: bad = max(bad, float((-(np.outer(x, R[:, 0]) + np.outer(z, R[:, 1]) - R[:, 2]).max(1)).max()))
        out[h] = dict(pts=[[round(float(a), 3), round(float(b), 3)] for a, b in zip(x, z)], end_error=round(err, 3), intrusion=round(bad, 3),
                      rmin=round(float(1 / np.abs(np.diff(t) / L2).max()), 2), t=t)
    return out

def _one(job):
    """solved poses and the shortest side-view length at the tilts in taut"""
    q, ds, taut = job; H = sorted(TILTS, reverse=True); r = _solve(q, H, ds); T = []
    ok = lambda s: s["end_error"] < 0.15 and s["intrusion"] < 0.15
    for h in taut:                                                                            # shorten until the shape breaks
        near = min(H, key=lambda a: abs(a - h)); lo, hi, w = 0.5, 1.0, r[near]["t"]
        if not ok(_solve(q, [h], ds, w)[h]): T.append([h, None]); continue
        for _ in range(8):
            m = (lo + hi) / 2; s = _solve(q, [h], [d * m for d in ds], w)[h]
            if ok(s): hi, w = m, s["t"]
            else: lo = m
        T.append([h, round(hi * sum(ds), 2)])
    H = sorted(TILTS)
    return dict(name=q["name"], head_deg=H, pts=[r[h]["pts"] for h in H], end_error=[r[h]["end_error"] for h in H], intrusion=[r[h]["intrusion"] for h in H], rmin=[r[h]["rmin"] for h in H], taut=T)

def solve(jobs):
    """jobs [(q, ds, taut)] -> list of {"head_deg", "pts", "end_error", "intrusion", "rmin", "taut"}; new ones are solved side by side"""
    key = [hashlib.sha1(json.dumps([*j, TILTS]).encode()).hexdigest() for j in jobs]
    db = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    new = [i for i, k in enumerate(key) if k not in db]
    if new:
        with tempfile.TemporaryDirectory() as tmp:                                          # own processes: safe from any caller
            run = []
            for n, i in enumerate(new):
                f = pathlib.Path(tmp, f"{n}.json"); f.write_text(json.dumps(jobs[i])); run.append((f, subprocess.Popen([sys.executable, __file__, str(f)])))
            for f, p in run:
                if p.wait(): raise RuntimeError("flex.py failed on " + f.name)
            res = [json.loads(f.read_text()) for f, _ in run]
        names = {jobs[i][0]["name"] for i in new}
        db = {k: v for k, v in db.items() if v["name"] not in names or k in key}
        db.update({key[i]: r for i, r in zip(new, res)}); CACHE.write_text(json.dumps(db))
    return [db[k] for k in key]

if __name__ == "__main__":
    f = pathlib.Path(sys.argv[1]); f.write_text(json.dumps(_one(json.loads(f.read_text()))))
