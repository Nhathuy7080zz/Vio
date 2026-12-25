"""Trial slice of every printed part with the OrcaSlicer command line, plus printability checks.

    python cad/src/slice_check.py [STL_DIR] [--out DIR] [--jobs N] [--only a,b] [--material PETG|PLA]

STL_DIR defaults to cad/export/stl (parts already in print orientation). G-code, profiles and the
slicer data folder go to --out (default: <temp>/vio_slice); the user's OrcaSlicer settings are not
read or written. Prints one table row per part and then the geometry notes; report.json goes to --out.

The user's printer is unknown: the profile is a generic 220 x 220 mm, 0.4 mm nozzle machine, so
times are rough and only good for comparison. Needs numpy, scipy, Pillow; build123d is optional and
is used to turn print coordinates back into the robot frame from ../step/<part>.step.
"""
import argparse, json, os, re, struct, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # one thread per worker: many workers run out of memory otherwise
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ORCA = r"C:/Program Files/OrcaSlicer/orca-slicer.exe"
LH, RES = 0.2, 0.1                       # layer height, raster pixel (mm)
PAD = 1.5                                # raster margin (mm)
DENSITY = dict(PETG=1.27, PLA=1.24, TPU=1.21)
FIL_AREA = np.pi * 0.875 ** 2


# ---------------------------------------------------------------- profiles and slicing
def profiles(out, material):
    base = {"from": "User", "instantiation": "true"}
    machine = dict(base, type="machine", name="Vio generic 220 0.4", printer_technology="FFF",
                   gcode_flavor="marlin", printable_area=["0x0", "220x0", "220x220", "0x220"],
                   printable_height="220", nozzle_diameter=["0.4"], retraction_length=["0.8"],
                   machine_start_gcode="G28\n", machine_end_gcode="M84\n",
                   layer_change_gcode="G92 E0\n", use_relative_e_distances="1")
    d = os.path.join(out, "profiles")
    os.makedirs(d, exist_ok=True)

    def save(name, data):
        path = os.path.join(d, name + ".json")
        with open(path, "w") as f:
            json.dump(data, f, indent=1)
        return path

    save("machine", machine)
    for sup in (0, 1):
        save("process%d" % sup, dict(
            base, type="process", name="Vio 0.2 s%d" % sup, layer_height=str(LH),
            initial_layer_print_height=str(LH), wall_loops="3", sparse_infill_density="18%",
            sparse_infill_pattern="gyroid", wall_generator="arachne", enable_support=str(sup),
            support_type="tree(auto)", support_threshold_angle="40", bridge_no_support="0",
            compatible_printers=[]))
    for m in (material, "TPU"):
        temp, speed = dict(PETG=("240", "10"), PLA=("215", "12"), TPU=("230", "3.5"))[m]
        save(m, dict(base, type="filament", name="Vio " + m, filament_type=[m],
                     filament_density=[str(DENSITY[m])], filament_diameter=["1.75"],
                     nozzle_temperature=[temp], nozzle_temperature_initial_layer=[temp],
                     filament_max_volumetric_speed=[speed], compatible_printers=[]))


def run_orca(orca, stl, out, sup, material):
    d = os.path.join(out, "gcode", os.path.basename(stl)[:-4] + "_s%d" % sup)
    os.makedirs(d, exist_ok=True)
    gcode = os.path.join(d, "plate_1.gcode")
    if os.path.exists(gcode):
        os.remove(gcode)
    prof = os.path.join(out, "profiles")
    cmd = [orca, "--datadir", os.path.join(out, "orca_data"),
           "--load-settings", "%s;%s" % (os.path.join(prof, "machine.json"),
                                         os.path.join(prof, "process%d.json" % sup)),
           "--load-filaments", os.path.join(prof, material + ".json"),
           "--arrange", "0", "--orient", "0", "--slice", "0", "--outputdir", d, os.path.abspath(stl)]
    r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, errors="replace", timeout=900)
    log = (r.stdout or "") + (r.stderr or "")
    for f in os.listdir(d):
        if f.endswith(".log"):
            log += open(os.path.join(d, f), errors="replace").read()
    warn = [l.strip() for l in log.splitlines()
            if re.search(r"\[(warning|error)\]|floating|empty layer|cantilever", l, re.I)
            and "is not there, create it" not in l]
    if not os.path.exists(gcode):
        raise RuntimeError("OrcaSlicer made no G-code (exit %s): %s" % (r.returncode, log[-600:]))
    return gcode, warn


