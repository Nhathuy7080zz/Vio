"""Host Python (numpy + Pillow, no GPU). Renders cad/renders/*.png from the exported STEP files,
the bought-part dummies of layout.json and the board STEP.

  python render_all.py [--layout path/layout.json] [--only name,name] [--jobs N]
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, json, math, time, pickle, pathlib, tempfile
from multiprocessing import Pool

sys.dont_write_bytecode = True
SRC = pathlib.Path(__file__).resolve().parent
CAD = SRC.parent
sys.path.insert(0, str(CAD / "layout"))
OUT = CAD / "renders"

import numpy as np
from PIL import Image, ImageFilter
from build123d import import_step, Compound
import layout as G

COLORS = dict(chassis=(62, 66, 76), rear_cover=(74, 79, 90), head_front=(74, 79, 90), head_rear=(74, 79, 90),
              neck_deck=(62, 66, 76), neck_yoke=(66, 70, 80), face_plate=(10, 11, 14), lift_fork=(214, 217, 222),
              ear_cap_left=(232, 180, 62), ear_cap_right=(232, 180, 62), track_left=(30, 30, 33), track_right=(30, 30, 33),
              servo_hood=(74, 79, 90), j12_door=(62, 66, 76), speaker_lid=(90, 94, 104), battery_tray=(90, 94, 104), lift_crank=(90, 94, 104), main_board=(24, 120, 70),
              lcd=(6, 8, 12), camera=(16, 16, 20), tof=(30, 30, 36), audio=(38, 66, 58), ir_led=(52, 40, 70), ir_rx=(40, 24, 28))
EYE = (40, 225, 245)


def color_of(name, meta):
    if name in COLORS:
        return COLORS[name]
    if name.startswith("wheel_"):
        return (196, 200, 208)
    return tuple(meta.get("color") or (150, 150, 158))


def tessellate(shape, tol=0.04):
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


def eyes(L):
    """two cyan rounded eyes drawn just in front of the LCD"""
    lcd = next(p for p in L["parts"] if p["name"] == "lcd")
    boxes = [q["box"] for q in lcd["add"] if "box" in q]
    a = max(boxes, key=lambda b: b[1])                       # the frontmost box is the active area
    x, yc, zc = a[1] + 0.08, (a[2] + a[3]) / 2, (a[4] + a[5]) / 2
    pts = [[-3.6, -4.6, 2.6], [3.6, -4.6, 2.6], [3.6, 4.6, 2.6], [-3.6, 4.6, 2.6]]
    out = []
    for dy in (-6.2, 6.2):
        out.append(G.prim(dict(prism=dict(plane="YZ", pts=[[u + yc + dy, v + zc, r] for u, v, r in pts], frm=x, to=x + 0.06))))
    return Compound(out)


def scene(L):
    """{name: (group, color, V, N)} at head 0, arm angle 0"""
    base = {}
    for p in L["parts"]:
        n = p["name"]
        if p["kind"] in ("volume", "ribbon"):
            continue
        if p["kind"] == "board":
            shape = G.board_shape(L["board"]["file"])
        elif p["kind"] == "printed" or n.startswith("track_"):
            f = CAD / "export" / "step" / f"{n}.step"
            shape = import_step(str(f)) if f.exists() else None
            if shape is None:
                print("WARNING no export for", n)
                continue
        else:
            shape = G.build_part(p)
        base[n] = (p["group"], color_of(n, p), *tessellate(shape, 0.1 if p["kind"] == "board" else 0.04))
    for sc in L["screws"]:
        base["screw_" + sc["name"]] = (sc["group"], (176, 180, 188), *tessellate(G.screw_shape(sc, L["screw_dims"])))
    base["eyes"] = ("head", EYE, *tessellate(eyes(L)))
    return base


def rot_y(a, pivot, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, z = a[..., 0] - pivot[0], a[..., 2] - pivot[1]
    out = a.copy()
    out[..., 0] = pivot[0] + c * x - s * z
    out[..., 2] = pivot[1] + s * x + c * z
    return out


def posed(L, base, head, lift):
    hp = (L["joints"]["head"]["axis_point"][0], L["joints"]["head"]["axis_point"][2])
    lp = (L["joints"]["lift"]["axis_point"][0], L["joints"]["lift"]["axis_point"][2])
    hz = L["joints"]["lift"]["linkage"]["horn_pivot"]
    ang = L["poses"]["lift"][lift]
    out = {}
    for n, (g, col, V, N) in base.items():
        pv = dict(head=(hp, head), lift=(lp, ang), pushrod=(hz, ang)).get(g)
        if pv and abs(pv[1]) > 1e-9:
            V, N = rot_y(V, pv[0], pv[1]), rot_y(N, (0, 0), pv[1])
        out[n] = (g, col, V, N)
    # these two change their shape or place with the pose: the flat cable of the camera and the wire pushrod
    cable = next(p for p in L["parts"] if p["kind"] == "ribbon")
    out["camera_cable"] = ("fixed", (150, 92, 40), *tessellate(G.pose_part(L, None, cable, head, lift)))
    out["pushrod"] = ("fixed", (176, 180, 188), *tessellate(G.rod_shape(L, ang)[0]))
    return out


def explode_offset(n, g):
    table = dict(chassis=(0, 0, 0), battery_tray=(0, 0, 14), rear_cover=(-18, 0, 62), speaker_lid=(-18, 0, 45),
                 neck_deck=(22, 0, 34), neck_yoke=(6, 0, 52), servo_hood=(6, 0, 78), j12_door=(0, -30, 0), main_board=(0, 0, 30), face_plate=(62, 0, 92),
                 head_front=(44, 0, 92), head_rear=(-6, 0, 92), ear_cap_left=(-6, 24, 92), ear_cap_right=(-6, -24, 92),
                 lift_fork=(40, 0, 0), lift_crank=(0, 42, 0), battery=(0, 0, 22))
    if n.startswith(("w_", "plug_", "screw_")) or n in ("camera_cable", "pushrod"):
        return None                                          # wires and screws are left out of the exploded view
    if n in table:
        return table[n]
    if n.startswith("track_"):
        return (0, 40 if n.endswith("left") else -40, 0)
    if n.startswith("wheel_"):
        return (0, 22 if n.endswith("left") else -22, 0)
    if n == "eyes" or g == "head":
        return (44 if n in ("eyes", "lcd", "lcd_plug", "camera", "ir_led", "ir_rx") else 0, 0, 92)
    if n.startswith(("cliff", "dock", "magnet")):
        return (0, 0, -18)
    return (0, 0, 12 if n.startswith(("speaker", "head_")) else 0)


def camera(az, el):
    """az: 0 = seen from the front (+X), 90 = seen from the left (+Y); el: elevation"""
    a, e = math.radians(az), math.radians(el)
    d = -np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) if abs(el) < 89 else np.array([1.0 if el > 0 else -1.0, 0, 0])
    u = up - d * up.dot(d)
    u /= np.linalg.norm(u)
    return d, np.cross(d, u), u


def render(items, az, el, cut=None, width=1600, ss=2, shadow=True):
    d, r, u = camera(az, el)
    allp = np.concatenate([V.reshape(-1, 3) for _, _, V, _ in items.values() if len(V)])
    if cut is not None:
        allp = allp[allp[:, 1] <= cut + 0.5]
    x, y = allp @ r, allp @ u
    bw, bh = x.max() - x.min(), y.max() - y.min()
    scale = min(width / (bw * 1.14), width * 0.9 / (bh * 1.16)) * ss
    W, H = int(bw * 1.14 * scale), int(bh * 1.16 * scale)
    x0, y1 = x.min() - (W / scale - bw) / 2, y.max() + (H / scale - bh) / 2
    img = np.full((H, W, 3), 255, np.float32)
    zb = np.full((H, W), 1e9, np.float32)
    key = -d * 0.55 + u * 0.75 - r * 0.35
    key /= np.linalg.norm(key)
    fill = -d * 0.5 + r * 0.8
    fill /= np.linalg.norm(fill)
    half = key - d
    half /= np.linalg.norm(half)
    ids = np.zeros((H, W), np.int32)
    nrm = np.zeros((H, W, 3), np.float32)
    for k, (name, (g, col, V, N)) in enumerate(items.items(), 1):
        if not len(V):
            continue
        col = np.array(col, float)
        PX = (V @ r - x0) * scale
        PY = (y1 - V @ u) * scale
        PZ = V @ d
        det = (PY[:, 1] - PY[:, 2]) * (PX[:, 0] - PX[:, 2]) + (PX[:, 2] - PX[:, 1]) * (PY[:, 0] - PY[:, 2])
        ax = np.clip(np.floor(PX.min(1)).astype(int), 0, W)
        bx = np.clip(np.ceil(PX.max(1)).astype(int) + 1, 0, W)
        ay = np.clip(np.floor(PY.min(1)).astype(int), 0, H)
        by = np.clip(np.ceil(PY.max(1)).astype(int) + 1, 0, H)
        for i in np.nonzero((np.abs(det) > 1e-9) & (bx > ax) & (by > ay))[0]:
            px, py = PX[i], PY[i]
            gx = np.arange(ax[i], bx[i]) + 0.5
            gy = (np.arange(ay[i], by[i]) + 0.5)[:, None]
            a = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / det[i]
            b = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / det[i]
            c = 1 - a - b
            zz = a * PZ[i, 0] + b * PZ[i, 1] + c * PZ[i, 2]
            win = zb[ay[i]:by[i], ax[i]:bx[i]]
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (zz < win)
            if cut is not None:
                wy = a * V[i, 0, 1] + b * V[i, 1, 1] + c * V[i, 2, 1]
                m &= wy <= cut
            if not m.any():
                continue
            n = a[m][:, None] * N[i, 0] + b[m][:, None] * N[i, 1] + c[m][:, None] * N[i, 2]
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            back = n @ d > 0.02
            if cut is not None and back.any():               # looking into a cut solid: flat section colour
                section = np.clip(col * 0.6 + 100, 0, 255)
            lit = 0.34 + 0.16 * (n[:, 2] * 0.5 + 0.5) + 0.55 * np.clip(n @ key, 0, 1) + 0.18 * np.clip(n @ fill, 0, 1)
            spec = 60 * np.clip(n @ half, 0, 1) ** 40 + 38 * (1 - np.clip(-(n @ d), 0, 1)) ** 3
            rgb = (col + 14) * lit[:, None] + spec[:, None]
            if name == "eyes":
                rgb = np.tile(col, (len(n), 1))
            elif cut is not None and back.any():
                rgb[back] = section
            elif back.any():
                rgb[back] = (col + 14) * 0.45
            zb[ay[i]:by[i], ax[i]:bx[i]][m] = zz[m]
            ids[ay[i]:by[i], ax[i]:bx[i]][m] = k
            nrm[ay[i]:by[i], ax[i]:bx[i]][m] = n
            img[ay[i]:by[i], ax[i]:bx[i]][m] = rgb
    # soft edges where the part, the depth or the surface direction changes
    edge = np.zeros((H, W), bool)
    for axis in (0, 1):
        e = (np.diff(ids, axis=axis) != 0) | (np.abs(np.diff(zb, axis=axis)) > 1.0)
        e |= (np.linalg.norm(np.diff(nrm, axis=axis), axis=2) > 0.6) & (ids.take(range(ids.shape[axis] - 1), axis) > 0)
        if axis == 0:
            edge[:-1] |= e
        else:
            edge[:, :-1] |= e
    edge = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(ss * 0.7)), float)[..., None] / 255
    img = img * (1 - 0.75 * edge) + np.array((22, 24, 30)) * 0.75 * edge
    hit = ids > 0
    if shadow and 0 <= el < 60 and cut is None:               # soft contact shadow on the floor
        sh = Image.new("L", (W, H), 0)
        low = allp[:, 2].min()
        flat = np.concatenate([V for n, (_, _, V, _) in items.items() if len(V)])
        flat = flat.copy()
        flat[..., 2] = low
        from PIL import ImageDraw
        dr = ImageDraw.Draw(sh)
        QX, QY = (flat @ r - x0) * scale, (y1 - flat @ u) * scale
        for qx, qy in zip(QX, QY):
            dr.polygon(list(zip(qx.tolist(), qy.tolist())), fill=255)
        sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(ss * 14)), float)[..., None] / 255
        img = np.where(hit[..., None], img, img - 55 * sh)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return im.resize((W // ss, H // ss), Image.LANCZOS)


# name: (head, lift, azimuth, elevation, cut_y, exploded)
VIEWS = {
    "front": (0, "low", 0, 0, None, False), "rear": (0, "low", 180, 0, None, False),
    "left": (0, "low", 90, 0, None, False), "right": (0, "low", -90, 0, None, False),
    "top": (0, "low", 180, 89.99, None, False), "bottom": (0, "low", 180, -89.99, None, False),
    "iso_front": (0, "low", 35, 24, None, False), "iso_rear": (0, "low", 145, 26, None, False),
    "section_middle": (0, "low", 90, 0, 0.3, False), "exploded": (0, "low", 40, 24, None, True),
    "head_down_-22": (-22, "low", 32, 18, None, False), "head_up_+45": (45, "low", 32, 18, None, False),
    "lift_high": (0, "high", 38, 18, None, False),
}


def job(args):
    name, layout_path, cache = args
    t = time.time()
    L = json.loads(pathlib.Path(layout_path).read_text())
    with open(cache, "rb") as f:
        base = pickle.load(f)
    head, lift, az, el, cut, explode = VIEWS[name]
    items = posed(L, base, head, lift)
    if explode:
        moved = {}
        for n, (g, col, V, N) in items.items():
            o = explode_offset(n, g)
            if o is not None:
                moved[n] = (g, col, V + np.array(o, float), N)
        items = moved
    render(items, az, el, cut, shadow=not explode).save(OUT / f"{name}.png")
    return f"{name} {time.time() - t:.0f} s"


def main():
    args = sys.argv[1:]
    opt = lambda k, default=None: args[args.index(k) + 1] if k in args else default
    layout_path = str(pathlib.Path(opt("--layout", CAD / "layout" / "layout.json")).resolve())
    names = opt("--only").split(",") if "--only" in args else list(VIEWS)
    jobs = int(opt("--jobs", 3))      # each worker needs about 600 MB
    t = time.time()
    L = json.loads(pathlib.Path(layout_path).read_text())
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cache = os.path.join(tmp, "mesh.pkl")
        with open(cache, "wb") as f:
            pickle.dump(scene(L), f)
        print(f"meshes {time.time() - t:.0f} s", flush=True)
        todo = [(n, layout_path, cache) for n in names]
        if jobs <= 1:
            for t_ in todo:
                print(job(t_), flush=True)
        else:
            with Pool(min(jobs, len(names))) as pool:
                for line in pool.imap_unordered(job, todo):
                    print(line, flush=True)
    print(f"renders in {OUT} ({time.time() - t:.0f} s)")


if __name__ == "__main__":
    main()
