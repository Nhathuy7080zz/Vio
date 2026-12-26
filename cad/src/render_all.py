"""Host Python (numpy + Pillow, no GPU). Renders cad/renders/*.png from the exported STEP files (or straight from the
layout), the bought-part dummies of layout.json and the board STEP.

  python render_all.py [--layout path/layout.json] [--model] [--only name,name] [--jobs N] [--out dir] [--width px]

--model takes the printed parts from layout.json instead of cad/export/step: a quick look before anything is exported.
Without --only all views and the contact sheet (sheet.png, six small views) are made; "--only sheet" makes the sheet alone.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, math, time, pathlib
from multiprocessing import Pool

sys.dont_write_bytecode = True
SRC = pathlib.Path(__file__).resolve().parent
CAD = SRC.parent
sys.path[:0] = [str(CAD / "layout"), str(SRC)]
OUT = CAD / "renders"

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from build123d import Compound
import layout as G
import fastgeo as F
from colors import color_of

EYE = (40, 225, 245)
METAL, CABLE, SCREW = (176, 180, 188), (150, 92, 40), (46, 48, 54)          # screws are bought in black


def tessellate(shape, tol=0.04):
    """triangles and corner normals of a build123d shape (smooth inside a face)"""
    V, N = [], []
    for s in shape.solids():
        v, t = s.tessellate(tol, 0.12)
        if not t:
            continue
        P = np.array([(p.X, p.Y, p.Z) for p in v])
        t = np.array(t)
        fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        vn = np.zeros_like(P)
        for k in range(3):
            np.add.at(vn, t[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        V.append(P[t])
        N.append(vn[t])
    return (np.concatenate(V), np.concatenate(N)) if V else (np.zeros((0, 3, 3)),) * 2


def corner_normals(tri, limit=30):
    """mean normal of the triangles round each corner that turn by less than limit degrees: round stays round, edges stay sharp"""
    if not len(tri):
        return tri
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    unit = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    _, vid = np.unique(np.round(tri.reshape(-1, 3), 3), axis=0, return_inverse=True)
    vid = vid.ravel()
    order = np.argsort(vid, kind="stable")
    count = np.bincount(vid)
    first = np.cumsum(count) - count
    n = count[vid]                                        # every corner against all corners at the same point
    a = np.repeat(np.arange(len(vid)), n)
    b = order[np.repeat(first[vid], n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)]
    ok = np.einsum("ij,ij->i", unit[a // 3], unit[b // 3]) > math.cos(math.radians(limit))
    out = np.zeros((len(vid), 3))
    np.add.at(out, a[ok], fn[b[ok] // 3])
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]
    return out.reshape(-1, 3, 3)


def eyes(L):
    """two cyan rounded eyes drawn just in front of the LCD"""
    lcd = next(p for p in L["parts"] if p["name"] == "lcd")
    boxes = [q["box"] for q in lcd["add"] if "box" in q]
    a = max(boxes, key=lambda b: b[1])                       # the frontmost box is the active area
    x, yc, zc = a[1] + 0.08, (a[2] + a[3]) / 2, (a[4] + a[5]) / 2
    pts = [[-3.6, -4.6, 2.6], [3.6, -4.6, 2.6], [3.6, 4.6, 2.6], [-3.6, 4.6, 2.6]]
    return Compound([G.prim(dict(prism=dict(plane="YZ", pts=[[u + yc + dy, v + zc, r] for u, v, r in pts], frm=x, to=x + 0.06))) for dy in (-6.2, 6.2)])


class Scene:
    """meshes of every part, posed on demand"""
    def __init__(self, L):
        self.L, self.metas = L, {m["name"]: m for m in G.metas_of(L)}
        self.B, self.base = F.build(L), {}
        for n, it in self.B.items():
            if self.metas[n]["kind"] != "volume":
                self.base[n] = (it.tri, corner_normals(it.tri))
        self.base["eyes"] = tessellate(eyes(L)) if any(p["name"] == "lcd" for p in L["parts"]) else (np.zeros((0, 3, 3)),) * 2

    def posed(self, head, lift):
        ang = self.L["poses"]["lift"][lift] if isinstance(lift, str) else lift
        out = {}
        for n, m in list(self.metas.items()) + [("eyes", dict(group="head", kind="printed"))]:
            if m["kind"] == "volume":
                continue
            if m["kind"] == "ribbon" or "poses" in m or n == "pushrod":      # these change their shape with the pose
                V = F.triangles(F._mesh(G.pose_part(self.L, self.B, m, head, ang).wrapped))
                N = corner_normals(V)
            else:
                M = F.matrix(self.L, m["group"], head, ang)
                V, N = self.base[n]
                V, N = F.move(V, M), N @ M[:3, :3].T
            col = EYE if n == "eyes" else m.get("color") or SCREW if m["kind"] == "screw" else METAL if n == "pushrod" else CABLE if m["kind"] == "ribbon" else color_of(n, m.get("color"))
            out[n] = (m["group"], col, V, N)
        return out


EXPLODE = dict(board_tray=(0, 0, 24), main_board=(0, 0, 44), neck_yoke=(14, 0, 62), disc_left=(14, 26, 62), disc_right=(14, -26, 62), head_journal=(14, 44, 62), head_horn=(14, -40, 62),
               rear_cover=(-58, 0, 58), battery=(-58, 0, 112), thermistor=(-58, 0, 112), battery_lid=(-58, 0, 156), battery_strip=(-58, 0, 172), speaker=(-88, 0, 50), speaker_lid=(-30, 0, 34),
               face_plate=(96, 0, 112), head_front=(66, 0, 112), head_rear=(14, 0, 112), aht_lid=(-6, 0, 128), head_servo=(36, 0, 112), aht20=(4, 0, 118),
               lift_fork=(48, 0, 0), lift_crank=(0, 40, 26), lift_pin=(0, -40, 26), lift_horn=(0, 0, -34), lift_servo=(0, 0, -34))


def explode_offset(n, g):
    if n.startswith(("w_", "plug_", "screw_")) or n in ("camera_cable", "pushrod"):
        return None                                          # wires and screws are left out of the exploded view
    if n in EXPLODE:
        return EXPLODE[n]
    if n.startswith("track_"):
        return (0, 46 if n.endswith("left") else -46, 0)
    if n.startswith("wheel_"):
        return (0, 24 if n.endswith("left") else -24, 0)
    if g == "head":
        return (82, 0, 112)
    if n.startswith(("cliff", "dock", "magnet", "slide", "motor")):
        return (0, 0, -34)
    return (0, 0, 12 if n in ("tof", "audio", "mic_gasket") else 0)


def camera(az, el):
    """az: 0 = seen from the front (+X), 90 = seen from the left (+Y); el: elevation"""
    a, e = math.radians(az), math.radians(el)
    d = -np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) if abs(el) < 89 else np.array([1.0 if el > 0 else -1.0, 0, 0])
    u = up - d * up.dot(d)
    u /= np.linalg.norm(u)
    return d, np.cross(d, u), u


def render(items, az, el, cut=None, width=1600, ss=2, shadow=True):
    """items: {name: (group, colour, triangles, corner normals)}. First who is seen in each pixel, then the light"""
    d, r, u = camera(az, el)
    names = [n for n, q in items.items() if len(q[2])]
    V = np.concatenate([items[n][2] for n in names])
    N = np.concatenate([items[n][3] for n in names])
    who = np.concatenate([np.full(len(items[n][2]), k, np.int32) for k, n in enumerate(names)])
    cols = np.array([items[n][1] for n in names], float)
    allp = V.reshape(-1, 3)
    if cut is not None:
        allp = allp[allp[:, 1] <= cut + 0.5]
    x, y = allp @ r, allp @ u
    bw, bh = x.max() - x.min(), y.max() - y.min()
    scale = min(width / (bw * 1.14), width * 0.9 / (bh * 1.16)) * ss
    W, H = int(bw * 1.14 * scale), int(bh * 1.16 * scale)
    x0, y1 = x.min() - (W / scale - bw) / 2, y.max() + (H / scale - bh) / 2
    X, Y, Z = (V @ r - x0) * scale, (y1 - V @ u) * scale, V @ d
    det = (Y[:, 1] - Y[:, 2]) * (X[:, 0] - X[:, 2]) + (X[:, 2] - X[:, 1]) * (Y[:, 0] - Y[:, 2])
    ax, ay = np.clip(np.floor(X.min(1)).astype(int), 0, W), np.clip(np.floor(Y.min(1)).astype(int), 0, H)
    nx, ny = np.clip(np.ceil(X.max(1)).astype(int) + 1, 0, W) - ax, np.clip(np.ceil(Y.max(1)).astype(int) + 1, 0, H) - ay
    sel = np.nonzero((np.abs(det) > 1e-9) & (nx > 0) & (ny > 0) & ((det < 0) | (cut is not None)))[0]
    if cut is not None:
        sel = sel[V[sel, :, 1].min(1) <= cut]
    zb, ti = np.full(W * H, 1e9), np.full(W * H, -1, np.int64)

    def bary(i, px, py):
        gx, gy = px + 0.5 - X[i, 2], py + 0.5 - Y[i, 2]
        return ((Y[i, 1] - Y[i, 2]) * gx + (X[i, 2] - X[i, 1]) * gy) / det[i], ((Y[i, 2] - Y[i, 0]) * gx + (X[i, 0] - X[i, 2]) * gy) / det[i]
    cnt = (nx * ny)[sel]
    lump = np.cumsum(cnt) // 3000000
    for c in np.unique(lump):
        s = sel[lump == c]
        n = nx[s] * ny[s]
        i = np.repeat(s, n)
        j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        px, py = ax[i] + j % nx[i], ay[i] + j // nx[i]
        a, b = bary(i, px, py)
        m = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
        i, a, b, pix = i[m], a[m], b[m], py[m] * W + px[m]
        z = a * Z[i, 0] + b * Z[i, 1] + (1 - a - b) * Z[i, 2]
        if cut is not None:
            m = a * V[i, 0, 1] + b * V[i, 1, 1] + (1 - a - b) * V[i, 2, 1] <= cut
            i, z, pix = i[m], z[m], pix[m]
        np.minimum.at(zb, pix, z)
        m = z == zb[pix]
        ti[pix[m]] = i[m]
    hit = np.nonzero(ti >= 0)[0]
    i = ti[hit]
    a, b = bary(i, hit % W, hit // W)
    n = a[:, None] * N[i, 0] + b[:, None] * N[i, 1] + (1 - a - b)[:, None] * N[i, 2]
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    key = -d * 0.55 + u * 0.75 - r * 0.35
    fill = -d * 0.5 + r * 0.8
    key, fill = key / np.linalg.norm(key), fill / np.linalg.norm(fill)
    half = (key - d) / np.linalg.norm(key - d)
    col = cols[who[i]]
    lit = 0.34 + 0.16 * (n[:, 2] * 0.5 + 0.5) + 0.55 * np.clip(n @ key, 0, 1) + 0.18 * np.clip(n @ fill, 0, 1)
    spec = 60 * np.clip(n @ half, 0, 1) ** 40 + 38 * (1 - np.clip(-(n @ d), 0, 1)) ** 3
    rgb = (col + 14) * lit[:, None] + spec[:, None]
    back = det[i] > 0
    if cut is not None:                                       # looking into a cut solid: flat section colour
        rgb[back] = np.clip(col[back] * 0.6 + 100, 0, 255)
    if "eyes" in names:
        rgb[who[i] == names.index("eyes")] = EYE
    img, ids, nrm = np.full((W * H, 3), 255, np.float32), np.zeros(W * H, np.int32), np.zeros((W * H, 3), np.float32)
    img[hit], ids[hit], nrm[hit] = rgb, who[i] + 1, n
    img, ids, nrm, zb = img.reshape(H, W, 3), ids.reshape(H, W), nrm.reshape(H, W, 3), zb.reshape(H, W)
    # soft edges where the part, the depth or the surface direction changes
    edge = np.zeros((H, W), bool)
    for axis in (0, 1):
        e = (np.diff(ids, axis=axis) != 0) | (np.abs(np.diff(zb, axis=axis)) > 1.0)
        e |= (np.linalg.norm(np.diff(nrm, axis=axis), axis=2) > 0.6) & (ids.take(range(ids.shape[axis] - 1), axis) > 0)
        if axis == 0:
            edge[:-1] |= e
        else:
            edge[:, :-1] |= e
    edge = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(ss * 0.7)), np.float32)[..., None] / 255
    img = img * (1 - 0.75 * edge) + np.array((22, 24, 30), np.float32) * 0.75 * edge
    if shadow and 0 <= el < 60 and cut is None:               # soft contact shadow on the floor
        sh, dr_ = Image.new("L", (W, H), 0), None
        flat = V.copy()
        flat[..., 2] = allp[:, 2].min()
        dr_ = ImageDraw.Draw(sh)
        q = np.stack([(flat @ r - x0) * scale, (y1 - flat @ u) * scale], -1)
        for t in np.unique(np.round(q / 2), axis=0) * 2:
            dr_.polygon([tuple(p) for p in t.tolist()], fill=255)
        sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(ss * 14)), np.float32)[..., None] / 255
        img = np.where((ids > 0)[..., None], img, img - 55 * sh)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return im.resize((W // ss, H // ss), Image.LANCZOS)


# name: (head, lift, azimuth, elevation, cut_y, exploded)
VIEWS = {
    "front": (0, "low", 0, 0, None, False), "rear": (0, "low", 180, 0, None, False),
    "left": (0, "low", 90, 0, None, False), "right": (0, "low", -90, 0, None, False),
    "top": (0, "low", 180, 89.99, None, False), "bottom": (0, "low", 180, -89.99, None, False),
    "iso_front": (0, "low", 35, 22, None, False), "iso_rear": (0, "low", 145, 26, None, False),
    "iso_front_right": (0, "low", -35, 22, None, False), "iso_rear_right": (0, "low", -145, 26, None, False),
    "section_middle": (0, "low", 90, 0, 0.3, False), "exploded": (0, "low", 40, 24, None, True),
    "head_down_-22": (-22, "low", 32, 16, None, False), "head_up_+45": (45, "low", 32, 16, None, False),
    "head_up_rear": (45, "low", 145, 26, None, False), "lift_high": (0, "high", 38, 18, None, False),
    "lift_high_left": (0, "high", 90, 0, None, False),
}
SHEET = ("iso_front", "left", "iso_rear", "head_up_+45", "front", "lift_high")
_S = {}


def picture(name, width):
    head, lift, az, el, cut, explode = VIEWS[name]
    items = _S["scene"].posed(head, lift)
    if explode:
        moved = {}
        for n, (g, col, V, N) in items.items():
            o = explode_offset(n, g)
            if o is not None:
                moved[n] = (g, col, V + np.array(o, float), N)
        items = moved
    return render(items, az, el, cut, width=width, shadow=not explode)


def job(args):
    name, out, width = args
    t = time.time()
    if "scene" not in _S:
        _S["scene"] = Scene(F.load())
    if name == "sheet":
        ims = [picture(n, 640) for n in SHEET]
        rows = [ims[:3], ims[3:]]
        hh = [max(i.height for i in r) for r in rows]
        S = Image.new("RGB", (max(sum(i.width for i in r) for r in rows), sum(hh)), "white")
        y = 0
        for r, h in zip(rows, hh):
            x = 0
            for i in r:
                S.paste(i, (x, y + (h - i.height) // 2))
                x += i.width
            y += h
        S.save(pathlib.Path(out) / "sheet.png")
    else:
        picture(name, width).save(pathlib.Path(out) / f"{name}.png")
    return f"{name} {time.time() - t:.0f} s"


def main():
    args = sys.argv[1:]
    opt = lambda k, default=None: args[args.index(k) + 1] if k in args else default
    if "--layout" in args:
        os.environ["VIO_LAYOUT"] = str(pathlib.Path(opt("--layout")).resolve())
    if "--model" not in args:
        os.environ["VIO_EXPORTED"] = "1"
    out = pathlib.Path(opt("--out", OUT))
    names = opt("--only").split(",") if "--only" in args else list(VIEWS) + ["sheet"]
    jobs, width = int(opt("--jobs", 2)), int(opt("--width", 1600))      # each process needs about 1 GB
    t = time.time()
    L = F.load()
    if "--model" not in args:
        for p in L["parts"]:
            if F.is_printed(p) and not (F.EXPORT / f"{p['name']}.step").exists():
                print("WARNING no export of", p["name"], "- drawn from the layout")
    out.mkdir(parents=True, exist_ok=True)
    F.build(L)                                                # fills the cache once
    todo = [(n, str(out), width) for n in names]
    if jobs <= 1 or len(names) == 1:
        for t_ in todo:
            print(job(t_), flush=True)
    else:
        with Pool(min(jobs, len(names))) as pool:
            for line in pool.imap_unordered(job, todo):
                print(line, flush=True)
    print(f"renders in {out} ({time.time() - t:.0f} s)")


if __name__ == "__main__":
    main()