def read_gcode(path):
    """time, grams, support grams, extrusion segments (layer, x0, y0, x1, y1, width, is_support)"""
    time = grams = ""
    segs, x, y, z, width, sup, e_sup = [], 0.0, 0.0, 0.0, 0.45, False, 0.0
    num = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)")
    printing = False
    for line in open(path, errors="replace"):
        if line.startswith(";"):
            if line.startswith(";Z:"):
                z, printing = float(line[3:]), True
            elif line.startswith(";TYPE:"):
                sup = line[6:].startswith("Support")
            elif line.startswith(";WIDTH:"):
                width = float(line[7:])
            elif "estimated printing time (normal" in line:
                time = line.split("=")[1].strip()
            elif line.startswith("; filament used [g]"):
                grams = float(line.split("=")[1])
            continue
        cmd = line.split(" ", 1)[0]
        if cmd not in ("G0", "G1", "G2", "G3"):
            continue
        v = {k: float(s) for k, s in num.findall(line.split(";")[0])}
        nx, ny, e = v.get("X", x), v.get("Y", y), v.get("E", 0.0)
        if printing and e > 0 and ("X" in v or "Y" in v):
            layer = int(round(z / LH)) - 1
            pts = [(x, y), (nx, ny)]
            if cmd in ("G2", "G3"):
                cx, cy = x + v.get("I", 0), y + v.get("J", 0)
                a0, a1 = np.arctan2(y - cy, x - cx), np.arctan2(ny - cy, nx - cx)
                sweep = (a0 - a1 if cmd == "G2" else a1 - a0) % (2 * np.pi) or 2 * np.pi
                t = a0 + np.linspace(0, -sweep if cmd == "G2" else sweep, max(3, int(sweep * 8)))
                r = np.hypot(x - cx, y - cy)
                pts = list(zip(cx + r * np.cos(t), cy + r * np.sin(t)))
            for p, q in zip(pts, pts[1:]):
                segs.append((layer, p[0], p[1], q[0], q[1], width, sup))
            if sup:
                e_sup += e
        x, y = nx, ny
    return time, grams, e_sup * FIL_AREA / 1000.0, segs


