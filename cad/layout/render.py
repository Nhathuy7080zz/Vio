"""Working pictures of the layout itself: sections with labels, the inside, both head poses. Written to renders/ next to this file.
The pictures of the product come from cad/src/render_all.py.   python render.py [--layout copy.json] [--out dir] [--only name,name]"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import math, pathlib, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
import datums as D
import layout as G
import fastgeo as F

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / "src"))
from render_all import Scene, camera, render          # the same light and the same shapes

SKIN = ("chassis", "rear_cover", "battery_lid", "battery_strip", "speaker_lid", "neck_yoke", "deck_bar", "head_front", "head_rear", "face_plate", "disc_", "track", "wheel", "lift_fork")
PALETTE = dict(board_tray=(210, 170, 90), neck_yoke=(120, 128, 150), head_rear=(150, 156, 172), head_front=(176, 182, 196), lift_crank=(220, 150, 40), lift_pin=(220, 150, 40), head_journal=(220, 150, 40),
               speaker_lid=(190, 150, 90), battery=(90, 110, 190), head_servo=(60, 130, 220), lift_servo=(60, 130, 220), head_horn=(240, 240, 240), lift_horn=(240, 240, 240), audio=(170, 60, 130),
               speaker=(60, 60, 66), tof=(130, 60, 170), aht20=(130, 60, 170), lcd=(40, 150, 210), camera=(20, 20, 24))
# name: (head, lift, azimuth, elevation, cut at Y or None, parts left out, labels at the parts)
SHOTS = {
    "section_left": (0, "low", 90, 0, 12.5, (), ("camera", "camera_cable", "lcd", "aht20", "battery", "speaker", "main_board", "audio", "head_rear", "rear_cover", "lift_servo")),
    "section_middle": (0, "low", 90, 0, 0.3, (), ("battery", "speaker", "lcd", "head_servo", "main_board", "lift_servo", "tof", "speaker_lid", "battery_lid", "neck_yoke")),
    "section_right": (0, "low", 90, 0, -12.0, (), ("head_servo", "battery", "main_board", "motor_rear_right", "ir_rx", "slide_switch")),
    "section_left_up": (45, "high", 90, 0, 12.5, (), ("camera_cable", "camera", "lift_crank")),
    "section_left_down": (-22, "low", 90, 0, 12.5, (), ("camera_cable", "camera", "lift_crank")),
    "inside_front": (0, "low", 40, 32, None, SKIN, ("main_board", "battery", "head_servo", "lcd", "camera", "lift_servo", "audio", "lift_crank", "speaker")),
    "inside_rear": (0, "low", 145, 30, None, SKIN, ("main_board", "battery", "head_servo", "speaker", "lift_crank")),
    "cover_off": (0, "low", 145, 38, None, ("rear_cover", "battery_lid", "battery_strip", "speaker_lid", "speaker"), ("neck_yoke", "main_board", "battery", "chassis")),
    "neck": (0, "low", 60, 25, None, ("rear_cover", "battery_lid", "battery_strip", "speaker_lid", "speaker", "battery", "head_front", "face_plate", "track_left", "wheel_front_left", "wheel_rear_left", "lift_fork"), ("neck_yoke", "camera_cable", "head_servo", "lift_crank", "head_journal")),
}


def shot(S, name, width=1100):
    head, lift, az, el, cut, skip, labels = SHOTS[name]
    items = {n: (g, PALETTE.get(n, c), V, N) for n, (g, c, V, N) in S.posed(head, lift).items() if not n.startswith(tuple(skip) or ("-",))}
    if cut is not None:
        items = {n: q for n, q in items.items() if len(q[2]) and q[2][..., 1].min() < cut}
    im = render(items, az, el, cut, width=width, shadow=False)
    d, r, u = camera(az, el)                          # the same frame as in render()
    P = np.concatenate([q[2].reshape(-1, 3) for q in items.values() if len(q[2])])
    if cut is not None:
        P = P[P[:, 1] <= cut + 0.5]
    x, y = P @ r, P @ u
    bw, bh = x.max() - x.min(), y.max() - y.min()
    sc = min(width / (bw * 1.14), width * 0.9 / (bh * 1.16))
    x0, y1 = x.min() - (im.width / sc - bw) / 2, y.max() + (im.height / sc - bh) / 2
    dr = ImageDraw.Draw(im)
    for n in labels:
        if n not in items:
            continue
        V = items[n][2].reshape(-1, 3)
        if cut is not None:
            near = V[np.abs(V[:, 1] - cut) < 6]
            V = near if len(near) else V
        c = (V.min(0) + V.max(0)) / 2
        X, Y, w = (c @ r - x0) * sc, (y1 - c @ u) * sc, dr.textlength(n)
        dr.rectangle([X - w / 2 - 2, Y - 7, X + w / 2 + 2, Y + 6], fill=(255, 255, 255))
        dr.text((X - w / 2, Y - 6), n, fill=(0, 0, 0))
    return im


def main():
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if "--layout" in a:
        os.environ["VIO_LAYOUT"] = str(pathlib.Path(opt("--layout")).resolve())
    out = pathlib.Path(opt("--out", HERE / "renders")); out.mkdir(parents=True, exist_ok=True)
    S = Scene(F.load())
    if not a:                                             # a full run into renders/: pictures it no longer makes go
        for f in out.glob("*.png"):
            if f.stem not in SHOTS: f.unlink()
    for n in (opt("--only").split(",") if "--only" in a else SHOTS):
        shot(S, n).save(out / f"{n}.png"); print(n, flush=True)


if __name__ == "__main__":
    main()
