"""PNG renders of the layout with a small numpy z-buffer (no GPU needed)."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import math
import numpy as np
from PIL import Image, ImageDraw
import layout as G

def mesh(shape):
    tris = []
    for s in shape.solids():
        v, t = s.tessellate(0.08, 0.3)
        P = np.array([(p.X, p.Y, p.Z) for p in v])
        if len(t): tris.append(P[np.array(t)])
    return np.concatenate(tris) if tris else np.zeros((0, 3, 3))

def raster(items, view, up, scale=12, pad=30):
    """items: [(triangles, rgb)], view = direction of sight"""
    d = np.array(view, float); d /= np.linalg.norm(d)
    u = np.array(up, float); u -= d * u.dot(d); u /= np.linalg.norm(u)
    r = np.cross(d, u)
    allp = np.concatenate([t.reshape(-1, 3) for t, _ in items if len(t)])
    x, y = allp @ r, allp @ u
    x0, y1 = x.min(), y.max()
    W, H = int((x.max() - x0) * scale) + 2 * pad, int((y1 - y.min()) * scale) + 2 * pad
    img = np.full((H, W, 3), 245, np.uint8); zb = np.full((H, W), 1e9); ids = np.zeros((H, W), np.int32)
    light = -d + 0.5 * u + 0.35 * r; light /= np.linalg.norm(light)
    for k, (tris, col) in enumerate(items, 1):
        for tri in tris:
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0]); ln = np.linalg.norm(n)
            if ln < 1e-12: continue
            shade = 0.45 + 0.55 * abs(n.dot(light)) / ln
            px = (tri @ r - x0) * scale + pad; py = (y1 - tri @ u) * scale + pad; z = tri @ d
            ax, bx = max(int(px.min()), 0), min(int(px.max()) + 2, W)
            ay, by = max(int(py.min()), 0), min(int(py.max()) + 2, H)
            det = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
            if abs(det) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(ax, bx) + 0.5, np.arange(ay, by) + 0.5)
            a = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / det
            b = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / det
            c = 1 - a - b
            zz = a * z[0] + b * z[1] + c * z[2]
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (zz < zb[ay:by, ax:bx])
            zb[ay:by, ax:bx][m] = zz[m]; ids[ay:by, ax:bx][m] = k
            img[ay:by, ax:bx][m] = np.clip(np.array(col) * shade + 18 * shade, 0, 255).astype(np.uint8)
    # outlines where the part or the depth changes
    edge = np.zeros((H, W), bool)
    for ax in (0, 1):
        di = np.diff(ids, axis=ax) != 0; dz = np.abs(np.diff(zb, axis=ax)) > 0.8
        e = di | dz
        if ax == 0: edge[:-1] |= e
        else: edge[:, :-1] |= e
    img[edge] = (30, 30, 34)
    return Image.fromarray(img), (r, u, x0, y1, scale, pad)

def label(im, frame, notes):
    r, u, x0, y1, scale, pad = frame
    dr = ImageDraw.Draw(im)
    for text, p in notes:
        p = np.array(p, float)
        X, Y = (p @ r - x0) * scale + pad, (y1 - p @ u) * scale + pad
        w = dr.textlength(text)
        dr.rectangle([X - w / 2 - 2, Y - 7, X + w / 2 + 2, Y + 7], fill=(255, 255, 255))
        dr.text((X - w / 2, Y - 6), text, fill=(0, 0, 0))
    return im

def gather(P, skip=(), cut=None):
    out = []
    for n, (m, s) in P.items():
        if m["kind"] == "volume" or any(n.startswith(k) for k in skip): continue
        col = m.get("color") or ((210, 210, 215) if m["kind"] == "screw" else (190, 190, 195))
        if cut is not None:
            s = s.solids()
            parts = []
            for x in s:
                b = x.bounding_box()
                if b.min.Y >= cut: continue
                if b.max.Y > cut:
                    c = x.intersect(G.prim(dict(box=[-20, 160, -80, cut, -20, 120])))
                    if c is None: continue
                    x = G.as_shape(c)
                parts.append(x)
            if not parts: continue
            s = G.Compound(parts)
        out.append((mesh(s), col))
    return out

def main():
    global rest
    rest = G.pose(L, base, 0.0, "low")
    os.makedirs(G.HERE / "renders", exist_ok=True)
    R = G.HERE / "renders"

    notes = [("battery", (38, 0, 24.6)), ("PCB", (30, 0, 33.8)), ("speaker", (31, 0, 49.8)), ("head servo", (60, 0, 44)), ("hood", (62, 0, 53.3)),
             ("LCD", (82, 0, 72)), ("camera", (84, 0, 54)), ("AHT20", (63, 0, 71)), ("lift servo", (46, 0, 12)),
             ("audio", (77, 0, 30)), ("ToF", (82.4, 0, 29.8)), ("antenna", (10, 0, 33)), ("FPC", (55, 0, 44))]
    for name, yc, extra in (("section_side_y+13", 13.0, notes), ("section_side_y-12", -12.0, [("head servo", (62, -12, 46)), ("motor R", (25, -12, 14.5)), ("switch", (48, -12, 11)), ("J12", (50, -12, 38))])):
        im, fr = raster(gather(rest, cut=yc), (0, -1, 0), (0, 0, 1))
        label(im, fr, extra).save(R / f"{name}.png")

    im, _ = raster(gather(rest), (0, -1, 0), (0, 0, 1)); im.save(R / "side.png")
    im, _ = raster(gather(rest), (0, 0, -1), (0, 1, 0)); im.save(R / "top.png")
    im, fr = raster(gather(rest, skip=("rear_cover", "servo_hood", "speaker_lid", "head_", "face_plate", "lcd", "ear_cap", "neck_deck", "ir_", "camera", "aht")), (0, 0, -1), (0, 1, 0))
    label(im, fr, [("J12", (50, -22, 45)), ("J5", (60, -21, 45)), ("J8", (46, 9, 45)), ("crank", (54, 21, 50)), ("yoke", (68, -16, 45)), ("speaker", (31, 0, 51)), ("USB", (36, -15, 45))]).save(R / "top_cover_off.png")
    im, _ = raster(gather(rest), (-1, 0, 0), (0, 0, 1)); im.save(R / "front.png")
    im, _ = raster(gather(rest), (-0.75, -0.6, -0.45), (0, 0, 1)); im.save(R / "iso_front.png")
    im, _ = raster(gather(rest), (0.72, -0.6, -0.45), (0, 0, 1)); im.save(R / "iso_rear.png")
    im, _ = raster(gather(rest), (0.72, 0.6, -0.45), (0, 0, 1)); im.save(R / "iso_rear_right.png")
    im, _ = raster(gather(rest), (1, 0, 0), (0, 0, 1)); im.save(R / "rear.png")
    im, _ = raster(gather(G.pose(L, base, 45.0, "high")), (-0.75, -0.6, -0.45), (0, 0, 1)); im.save(R / "iso_head_up_lift_high.png")
    im, _ = raster(gather(G.pose(L, base, -22.0, "mid"), cut=8.0), (0, -1, 0), (0, 0, 1)); im.save(R / "section_head-22_lift_mid.png")
    im, _ = raster(gather(G.pose(L, base, 45.0, "high"), cut=8.0), (0, -1, 0), (0, 0, 1)); im.save(R / "section_head+45_lift_high.png")
    im, _ = raster(gather(rest, skip=("chassis", "rear_cover", "head_", "face_plate", "ear_cap", "neck_deck", "track", "wheel", "speaker_lid", "neck_yoke", "battery_tray", "servo_hood")), (-0.7, 0.7, -0.6), (0, 0, 1)); im.save(R / "internals.png")
    print("renders in", R)

if __name__ == "__main__":
    L = G.load(); base = G.build_static(L)
    main()