# ---------------------------------------------------------------- geometry
def load_stl(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise ValueError("not a binary STL: " + path)
    a = np.frombuffer(data, dtype=[("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")], offset=84)
    return a["v"].reshape(-1, 3, 3).astype(np.float64)


def slice_masks(tri, axis, origin, shape, levels):
    """even-odd raster of the cross sections normal to `axis`; yields one bool image per level"""
    u, v = [(1, 2), (0, 2), (0, 1)][axis]
    w = tri[:, :, axis]
    lo, hi = w.min(1), w.max(1)
    h, wd = shape
    for level in levels:
        t = tri[(lo <= level) & (hi > level)]
        acc = np.zeros((h, wd + 1), np.int32)
        if len(t):
            below = t[:, :, axis] <= level
            lone = np.where(below.sum(1) == 1, below.argmax(1), (~below).argmax(1))
            k = np.arange(len(t))
            a = t[k, lone]
            ends = []
            for other in (1, 2):
                b = t[k, (lone + other) % 3]
                f = (level - a[:, axis]) / (b[:, axis] - a[:, axis])
                ends.append(a + (b - a) * f[:, None])
            p, q = ends
            pu, pv = (p[:, u] - origin[0]) / RES - 0.5, (p[:, v] - origin[1]) / RES - 0.5
            qu, qv = (q[:, u] - origin[0]) / RES - 0.5, (q[:, v] - origin[1]) / RES - 0.5
            r0 = np.ceil(np.minimum(pv, qv)).astype(int)
            count = np.ceil(np.maximum(pv, qv)).astype(int) - r0
            seg = np.repeat(np.arange(len(t)), count)
            row = r0[seg] + np.arange(len(seg)) - np.repeat(np.cumsum(count) - count, count)
            f = (row - pv[seg]) / (qv[seg] - pv[seg])
            col = np.ceil(pu[seg] + f * (qu[seg] - pu[seg])).astype(int)
            np.add.at(acc, (np.clip(row, 0, h - 1), np.clip(col, 0, wd)), 1)
        yield (np.cumsum(acc[:, :wd], axis=1) & 1).astype(bool)


def disk(r_mm):
    r = int(round(r_mm / RES))
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r + r


def box(sl_list, origin, zlo=0.0):
    """print-frame box from a (z, y, x) slice tuple"""
    z, y, x = sl_list
    return [[round(origin[0] + x.start * RES, 1), round(origin[1] + y.start * RES, 1), round(zlo + z.start * LH, 1)],
            [round(origin[0] + x.stop * RES, 1), round(origin[1] + y.stop * RES, 1), round(zlo + z.stop * LH, 1)]]


def small_holes(tri, lo, hi):
    """round closed holes of 0.8..2.8 mm, looking along each print axis"""
    found = []
    for axis in range(3):
        u, v = [(1, 2), (0, 2), (0, 1)][axis]
        origin = (lo[u] - PAD, lo[v] - PAD)
        shape = (int((hi[v] - lo[v] + 2 * PAD) / RES) + 1, int((hi[u] - lo[u] + 2 * PAD) / RES) + 1)
        levels = np.arange(lo[axis] + 0.101, hi[axis], 0.2)
        open_ = []                                   # [cu, cv, first, last, diameters]
        for level, m in zip(levels, slice_masks(tri, axis, origin, shape, levels)):
            lab, n = ndimage.label(~m)
            for i, sl in enumerate(ndimage.find_objects(lab), 1):
                hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if not (7 <= hh <= 29 and 7 <= ww <= 29) or abs(hh - ww) > 3:
                    continue
                if sl[0].start == 0 or sl[1].start == 0:
                    continue
                area = int((lab[sl] == i).sum())
                if not 0.66 < area / (hh * ww) < 0.90:       # a disk fills 0.785 of its box
                    continue
                cu = origin[0] + (sl[1].start + ww / 2) * RES
                cv = origin[1] + (sl[0].start + hh / 2) * RES
                dia = 2 * np.sqrt(area / np.pi) * RES
                for h in open_:
                    if abs(h[0] - cu) < 0.2 and abs(h[1] - cv) < 0.2 and level - h[3] < 0.5:
                        h[3] = level
                        h[4].append(dia)
                        break
                else:
                    open_.append([cu, cv, level, level, [dia]])
        for cu, cv, a, b, dias in open_:
            if b - a >= 0.9 and np.std(dias) < 0.12:
                p0, p1 = [0.0] * 3, [0.0] * 3
                p0[u] = p1[u] = cu
                p0[v] = p1[v] = cv
                p0[axis], p1[axis] = a, b
                found.append(dict(axis="xyz"[axis], dia=round(float(np.median(dias)), 2),
                                  box=[[round(float(c), 1) for c in p0], [round(float(c), 1) for c in p1]]))
    return found


def ceilings(tri, z0):
    """flat downward faces above the bed, grouped by shared vertices"""
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(2 * area, 1e-12)
    idx = np.where((nz < -0.996) & (tri[:, :, 2].min(1) > z0 + 0.3))[0]
    if not len(idx):
        return []
    _, ids = np.unique(np.round(tri[idx].reshape(-1, 3), 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    parent = np.arange(ids.max() + 1)

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in ids:
        parent[root(b)] = root(a)
        parent[root(c)] = root(a)
    groups = {}
    for k, (a, _, _) in enumerate(ids):
        groups.setdefault(root(a), []).append(idx[k])
    out = []
    for g in groups.values():
        t = tri[g]
        lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        if max(hi[0] - lo[0], hi[1] - lo[1]) <= 10:
            continue
        w, h = int((hi[0] - lo[0]) / RES) + 5, int((hi[1] - lo[1]) / RES) + 5
        img = Image.new("1", (w, h))
        d = ImageDraw.Draw(img)
        for p in (t[:, :, :2] - lo[:2]) / RES + 2:
            d.polygon([tuple(c) for c in p], fill=1, outline=1)
        widest = 2 * ndimage.distance_transform_edt(np.array(img)).max() * RES
        out.append(dict(area=round(float(area[g].sum()), 1), width=round(float(widest), 1),
                        box=[[round(float(c), 1) for c in lo], [round(float(c), 1) for c in hi]]))
    return sorted(out, key=lambda c: -c["area"])


def analyse(tri, segs):
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    origin = (lo[0] - PAD - 3, lo[1] - PAD - 3)          # room for supports beside the part
    shape = (int((hi[1] - lo[1] + 2 * PAD + 6) / RES) + 1, int((hi[0] - lo[0] + 2 * PAD + 6) / RES) + 1)
    nl = max(1, int(round((hi[2] - lo[2]) / LH)))
    levels = lo[2] + LH * (np.arange(nl) + 0.5)
    by_layer = {}
    for s in segs:
        by_layer.setdefault(s[0], []).append(s)

    def draw(items):
        img = Image.new("L", (shape[1], shape[0]))
        d = ImageDraw.Draw(img)
        for _, x0, y0, x1, y1, w, _s in items:
            a = ((x0 - origin[0]) / RES, (y0 - origin[1]) / RES)
            b = ((x1 - origin[0]) / RES, (y1 - origin[1]) / RES)
            px = max(1, int(round(w / RES)))
            d.line([a, b], fill=1, width=px)
            for c in (a, b):
                d.ellipse([c[0] - px / 2, c[1] - px / 2, c[0] + px / 2, c[1] + px / 2], fill=1)
        return np.array(img, bool)

    model = np.zeros((nl,) + shape, bool)
    thin, lost, sup = np.zeros_like(model), np.zeros_like(model), np.zeros_like(model)
    islands, overhang, prev, contact = [], 0.0, None, 0.0
    for i, m in enumerate(slice_masks(tri, 2, origin, shape, levels)):
        model[i] = m
        if i == 0:
            contact = float(m.sum()) * RES * RES
        else:
            near = ndimage.binary_dilation(prev, disk(0.3))
            lab, n = ndimage.label(m)
            if n:
                touch = set(np.unique(lab[near & m]))
                for k, sl in enumerate(ndimage.find_objects(lab), 1):
                    area = float((lab[sl] == k).sum()) * RES * RES
                    if k not in touch and area > 0.15:
                        islands.append(dict(area=round(area, 1), box=box((slice(i, i + 1),) + sl, origin, lo[2])))
            overhang += float((m & ~ndimage.binary_dilation(prev, disk(0.3))).sum()) * RES * RES
        prev = m
        t = m & ~ndimage.binary_opening(m, disk(0.4))
        if t.any():
            thin[i] = t
        items = by_layer.get(i, [])
        part = [s for s in items if not s[6]]
        if t.any():
            lost[i] = t & ~ndimage.binary_dilation(draw(part), iterations=1)
        s = [s for s in items if s[6]]
        if s:
            sup[i] = draw(s)

    def clusters(stack, min_mm3, grow=1):
        lab, n = ndimage.label(stack, structure=np.ones((3, 3, 3)))
        out = []
        for k, sl in enumerate(ndimage.find_objects(lab), 1):
            vox = lab[sl] == k
            vol = float(vox.sum()) * RES * RES * LH
            if vol >= min_mm3 and sl[0].stop - sl[0].start >= grow:
                out.append((vol, sl, vox))
        return sorted(out, key=lambda c: -c[0])

    def listing(stack, min_mm3):
        return [dict(mm3=round(v, 2), box=box(sl, origin, lo[2])) for v, sl, _ in clusters(stack, min_mm3, 3)[:12]]

    supports = []
    if sup.any():
        # join the branches of one support region before clustering
        small = sup[:, ::4, ::4]
        lab, n = ndimage.label(ndimage.binary_dilation(small, iterations=3))
        lab[~small] = 0
        solid = model[:, ::4, ::4]
        total = small.sum()
        dirs = [d for d in np.ndindex(3, 3, 3) if d != (1, 1, 1)]
        for k, sl in enumerate(ndimage.find_objects(lab), 1):
            if sl is None:
                continue
            pts = np.argwhere(lab[sl] == k) + [s.start for s in sl]
            if len(pts) < 0.02 * total:
                continue
            sample = pts[::max(1, len(pts) // 60)].astype(float)
            free = 0
            for d in dirs:                       # share of samples with a straight way out, per direction
                step = (np.array(d) - 1) * np.array([1.0, 1.25, 1.25])
                step /= np.abs(step).max()
                p, alive, out_ = sample.copy(), np.ones(len(sample), bool), np.zeros(len(sample), bool)
                while alive.any():
                    p += step
                    q = np.round(p).astype(int)
                    gone = ((q < 0) | (q >= np.array(solid.shape))).any(1)
                    if step[0] < 0:
                        alive &= ~(q[:, 0] < 0)     # the bed is not a way out
                    out_ |= alive & gone
                    alive &= ~gone
                    hit = np.zeros(len(sample), bool)
                    hit[alive] = solid[tuple(q[alive].T)]
                    alive &= ~hit
                free = max(free, out_.mean())
            b = [slice(sl[0].start, sl[0].stop)] + [slice(s.start * 4, s.stop * 4) for s in sl[1:]]
            supports.append(dict(share=round(len(pts) / total, 2), way_out=round(float(free), 2),
                                 box=box(tuple(b), origin, lo[2])))
        supports.sort(key=lambda s: -s["share"])
    return dict(lo=lo.round(3).tolist(), hi=hi.round(3).tolist(), contact=round(contact, 1),
                islands=sorted(islands, key=lambda c: -c["area"])[:20], island_count=len(islands),
                overhang=round(overhang, 1), ceilings=ceilings(tri, lo[2])[:12], thin=listing(thin, 0.4),
                lost=listing(lost, 0.15), supports=supports[:10], holes=small_holes(tri, lo, hi))


# ---------------------------------------------------------------- robot frame
def to_robot(stl_dir, name, down, a):
    """function print box -> robot box, or None when the STEP or build123d is missing"""
    step = os.path.join(stl_dir, "..", "step", name + ".step")
    if not down or not os.path.exists(step):
        return None
    try:
        from build123d import import_step
        bb = import_step(step).bounding_box()
    except Exception:
        return None
    turn = {"-Z": lambda x, y, z: (x, y, z), "+Z": lambda x, y, z: (x, -y, -z),
            "-X": lambda x, y, z: (-z, y, x), "+X": lambda x, y, z: (z, y, -x),
            "-Y": lambda x, y, z: (x, -z, y), "+Y": lambda x, y, z: (x, z, -y)}[down]
    c = np.array([turn(x, y, z) for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y)
                  for z in (bb.min.Z, bb.max.Z)])
    off = np.array(a["lo"]) - c.min(0)
    back = np.array([turn(*e) for e in np.eye(3)])       # rows: print image of each robot axis

    def f(b):
        p = (np.array(b) - off) @ back.T
        return [p.min(0).round(1).tolist(), p.max(0).round(1).tolist()]
    return f


# ---------------------------------------------------------------- one part
def check_part(job):
    name, stl, out, orca, material, down = job
    try:
        tri = load_stl(stl)
        mat = "TPU" if "track" in name or "tyre" in name else material
        try:
            g0, w0 = run_orca(orca, stl, out, 0, mat)
        except RuntimeError as e:
            if "empty first layer" not in str(e) and "empty layer" not in str(e).lower():
                raise
            g0, w0 = None, []
        g1, w1 = run_orca(orca, stl, out, 1, mat)
        t0, m0 = read_gcode(g0)[:2] if g0 else ("cannot slice", 0.0)
        t1, m1, msup, segs = read_gcode(g1)
        a = analyse(tri, segs)
        a.update(name=name, material=mat, time=t1, grams=m1, support_g=round(msup * DENSITY[mat], 2),
                 time_nosupport=t0, grams_nosupport=m0, size=[round(h - l, 1) for l, h in zip(a["lo"], a["hi"])],
                 slicer_warnings=sorted(set(w0 + w1)), down=down)
        f = to_robot(os.path.dirname(stl), name, down, a)
        a["frame"] = "robot" if f else "print"
        if f:
            for key in ("islands", "ceilings", "thin", "lost", "supports", "holes"):
                for item in a[key]:
                    item["box"] = f(item["box"])
        return a
    except Exception as e:
        return dict(name=name, error="%s: %s" % (type(e).__name__, e))


def warnings_of(a):
    w = []
    if a["time_nosupport"] == "cannot slice":
        w.append("UNPRINTABLE without support (empty first layer)")
    if a["island_count"]:
        w.append("%d islands" % a["island_count"])
    long_ = [c for c in a["ceilings"] if c["width"] > 10]
    if long_:
        w.append("%d flat ceilings >10 mm" % len(long_))
    if a["lost"]:
        w.append("%d thin spots dropped" % len(a["lost"]))
    tight = [h for h in a["holes"] if h["dia"] < 1.5]
    if tight:
        w.append("%d holes <1.5" % len(tight))
    if a["contact"] < 100 or a["contact"] < 0.08 * a["size"][0] * a["size"][1]:
        w.append("bed contact %.0f mm2" % a["contact"])
    if any(s["way_out"] < 0.5 for s in a["supports"]):
        w.append("support hard to reach")
    if a["slicer_warnings"]:
        w.append("slicer: " + a["slicer_warnings"][0][:60])
    return "; ".join(w) or "-"


def details(a):
    print("\n## %s (%s, down %s, %s frame)" % (a["name"], a["material"], a["down"], a["frame"]))
    print("  contact %.0f mm2, overhang past 0.3 mm per layer %.0f mm2, without support %s g / %s"
          % (a["contact"], a["overhang"], a["grams_nosupport"], a["time_nosupport"]))
    for key, fmt in (("supports", lambda i: "share %.2f way_out %.2f" % (i["share"], i["way_out"])),
                     ("islands", lambda i: "%.1f mm2" % i["area"]),
                     ("ceilings", lambda i: "%.0f mm2, widest circle %.1f" % (i["area"], i["width"])),
                     ("lost", lambda i: "%.2f mm3" % i["mm3"]),
                     ("thin", lambda i: "%.2f mm3" % i["mm3"]),
                     ("holes", lambda i: "d %.2f along print %s" % (i["dia"], i["axis"]))):
        for item in a[key][:8 if key != "holes" else 30]:
            print("  %-8s %s  %s .. %s" % (key, fmt(item), item["box"][0], item["box"][1]))
    for w in a["slicer_warnings"][:6]:
        print("  slicer  ", w)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stl_dir", nargs="?", default=os.path.join(here, "..", "export", "stl"))
    ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "vio_slice"))
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--material", default="PETG", choices=("PETG", "PLA"))
    ap.add_argument("--orca", default=ORCA)
    args = ap.parse_args()
    stl_dir, out = os.path.abspath(args.stl_dir), os.path.abspath(args.out)
    os.makedirs(os.path.join(out, "orca_data"), exist_ok=True)
    man = os.path.join(stl_dir, "..", "manifest.json")
    downs = {}
    if os.path.exists(man):
        downs = {k: v.get("down") for k, v in json.load(open(man))["parts"].items()}
    names = sorted(f[:-4] for f in os.listdir(stl_dir) if f.lower().endswith(".stl"))
    if args.only:
        names = [n for n in names if n in args.only.split(",")]
    if not names:
        sys.exit("no STL files selected in " + stl_dir)
    profiles(out, args.material)
    jobs = [(n, os.path.join(stl_dir, n + ".stl"), out, args.orca, args.material, downs.get(n)) for n in names]
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        res = list(ex.map(check_part, jobs))
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(res, f, indent=1)
    print("Generic 220 x 220 printer, 0.4 nozzle, %.1f layers, 3 walls, 18 %% infill. The real printer is not known."
          % LH)
    print("%-19s %-5s %-19s %-10s %7s %8s  %s" % ("part", "mat", "size mm (print)", "time", "g", "support", "warnings"))
    bad = 0
    for a in res:
        if "error" in a:
            bad += 1
            print("%-19s FAILED %s" % (a["name"], a["error"]))
            continue
        print("%-19s %-5s %-19s %-10s %7.2f %8.2f  %s" % (
            a["name"], a["material"], "x".join("%.1f" % s for s in a["size"]), a["time"].replace(" ", ""),
            a["grams"], a["support_g"], warnings_of(a)))
    ok = [a for a in res if "error" not in a]
    print("total %.1f g, of which support %.1f g (%d parts, %d failed)"
          % (sum(a["grams"] for a in ok), sum(a["support_g"] for a in ok), len(res), bad))
    for a in ok:
        details(a)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
