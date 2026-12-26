"""Host Python. Checks the exported STEP/STL of the printed parts.

  python verify_exports.py [--layout path/layout.json] [--jobs N] [--export dir]

1. each STEP is one closed valid solid; volume and bounding box against the layout version
2. each STL is closed, manifold, one body, in mm, fits a 220 bed; area overhanging more than 45 degrees
3. the whole check of cad/layout/check_layout.py with the exported solids in place of the modelled ones
4. no exported file over 50 MB, no user name or local path in any of them
Writes <export>/verify_log.txt (default cad/export). Exit code 1 on any failure.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import io, sys, time, pathlib, contextlib, subprocess, tempfile, zipfile
from multiprocessing import Pool

sys.dont_write_bytecode = True                  # cad/layout is read only for us
SRC = pathlib.Path(__file__).resolve().parent
CAD = SRC.parent
sys.path.insert(0, str(CAD / "layout"))
_args = sys.argv[1:]
_opt = lambda k, d=None: _args[_args.index(k) + 1] if k in _args else d
if "--export" in _args:
    os.environ["VIO_EXPORT_DIR"] = str(pathlib.Path(_opt("--export")).resolve() / "step")
if "--layout" in _args:
    os.environ["VIO_LAYOUT"] = str(pathlib.Path(_opt("--layout")).resolve())

import numpy as np
from build123d import import_step
sys.path.insert(1, str(SRC))
import layout as G
import fastgeo as F
from printbed import TRACKS, turner

EXPORT = F.EXPORT.parent


def volume(x):
    if x is None:
        return 0.0
    if isinstance(x, list):
        return sum(volume(i) for i in x)
    return sum(s.volume for s in x.solids())


def differences(a, b, n=400000, skin=0.08):
    """(mm3 only in a, mm3 only in b) by random points, for shapes whose boolean fails because nearly every face coincides.
    A point counts when its neighbours 0.08 away in all six directions agree: meshes of round faces differ by less"""
    ra, rb = F.Rays(F.triangles(F.ready(a))), F.Rays(F.triangles(F.ready(b)))
    lo, hi = np.minimum(ra.tri.min((0, 1)), rb.tri.min((0, 1))), np.maximum(ra.tri.max((0, 1)), rb.tri.max((0, 1)))
    p = np.random.default_rng(1).random((n, 3)) * (hi - lo) + lo
    cell = float(np.prod(hi - lo)) / n
    ia, ib = ra.inside(p), rb.inside(p)
    out = []
    for r, s, m in ((ra, rb, ia & ~ib), (rb, ra, ib & ~ia)):
        q = p[m]
        for d in np.concatenate([np.eye(3), -np.eye(3)]) * skin:
            if len(q):
                q = q[r.inside(q + d) & ~s.inside(q + d)]
        out.append(len(q) * cell)
    return out


def stl_report(path, step_dims):
    raw = path.read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    tri = rec["v"].astype(float)
    pts, idx = np.unique(np.round(tri.reshape(-1, 3), 3), axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    he = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, counts = np.unique(np.sort(he, axis=1), axis=0, return_counts=True)
    closed = bool((counts == 2).all())
    oriented = len(np.unique(he, axis=0)) == len(he)
    parent = list(range(len(pts)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in he:
        ra, rb = root(int(a)), root(int(b))
        if ra != rb:
            parent[ra] = rb
    bodies = len({root(int(i)) for i in np.unique(f)})
    lo, hi = pts.min(0), pts.max(0)
    dims = hi - lo
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(cr, axis=1) / 2
    nz = cr[:, 2] / np.maximum(2 * area, 1e-12)
    over = (nz < -0.7072) & (tri[:, :, 2].max(1) > lo[2] + 0.15)
    bed = (nz < -0.999) & (tri[:, :, 2].max(1) <= lo[2] + 0.05)
    signed = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6)
    return dict(tris=n, closed=closed, oriented=bool(oriented), bodies=bodies, dims=dims,
                mm=bool(np.allclose(sorted(dims), sorted(step_dims), atol=0.2)),
                fits=bool(dims[0] <= 220 and dims[1] <= 220 and dims[2] <= 250),
                overhang=float(area[over].sum()), bed=float(area[bed].sum()), volume=signed)


def part_job(name):
    fails = []
    L = F.load()
    p = next(q for q in L["parts"] if q["name"] == name)
    f = EXPORT / "step" / f"{name}.step"
    if not f.exists():
        return name, None, [f"{name}: no STEP export"]
    s = import_step(str(f))
    sols = list(s.solids())
    valid = all(x.is_valid for x in sols)
    shells = sum(len(x.shells()) for x in sols)
    if len(sols) != 1 or not valid or shells != 1:
        fails.append(f"{name}: STEP has {len(sols)} solids, {shells} shells, valid={valid}")
    model = G.build_part(p)
    a, b = sols[0].bounding_box(), model.bounding_box()
    dbb = max(abs(x - y) for x, y in zip(tuple(a.min) + tuple(a.max), tuple(b.min) + tuple(b.max)))
    ve, vm = volume(s), volume(model)
    try:
        common = F.common_volume(F.ready(s.wrapped), F.ready(model.wrapped))
        if common < 0.5 * min(ve, vm):                # the boolean failed silently: not a measurement
            raise ValueError("boolean")
        added, removed = ve - common, vm - common
    except Exception:
        added, removed = differences(s.wrapped, model.wrapped)
    # the finishing only takes a little away; anything else means that a feature was lost or built wrongly in Fusion
    lugs = name.startswith("track_")
    if abs(ve - vm) > (0.3 if lugs else 0.03) * vm + 3 or added > 0.005 * vm + 3 or dbb > 0.4:
        fails.append(f"{name}: differs from the layout (volume {ve:.0f} / {vm:.0f}, added {added:.0f}, box {dbb:.2f})")
    row = dict(vol=ve, model=vm, added=added, removed=removed, dbb=dbb, stl=None)
    st = EXPORT / "stl" / f"{name}.stl"
    if not st.exists():
        fails.append(f"{name}: no STL export")
    else:
        turn = turner(p.get("print_down") or TRACKS.get(name, "-Z"))
        q = np.array([turn(v.X, v.Y, v.Z) for v in sols[0].tessellate(0.02, 0.2)[0]])
        r = stl_report(st, q.max(0) - q.min(0))
        row["stl"] = r
        for key in ("closed", "oriented", "mm", "fits"):
            if not r[key]:
                fails.append(f"{name}: STL not {key}")
        if r["bodies"] != 1:
            fails.append(f"{name}: STL has {r['bodies']} bodies")
        if abs(r["volume"] - ve) > max(0.02 * ve, 5):
            fails.append(f"{name}: STL volume {r['volume']:.0f} against STEP {ve:.0f}")
    return name, row, fails


def publishable():
    """the repository is public: no file over 50 MB, no user name and no local path in any of them"""
    who = {w for w in (os.environ.get("USERNAME"), os.environ.get("USER"), pathlib.Path.home().name) if w and len(w) > 2}
    words = [w.lower().encode() for w in who] + [b":\\users", b":\\\\users", b":/users/", b"/home/", b"@gmail."]     # STEP doubles its backslashes
    words += [w.decode().encode("utf-16-le") for w in words]
    fails, n = [], 0

    def scan(label, data):
        nonlocal n
        n += 1
        low = data.lower()
        hit = [w.decode("latin-1").replace("\0", "") for w in words if w in low]
        if hit:
            fails.append(f"{label}: contains {len(hit)} private string(s)")       # the string itself stays out of the log
        if data[:2] == b"PK":                                                       # f3d is a zip, with zips inside
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for i in z.namelist():
                    scan(f"{label}/{i.rsplit('/', 1)[-1]}", z.read(i))
    files = [f for f in EXPORT.rglob("*") if f.is_file() and f.suffix in (".step", ".stl", ".json", ".txt", ".f3d")] + ([CAD / "vio_shell.f3d"] if EXPORT == CAD / "export" else [])
    for f in files:
        if not f.exists():
            fails.append(f"{f.name}: missing")
            continue
        if f.stat().st_size > 50e6:
            fails.append(f"{f.name}: {f.stat().st_size / 1e6:.0f} MB")
        scan(f.name, f.read_bytes())
    big = max((f.stat().st_size, f.name) for f in files if f.exists())
    print(f"\n== files to publish: {len(files)} files, {n} blocks searched, largest {big[1]} {big[0] / 1e6:.1f} MB: {fails or 'no user name, no local path'}")
    return fails


class Tee(io.StringIO):
    def write(self, s):
        sys.__stdout__.write(s)
        return super().write(s)


def main():
    t0 = time.time()
    jobs = int(_opt("--jobs", 4))
    L = F.load()
    names = [p["name"] for p in L["parts"] if F.is_printed(p)]
    out, fails = Tee(), []
    with contextlib.redirect_stdout(out):
        with Pool(jobs) as pool:
            res = pool.map(part_job, names, chunksize=1)
        print("== printed parts: STEP against the layout model (mm3; added/removed by finishing), STL")
        print(f"  {'part':20s} {'volume':>9s} {'layout':>9s} {'added':>7s} {'removed':>8s} {'dbbox':>6s} | {'tris':>6s} {'print size mm':>17s} {'bed':>6s} {'over45':>7s}")
        for name, row, f in res:
            fails += f
            if not row:
                continue
            r = row["stl"]
            tail = "" if not r else f"{r['tris']:6d} {r['dims'][0]:5.1f} x{r['dims'][1]:5.1f} x{r['dims'][2]:5.1f} {r['bed']:6.0f} {r['overhang']:7.0f}"
            print(f"  {name:20s} {row['vol']:9.0f} {row['model']:9.0f} {row['added']:7.0f} {row['removed']:8.0f} {row['dbb']:6.2f} | {tail}")
        print("  (over45 = mm2 of downward faces steeper than 45 degrees above the bed; flat bridges count too)")
        print("\n== the check of the layout with the exported parts", flush=True)
        if any(row is None for _, row, _ in res):
            print("  not run: exports are missing")
        else:
            tmp = pathlib.Path(tempfile.gettempdir()) / f"vio_verify_{os.getpid()}.txt"
            p = subprocess.run([sys.executable, str(CAD / "layout" / "check_layout.py"), "--exported", "--jobs", str(jobs), "--out", str(tmp)], stdout=subprocess.DEVNULL)
            print(tmp.read_text(encoding="utf-8") if tmp.exists() else "  no output")
            tmp.unlink(missing_ok=True)
            if p.returncode:
                fails.append("check_layout with the exported parts failed (see above)")
        fails += publishable()
        print("\n" + ("EXPORTS PASS" if not fails else f"EXPORTS FAIL ({len(fails)}):\n  " + "\n  ".join(fails)))
        print(f"({time.time() - t0:.0f} s)")
    EXPORT.mkdir(exist_ok=True)
    (EXPORT / "verify_log.txt").write_text(out.getvalue(), encoding="utf-8")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
