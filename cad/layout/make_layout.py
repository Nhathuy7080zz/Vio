"""Generate layout.json (robot frame, mm). All design numbers live here; layout.py only builds."""
import json, math, pathlib
from layout import round_poly

HERE = pathlib.Path(__file__).parent
STEP = "../../pcb/3d/vio_rev_a_main_board.step"      # relative to this folder

def box(x0, x1, y0, y1, z0, z1, **kw):
    return dict(box=[x0, x1, min(y0, y1), max(y0, y1), z0, z1], **kw)
def cyl(p0, p1, r): return dict(cyl=[list(p0), list(p1), r])
def ycyl(x, z, y0, y1, r): return cyl((x, y0, z), (x, y1, z), r)
def xcyl(y, z, x0, x1, r): return cyl((x0, y, z), (x1, y, z), r)
def zcyl(x, y, z0, z1, r): return cyl((x, y, z0), (x, y, z1), r)
def path(pts, r): return dict(path=[[list(p) for p in pts], r])
def xz(pts, y0, y1): return dict(prism=dict(plane="XZ", pts=pts, frm=y0, to=y1))   # pts [x,z(,fillet_r)]
def yz(pts, x0, x1): return dict(prism=dict(plane="YZ", pts=pts, frm=x0, to=x1))   # pts [y,z(,fillet_r)]
def isect(*p): return dict(isect=list(p))
def xy(pts, z0=-5, z1=100): return dict(prism=dict(plane="XY", pts=pts, frm=z0, to=z1))   # pts [x,y(,fillet_r)]
def mirror(pts, s): return [[p[0], s * p[1]] + list(p[2:]) for p in pts]      # plan [x,y]
def mirror_yz(pts, s): return [[s * p[0], p[1]] + list(p[2:]) for p in pts]   # section [y,z]
def arc_band(cx, cz, r0, r1, a0, a1, y0, y1, n=12):
    """curved wall concentric with an axis along Y (side view angle, 0 = +X, positive up)"""
    a = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    pts = [[cx + r1 * math.cos(t), cz + r1 * math.sin(t)] for t in a] + [[cx + r0 * math.cos(t), cz + r0 * math.sin(t)] for t in a[::-1]]
    return xz(pts, y0, y1)
def sym(half):
    """mirror a right-to-left half profile [(y>0, z, r)] bottom->top into a closed YZ outline"""
    return [list(p) for p in half] + [[-p[0], p[1]] + list(p[2:]) for p in reversed(half)]

P = []
def part(name, kind, group, add, sub=(), mass=None, unmeasured=False, color=None, note="", **kw):
    P.append(dict(name=name, kind=kind, group=group, add=add, sub=list(sub), mass_g=mass,
                  unmeasured=unmeasured, color=color, note=note, **kw))
def bought(n, add, mass, um=True, group="fixed", color=(40, 90, 200), **kw):
    part(n, "bought", group, add, mass=mass, unmeasured=um, color=color, **kw)
def printed(n, add, sub=(), group="fixed", color=(120, 122, 128), **kw):
    part(n, "printed", group, add, sub, color=color, **kw)
def wire(n, add, mass=0.3, color=(230, 200, 40), group="fixed", **kw):
    part(n, "wire", group, add, mass=mass, color=color, **kw)

# ---------------------------------------------------------------- main datums
BZ0, BZ1 = 33.0, 34.6                 # board battery face / upper face (raised 2.0 vs doc)
XR, XF, ZA, RW = 25.0, 73.0, 14.5, 14.5  # axles, wheel/track outer radius
TY0, TY1 = 23.9, 34.9                 # track |Y|
HP = (68.0, 46.5)                     # head pivot (x,z), axis along Y
HF = 85.0                             # head front face X (limited by the 75 mm camera cable)
HR = HP[0] - 10.0                     # head rear face X
HS = HP[0] + 7.0                        # head front/rear split X
HB, HT = HP[1] + 1.0, HP[1] + 37.5    # head bottom / top
LP = (56.0, 43.0)                     # lift pivot
LS = (53.0, 14.0)                     # lift servo shaft
R_CR, R_ARM = 8.0, 66.0
ARM0, ARM1 = 28.8, 32.8               # lift arm |Y|
LIFT = dict(low=-26.0, mid=-2.5, high=20.0)
HEAD = [-22.0, 0.0, 45.0]
CRANK_OFFSET = 176.6                  # crank angle = arm angle + this (rod square to crank at mid)
MF = 21.2                             # motor face |Y| (0.2 pad on the wall: 1.2 under the M1.6 heads)
CY = 12.5                             # camera lens Y: where the flat cable arrives after one fold
TREAD = dict(lug_height=0.8, lug_pitch=6.0, lug_width=2.5, lugs_inside_tread_radius=True, rib_width=2.4, rib_height=1.2, groove_width=3.2, groove_depth=1.55)
RIB_Y = (TY0 + TY1) / 2

# ---------------------------------------------------------------- electronics
part("main_board", "board", "fixed", [dict(step=STEP, transform="X=x+13, Y=-y-19.5, Z=34.6-z (turned 180 deg about X)")],
     mass=16.0, color=(20, 130, 60), note="real board 1.6 thick: Z 33.0..34.6")
bought("battery", [box(14, 64, -17, 17, 21.6, 27.6)], 24.0, color=(60, 70, 160))
part("battery_swell", "volume", "fixed", [box(14, 64, -17, 17, 27.6, 28.6)], color=(150, 150, 220), note="1 mm swelling room, then 0.4 insulator sheet")
bought("thermistor", [xcyl(-2, 25, 64.1, 67.0, 1.5)], 0.1)
# motors: face on the chassis wall pad |Y|=MF, D shafts outwards
for nm, x, k in (("motor_front_left", XF, 1), ("motor_rear_right", XR, -1)):
    bought(nm, [box(x - 6, x + 6, k * MF, k * (MF - 24.0), ZA - 5, ZA + 5),
                box(x - 8.65, x + 8.65, k * (MF - 24.0), k * (MF - 30.3), ZA - 5.25, ZA + 5.25),
                ycyl(x, ZA, k * MF, k * (MF + 10), 1.5)], 15.0, color=(190, 190, 195), holds=["wheel_"])
    P[-1]["sub"] = [box(x - 2, x + 2, k * 22.0, k * 33, ZA + 1.0, ZA + 2)]
# lift servo MG90S flat, shaft +Y, tip at |Y|=20.6
bought("lift_servo", [box(36.2, 59.0, -7.6, 14.9, 8.0, 20.2), box(31.5, 63.7, 10.0, 12.5, 8.0, 20.2),
                      ycyl(LS[0], LS[1], 14.9, 18.8, 6.0), ycyl(LS[0], LS[1], 18.8, 20.6, 2.4)], 13.5, color=(40, 90, 200))
# head servo SG90, axis along Y, shaft -Y (right side)
HX0 = HP[0] + 5.9 - 22.5              # body rear X
bought("head_servo", [box(HX0, HX0 + 22.5, -17.5, 5.2, HP[1] - 5.9, HP[1] + 5.9),
                      box(HX0 - 4.85, HX0 + 27.35, -13.3, -10.8, HP[1] - 5.9, HP[1] + 5.9),
                      ycyl(HP[0], HP[1], -19.8, -17.5, 5.0), ycyl(HP[0], HP[1], -21.8, -19.8, 2.4)], 9.0, color=(40, 120, 220))
bought("head_horn", [ycyl(HP[0], HP[1], -21.8, -19.6, 3.6), box(HP[0] - 2.4, HP[0] + 2.4, -21.8, -20.0, HP[1], HP[1] + 13)],
       0.5, group="head", color=(240, 240, 240), holds=["head_servo"])
bought("tof", [box(80.2, 84.6, -11.7, 11.7, 24.7, 34.9, rot=dict(axis="y", deg=-4, about=[82.4, 0, 29.8])),
               box(80.4, 82.0, -17.45, 17.45, 30.0, 34.9)], 2.0, color=(120, 40, 160))
bought("audio", [box(74.4, 79.4, -7.6, 19.0, 21.6, 38.2)], 4.0, color=(160, 40, 120))
bought("mic_gasket", [dict(cyl=[[79.4, 17, 24.4], [85.0, 17, 24.4], 2.2])], 0.1, color=(30, 30, 30))
bought("speaker", [zcyl(31, -4, 46.2, 50.5, 10.0)], 4.0, color=(30, 30, 30))
for nm, x, y in (("cliff_front_left", 82.3, 15.0), ("cliff_front_right", 82.3, -15.0),
                 ("cliff_rear_left", 16.0, 15.0), ("cliff_rear_right", 16.0, -15.0)):
    bought(nm, [box(x - 2.9, x + 2.9, y - 5.1, y + 5.1, 4.0, 11.0)], 0.8, color=(10, 10, 10))
bought("slide_switch", [box(42.0, 54.7, -17.9, -11.2, 8.0, 14.4), box(43.5, 53.2, -15.2, -13.9, 14.4, 19.2),
                        box(46.3, 49.3, -15.8, -13.3, 3.0, 8.0)], 1.5, color=(200, 60, 40))
DX, DY, HX_W = 17.0, 5.5, 13.6      # contact screw X, |Y|, lead hole X
for nm, s in (("dock_screw_left", 1), ("dock_screw_right", -1)):
    bought(nm, [zcyl(DX, s * DY, 3.0, 5.0, 2.75), zcyl(DX, s * DY, 5.0, 6.0, 3.0), box(13.1, DX, s * (DY - 1.2), s * (DY + 1.2), 5.5, 6.0),
                zcyl(DX, s * DY, 6.0, 9.0, 1.25)], 0.8, um=True, color=(200, 200, 205),
           note="M3x4 pan head steel, washer 0.5 + ring lug 0.5 under the head, self-taps into the 2 mm floor; head face Z 3")
MZ = 13.5
for nm, s in (("magnet_left", 1), ("magnet_right", -1)):
    bought(nm, [xcyl(s * 15, MZ, 0.8, 2.8, 2.5)], 0.3, color=(210, 210, 220))

# head parts (modelled at tilt 0)
CZ = HB + 6.2                         # camera lens height
LZ = HB + 5.8                         # LCD module board bottom
bought("lcd", [box(HF - 7.6, HF - 6.0, -15.5, 15.5, LZ, LZ + 28), box(HF - 6.0, HF - 3.1, -15.5, 15.5, LZ + 4.75, LZ + 23.25)], 7.0, group="head", color=(30, 160, 220))
bought("lcd_plug", [box(HF - 12.6, HF - 7.6, -10, 10, LZ + 21.8, LZ + 26.8)], 0.5, group="head", color=(230, 200, 40))
bought("camera", [box(HF - 5.8, HF - 2.8, CY - 4, CY + 4, CZ - 4, CZ + 4), xcyl(CY, CZ, HF - 2.8, HF, 3.5)], 2.0, group="head", color=(20, 20, 20))
IZ = LZ + 20.8
bought("ir_led", [xcyl(19.5, IZ, HF - 9.7, HF - 1.0, 2.9)], 0.4, um=False, group="head", color=(150, 80, 220))
bought("ir_rx", [box(HF - 5.7, HF - 0.6, -22.55, -16.45, IZ - 3.6, IZ + 3.5)], 0.5, um=False, group="head", color=(60, 30, 30))
AZ = HB + 18.5
bought("aht20", [box(HR + 3.1, HR + 6.3, -7.5, 7.5, AZ, AZ + 10.4)], 1.0, group="head", color=(120, 40, 160))

# mated plugs and wire bends
def plug(n, *a, **kw): part(n, "plug", "fixed", [box(*a)], mass=0.3, color=(240, 240, 230), unmeasured=True, **kw)
plug("plug_J2_tof", 48.6, 56.6, -22.5, -19.2, 29.7, 33.0)
plug("plug_J4_cliff_right", 21.4, 29.4, -22.5, -19.2, 29.7, 33.0)
plug("plug_J3_cliff_left", 25.4, 33.4, 19.2, 22.5, 29.7, 33.0)
plug("plug_J12_battery", 46.8, 54.4, -24.5, -19.3, 34.7, 40.4)
plug("plug_J5_head", 56.3, 64.3, -23.0, -19.2, 34.6, 37.6)
plug("plug_J8_lcd", 44.9, 48.3, 4.1, 14.0, 39.0, 41.0)

wire("w_J8_bend", [path([(46.6, 9, 40.8), (47.0, 11, 41.2), (49, 14, 41.6)], 0.9)])
NECK_LOOM = [(49, 14, 41.6), (52, 15, 44), (HP[0], 15.2, HP[1])]
wire("w_lcd_neck", [path(NECK_LOOM, 1.7)], mass=0.8)
wire("w_head_sensors", [path([(64.3, -21, 36.3), (73, -20, 37.3), (73, 11, 37.3), (72, 15, 40.5), (HP[0], 15.4, HP[1] - 0.5)], 0.95)], mass=0.6)
wire("w_motor_left", [path([(73, -10.2, 15), (69, -11, 16.5), (69, -11, 23.5), (68.6, -6, 24), (68.6, 5, 24), (65.6, 14, 24), (64, 19.2, 24), (42, 19.0, 26.5), (39, 20.4, 33), (39, 20.4, 36.0), (39, 18.4, 36.0)], 1.0)])
wire("w_motor_right", [path([(26, 9.6, 15), (33, 7, 16), (34.8, -9, 17), (34.8, -12, 18), (39, -14, 19), (39, -19.8, 19), (41, -20.3, 25), (43, -20.4, 30), (43, -20.6, 33), (43, -20.3, 36.2), (43, -8.3, 36.2)], 1.0)])
wire("w_battery", [path([(64.9, -8, 24.6), (64.9, -20.2, 25.3), (58, -20.2, 28), (56, -20.3, 30.5), (55, -23.3, 33.6), (53, -25.3, 37.2), (50.6, -25.6, 37.6), (50.6, -24.6, 37.6)], 0.9)], mass=1.0)
wire("w_thermistor", [path([(65.5, -2, 26.2), (65.5, -3.4, 29.4), (62, -3.4, 29.5), (40, -3.4, 29.6), (38.2, -3.4, 33.0)], 0.5)])
wire("w_switch", [path([(48, -14.6, 19.3), (50, -19, 20), (54, -20.4, 24.5), (63, -20.4, 24.6), (64.7, -20.2, 25), (64.7, -14, 26), (67, -12.0, 29), (67, -11.5, 33.0)], 0.8)], mass=0.6)
wire("w_cliff_front_left", [path([(82, 14, 11), (82, 20.7, 17), (80, 20.7, 20.4), (66, 20.7, 20.4), (65.4, 19.2, 23.5), (62, 19.1, 24.4), (44, 19.0, 24.2), (34, 20.6, 28), (32, 20.7, 30), (29.4, 21.5, 31.0)], 0.6)])
wire("w_cliff_rear_left", [path([(16, 16, 11), (16, 20, 19), (22, 20.6, 23), (28, 20.6, 28), (29.4, 21.5, 30.8)], 0.7)])
wire("w_cliff_front_right", [path([(82, -14, 11), (82, -20.7, 17), (80, -20.7, 20.4), (66, -20.7, 20.4), (65.4, -20.3, 23.5), (62, -19.8, 24.4), (40, -19.8, 24.0), (30, -20.6, 26.5), (28, -20.7, 30), (25.4, -21.5, 31.0)], 0.6)])
wire("w_cliff_rear_right", [path([(16, -16, 11), (16, -20, 21), (20, -20.6, 23), (24, -20.6, 28), (25.4, -21.5, 30.8)], 0.7)])
wire("w_tof", [path([(80.0, -15, 30.3), (72, -20.4, 30.4), (64, -20.4, 30.4), (58, -21, 31), (56.6, -22.6, 31.4), (52.6, -22.6, 31.3)], 0.85)])
wire("w_dock_left", [path([(13.6, 5.5, 5.8), (13.6, 6.5, 12.5), (13.8, 20.6, 12.5), (16, 20.6, 22), (34, 19.8, 25), (36.3, 20.4, 30), (36.5, 20.4, 36.0), (37, 13.4, 35.6)], 0.6)])
wire("w_dock_right", [path([(13.6, -5.5, 5.8), (13.6, -6.5, 12.5), (13.8, -20.6, 12.5), (16, -20.6, 21.5), (19, -20.6, 26), (19.8, -20.6, 36), (24, -14, 36.4), (39.3, 13.0, 35.6)], 0.6)])
wire("w_audio", [box(70.0, 74.4, -7.5, 13.0, 34.7, 37.4)], mass=1.0)
# speaker leads: along the left wall outboard of the pushrod, over the J8 plug, into the chamber front wall
SPK = [(74.6, 17.6, 37.0), (73, 18.9, 37.0), (71, 22.4, 37), (60, 23.2, 36.8), (46, 23.2, 37.2), (42.3, 22.5, 39), (43, 16, 42), (45, 12, 42.5), (45, 3, 43), (40.5, 1, 45), (39.5, 0, 47.5)]
wire("w_speaker", [path(SPK, 0.8)])
# servo leads (3 wires each, plug cut off). SG90 lead leaves the rear end of the head servo, MG90S the rear end of the lift servo
wire("w_servo_head", [path([(HX0, 3.5, 43.0), (48, 4.5, 41.5), (43, 6.0, 37.6), (40, 7.0, 36.4), (36.7, 7.2, 35.2)], 0.9)], mass=1.0)
wire("w_servo_lift", [path([(36.2, -5.5, 15.0), (34.6, -5.5, 15.8), (38.0, -9, 16.8), (40.5, -19.8, 18), (45.6, -20.2, 28), (45.6, -20.4, 33), (45.6, -20.2, 36.4), (44.25, -12, 36.6), (44.25, -0.2, 35.2)], 0.9)], mass=1.0)
# head side of the two looms, from the pivot to each module (they turn with the head)
neck_end = (HP[0], 15.3, HP[1])
UP = [neck_end, (71.5, 15.3, 45.3), (73.3, 21.2, 45.4), (73.5, 21.2, 47.6), (73.5, 21.0, 55)]
wire("w_lcd_head", [path(UP + [(74, 13, LZ + 8), (HF - 12.0, 9, LZ + 24)], 1.2)], mass=0.5, group="head")
wire("w_aht_head", [path(UP + [(68.8, 14, 60), (68.8, 7, AZ + 3), (HR + 6.6, 7, AZ + 3)], 0.7)], mass=0.3, group="head")
wire("w_ir_led_head", [path(UP + [(73, 17, IZ - 8), (HF - 9.5, 19.5, IZ)], 0.6)], mass=0.3, group="head")
wire("w_ir_rx_head", [path(UP + [(73, 14, 62), (70.5, -17, 67), (73, -19.5, IZ - 3), (HF - 5.6, -19.5, IZ - 2)], 0.6)], mass=0.3, group="head")

# flat camera cable: [x,y,z,head_frame]. Leaves J21 lens side up, ONE crease at point "fold" turns it forward and
# 16 deg inward (lens side down), climbs over the lift crank, the 16 deg run out over the last 30 mm, bends up into
# the camera from below: lens side +X, picture upright. All bends after the crease are about axes across the cable.
part("camera_cable", "ribbon", "fixed", [dict(ribbon=dict(width=12.5, t=0.3, fold=2, pts=[
    [24.45, 19.2, 35.6, 0], [24.45, 21.5, 36.9, 0], [24.45, 24.2, 37.5, 0],
    [28.3, 23.1, 38.3, 0], [46.0, 18.02, 49.35, 0], [56.0, 15.7, 49.75, 0], [68.0, 13.8, 49.6, 0],
    [74.5, 13.0, 48.7, 1], [77.6, 12.6, 48.5, 1], [79.2, CY, 48.7, 1], [HF - 4.9, CY, 49.4, 1], [HF - 4.9, CY, 50.4, 1]]))],
     mass=0.8, color=(230, 140, 30), length_limit=75.0, insertion=3.5, unmeasured=True)

# ---------------------------------------------------------------- drivetrain
G0, G1 = RIB_Y - TREAD["groove_width"] / 2, RIB_Y + TREAD["groove_width"] / 2
for nm, x, k, drive in (("wheel_front_left", XF, 1, True), ("wheel_front_right", XF, -1, False),
                        ("wheel_rear_left", XR, 1, False), ("wheel_rear_right", XR, -1, True)):
    sub = [ycyl(x, ZA, k * 23.0, k * 36, 1.55 if drive else 1.15)] + ([] if drive else [ycyl(x, ZA, k * 30.0, k * 36, 2.2)])
    printed(nm, [ycyl(x, ZA, k * TY0, k * G0, 12.45), ycyl(x, ZA, k * (G0 - 0.05), k * (G1 + 0.05), 12.45 - TREAD["groove_depth"]),
                 ycyl(x, ZA, k * G1, k * TY1, 12.45)], sub, group="wheel", color=(150, 152, 158), holds=["motor_"])
    if drive:
        P[-1]["add_after"] = [box(x - 1.2, x + 1.2, k * TY0, k * (MF + 10), ZA + 1.05, ZA + 1.6)]     # D flat
for nm, s in (("track_left", 1), ("track_right", -1)):
    def stadium(r):
        a = [[XF + r * math.sin(t), ZA + r * math.cos(t)] for t in [math.pi * i / 16 for i in range(17)]]
        b = [[XR - r * math.sin(t), ZA - r * math.cos(t)] for t in [math.pi * i / 16 for i in range(17)]]
        return a + b
    bought(nm, [xz(stadium(RW), s * TY0, s * TY1)], 6.0, um=True, group="wheel", color=(25, 25, 28))
    P[-1]["sub"] = [xz(stadium(12.5), s * 23, s * 36)]
    w = TREAD["rib_width"] / 2
    P[-1]["add_after"] = [xz(stadium(12.55), s * (RIB_Y - w), s * (RIB_Y + w))]
    P[-1]["sub_after"] = [xz(stadium(12.5 - TREAD["rib_height"]), s * (RIB_Y - w - 0.1), s * (RIB_Y + w + 0.1))]

# ---------------------------------------------------------------- chassis
SEC_OUT = sym([(23.4, 6), (23.4, 29.25), (26, 31.85), (26, 60)])
SEC_IN = sym([(21.4, 8), (21.4, 29.4), (24, 32), (24, 61)])
side_out = [[0, 10, 3], [4, 6, 3], [87, 6, 6], [87, 40], [61, 40], [61, 38], [0, 38]]
PLAN_OUT = [[0, -26, 6], [87, -26, 6], [87, 26, 6], [0, 26, 6]]
PLAN_IN = [[2, -24, 4], [85, -24, 2.5], [85, 24, 2.5], [2, 24, 4]]
shell = isect(xz(side_out, -40, 40), yz(SEC_OUT, -1, 90), xy(PLAN_OUT))
cavity = isect(xz([[2, 8], [85, 8, 4], [85, 60], [2, 60]], -40, 40), yz(SEC_IN, 0, 90), xy(PLAN_IN))
# fender bulges over both tracks: room for the camera cable fold on the left, the same shape on the right
FEND_PLAN_OUT = [[7, 22], [14, 31.6, 5], [44, 31.6, 5], [51, 22]]
FEND_PLAN_IN = [[11, 22], [15, 29.8, 3], [41, 29.8, 3], [46, 22]]
def fender(sec, plan, s): return isect(yz(mirror_yz(sec, s), 0, 60), xy(mirror(plan, s)))
CH_FEND_OUT = [[22.0, 28.4], [23.0, 28.85], [31.6, 37.45], [31.6, 38.0], [22.0, 38.0]]
CH_FEND_IN = [[22.0, 29.9], [22.3, 29.9], [29.8, 37.4], [29.8, 38.5], [22.0, 38.5]]
USB_CUT = box(28.9, 42.4, -19.9, -36, 32.2, 40.2)
J12_WINDOW = box(46.0, 54.9, -20, -36, 34.2, 40.6)        # the battery plug comes straight out of the right side

def j12_bulge(z0, z1): return [box(45.0, 60.4, s * 24, s * 28.2, z0, z1) for s in (1, -1)]
def relief(x0, x1, s, ymax, z0, z1):
    """pocket in the side wall that follows the 45 degree flare, so that 1.2 of wall always remains"""
    zc = ymax + 7.2
    pts = [[19.9, z0], [min(ymax, z0 - 7.2), z0], [ymax, min(zc, z1)]] + ([[ymax, z1]] if z1 > zc else []) + [[19.9, z1]]
    return yz(mirror_yz(pts, s), x0, x1)
reliefs = [relief(20, 35, 1, 22.5, 29.5, 33.6), relief(20, 31, -1, 22.5, 29.5, 33.6), box(40, 58.5, 20, 22.2, 8, 40),
           relief(47, 58.5, -1, 23.6, 29.5, 33.6), relief(52, 58.5, -1, 24.8, 29.8, 34.1), box(52, 60, -25.8, -20, 34, 38),
           box(60, 66, -23.8, -20, 34, 38), box(46, 56, -25.8, -20, 34, 38.1), box(56, 67, -24.2, -20, 34.2, 38)]
# inner structure added after the cavity
TS, DKX, DKY = 19.1, 76.6, 21.3           # tray screws |Y|; deck screw
tongues = []
for s in (1, -1):
    tongues += [box(11.6, 12.9, s * 13.1, s * 21.6, 31.8, 35.8), box(12.9, 13.9, s * 13.1, s * 19.1, 31.75, 32.95),
                box(12.9, 13.9, s * 13.1, s * 19.1, 34.65, 35.85), box(11.6, 13.9, s * 19.6, s * 21.6, 28, 35.8)]
# left board post in the chassis; the right one rides on the battery tray so that the front motor can be lowered in
posts = [zcyl(68.51, 16.79, 25.0, 33.0, 2.45), box(66.1, 70.8, 17.0, 21.6, 26.8, 29.4)]
tray_bosses = [box(x - 2.5, x + 2.5, s * 17.0, s * 21.6, 16.5, 20.4) for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1))]
idler_bosses = [ycyl(XF, ZA, -19.25, -21.6, 3.2), ycyl(XR, ZA, 19.25, 21.6, 3.2)]
motor_pads = [box(x - 6.2, x + 6.2, k * MF, k * 21.6, 9.2, 19.8) for x, k in ((XF, 1), (XR, -1))]
cradle = [box(34.6, 36.0, -7.6, 9.8, 7.9, 14), box(59.2, 60.6, -7.6, 9.8, 7.9, 14), box(36, 59, -9.2, -7.8, 7.9, 14),
          box(63.9, 65.3, 9.2, 13.4, 7.9, 16)]
switch_pocket = [box(40.6, 41.8, -19.3, -9.8, 7.9, 12), box(54.9, 56.1, -19.3, -9.8, 7.9, 12)]
magnet_boss = [xcyl(s * 15, MZ, 1.9, 3.8, 3.8) for s in (1, -1)]
dock_boss = [zcyl(DX, s * DY, 7.9, 9.0, 2.8) for s in (1, -1)]          # 3 mm of thread for the dock screws
collars = []
for x, y in ((82.3, 15), (82.3, -15), (16, 15), (16, -15)):
    collars.append(box(x - 4.35, x + 4.35, y - 6.55, y + 6.55, 6.0 if x > 50 else 4.6, 8.0))
cover_boss = [box(14, 18.5, s * 20.2, s * 24.1, 38 - 6, 44.5) for s in (1, -1)]
cover_boss += [box(14, 17.8, s * 23.5, s * 29.0, 32.6, 37.9) for s in (1, -1)]      # webs across the fender to the wall
lift_boss = []
for s in (1, -1):
    lift_boss += [box(LP[0] - 4.2, LP[0] + 4.2, s * 26.0, s * 28.2, 37.9, LP[1]), ycyl(LP[0], LP[1], s * 26.0, s * 28.2, 4.2)]
lift_boss.append(ycyl(LP[0], LP[1], -28.2, -31.0, 2.5))     # right arm journal stub
bay = [box(80.2, 85.1, 16.0, 21.6, 27.0, 29.9), box(81.75, 85.1, -16.0, -21.6, 27.0, 29.9)]   # ToF ear ledges; the right one is short, the motor passes it
deck_boss = [box(74.5, 79.3, 19.2, 24.1, 31.0, 37.5)]      # one screw; the right side of the deck is held down by the yoke

cuts = [USB_CUT, J12_WINDOW]
for s, x in ((1, XF), (-1, XR)):                             # driven axle + M1.6 motor screws
    cuts += [ycyl(x, ZA, s * 20, s * 27, 2.3)] + [ycyl(x + dx, ZA, s * 20, s * 27, 0.9) for dx in (-4.5, 4.5)]
    cuts += [ycyl(x + dx, ZA, s * 22.4, s * 27, 1.7) for dx in (-4.5, 4.5)]
cuts += [ycyl(XF, ZA, -17.5, -23.6, 0.85), ycyl(XR, ZA, 17.5, 23.6, 0.85)]
for x, y in ((82.3, 15), (82.3, -15), (16, 15), (16, -15)):
    cuts.append(box(x - 3.1, x + 3.1, y - 5.3, y + 5.3, 3.0, 11.2))
cuts += [box(44.6, 51.0, -16.4, -12.7, 3, 9)]                # switch lever slot
cuts += [zcyl(DX, s * DY, 5, 9.2, 1.25) for s in (1, -1)] + [zcyl(HX_W, s * DY, 5, 9, 0.7) for s in (1, -1)]
cuts += [xcyl(s * 15, MZ, 0.7, 4.0, 2.6) for s in (1, -1)]
# front wall windows: ToF, mic
cuts += [box(84.4, 88, -4.0, 4.0, 25.0, 31.6), xcyl(17, 24.4, 78.9, 88, 2.35)]
# screw pilots
cuts += [zcyl(68.51, 16.79, 24.5, 34, 0.85)]
cuts += [zcyl(x, s * TS, 15.5, 21, 0.85) for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1))]
cuts += [ycyl(16.2, 41.5, s * 19, s * 25, 0.85) for s in (1, -1)]
cuts += [ycyl(LP[0], LP[1], 20, 29, 2.7), ycyl(LP[0], LP[1], -24, -32, 0.85)]
cuts += [zcyl(DKX, DKY, 31, 39, 0.85)]
cuts += [box(46.5, 57.5, -26, -30, 29, 31)]
# cover rear lip ledge and front tongue slots
ledges = [box(2.0, 3.6, y0, y1, 33.6, 36.0) for y0, y1 in ((12.5, 17.0), (-17.0, -12.5))]

printed("chassis", [shell] + j12_bulge(32.8, 38) + [fender(CH_FEND_OUT, FEND_PLAN_OUT, s) for s in (1, -1)],
        [cavity] + [fender(CH_FEND_IN, FEND_PLAN_IN, s) for s in (1, -1)], color=(95, 98, 105))
P[-1]["add_after"] = tongues + posts + tray_bosses + idler_bosses + motor_pads + cradle + switch_pocket + magnet_boss + dock_boss + collars + cover_boss + lift_boss + bay + deck_boss + ledges
P[-1]["sub_after"] = reliefs + [box(45.0, 54.8, s * 23.9, s * 26.9, 34.2, 39) for s in (1, -1)] + cuts

# ---------------------------------------------------------------- small printed parts
# battery tray: also carries the right board post and the audio module, both of which stand over the front-left motor
tray_x = ((37, 1), (62, 1), (34.5, -1), (61, -1))
printed("battery_tray", [box(12.8, 64.6, -17.6, 17.6, 20.4, 21.6)] + [box(x - 2.5, x + 2.5, s * 17.0, s * 21.4, 20.4, 21.6) for x, s in tray_x]
        + [box(x0, x0 + 1.3, -17.6, -11.5, 14.45, 20.5) for x0 in (42.0, 53.4)] + [box(12.8, 14.0, -17.6, 17.6, 21.5, 23.6), box(64.15, 65.35, 8, 13.5, 21.5, 24)]
        + [box(64.5, 73.0, -19.4, 13.5, 20.4, 21.6), box(72.0, 80.2, -9.2, 15.5, 20.4, 21.6), box(72.0, 79.0, 15.4, 17.5, 20.4, 21.6), box(79.4, 80.7, -9.2, -7.6, 20.4, 21.6),
           zcyl(68.39, -16.98, 21.5, 33.0, 2.45), box(73.0, 74.2, -9.0, -7.8, 21.5, 30.0), box(79.5, 80.7, -9.0, -7.8, 21.5, 24.4)],
        [box(43.35, 53.35, -17.7, -11.0, 20, 22), box(67.5, 70.5, -12.6, -9.4, 20, 22)] + [zcyl(x, s * TS, 20, 23, 1.1) for x, s in tray_x] + [zcyl(68.39, -16.98, 24.5, 34, 0.85)],
        color=(170, 120, 60))
# neck yoke: stands on the two front board screws, holds the head servo and the left pivot
yoke_add = []
for (px, py) in ((68.39, -16.98), (68.51, 16.79)):
    yoke_add += [zcyl(px, py, 34.65, 40.4, 2.45), zcyl(px, py, 38.2, 40.4, 3.4)]      # the PCB allows dia 4.9 up to its part height
EX0, EX1 = HX0 - 4.85, HX0 + 27.35
yoke_add += [box(65.9, 71.0, -18.6, 18.6, 38.6, 40.4),                        # cross beam over the neck wires
             box(EX0, EX1, -10.75, -7.3, 38.6, 40.55),                          # keel under the servo
             box(EX0, EX0 + 4.75, -10.75, -7.3, 40.5, 49.5), box(EX1 - 4.75, EX1, -10.75, -7.3, 40.5, 49.5),
             box(HP[0] - 2.5, HP[0] + 2.5, 19.0, 22.3, 38.6, 48.6), box(HP[0] - 5, 71.0, 14.4, 22.3, 38.6, 40.4)]
YOKE_TAB = box(65.9, 71.0, -21.3, -18.4, 40.25, 41.6)             # presses the right side of the neck deck down
yoke_sub = [zcyl(68.39, -16.98, 33, 45, 1.15), zcyl(68.51, 16.79, 33, 45, 1.15),
            zcyl(68.39, -16.98, 38.6, 46, 2.1), zcyl(68.51, 16.79, 38.6, 46, 2.1),
            box(HX0 - 0.1, HX0 + 22.6, -10.9, -5, HP[1] - 5.95, 56),
            ycyl(HP[0], HP[1], 16, 23, 0.85)] + [ycyl(x, HP[1], -12, -6, 0.85) for x in (EX0 + 2.2, EX1 - 2.2)]
printed("neck_yoke", yoke_add + [YOKE_TAB], yoke_sub, color=(200, 120, 60))

# neck deck: closes the body top around the neck; dropped on the board before the yoke, which traps it
def grow(prim, g=0.3):
    if "box" in prim:
        x0, x1, y0, y1 = prim["box"][:4]
        return box(x0 - g, x1 + g, y0 - g, y1 + g, 36.0, 42.0)
    (x, y, _), _p1, r = prim["cyl"]
    return zcyl(x, y, 36.0, 42.0, r + g)
deck_cut = [grow(q) for q in yoke_add]
deck_cut += [box(48.5, 60.0, 18.4, 25, 36, 42),                     # lift crank and pushrod
             box(48.5, 55.7, -25, -10.4, 36, 42),                   # J12 plug
             box(55.6, 65.0, -24.5, -18.6, 36, 42),                 # J5 plug stays reachable
             box(HX0 - 4.9, HX0 + 27.4, -13.6, -10.4, 36, 39.0),
             box(79.3, 86.0, -22.2, 22.2, 36, 42),                  # the chin shroud of the head swings down here
             box(48.0, 52.5, 0.5, 9.0, 36, 42)]                     # head servo lead
deck_cut += [path(NECK_LOOM, 2.1),
             path([(73, 11, 37.3), (72, 15, 40.5), (HP[0], 15.4, HP[1] - 0.5)], 1.35),
             path([(73, -20, 37.3), (73, 11, 37.3)], 1.35), path([(64.3, -21, 36.3), (73, -20, 37.3)], 1.35)]
deck_cut += [zcyl(DKX, DKY, 37, 41, 1.15), zcyl(DKX, DKY, 39.0, 41, 2.0), box(DKX - 2.0, DKX + 2.0, DKY, 26, 39.0, 41)]
printed("neck_deck", [isect(box(49.0, 84.9, -23.9, 23.9, 37.6, 40.2), xy([[40, -23.9], [84.9, -23.9, 2.5], [84.9, 23.9, 2.5], [40, 23.9]]))],
        [box(40, 81.0, -30, 30, 30, 38.3)] + deck_cut, color=(125, 128, 138))
DR0, DR1, SR0, SR1 = 12.9, 14.1, 14.7, 15.95      # static collar and chin shroud radii about the head axis
# static neck collar, concentric with the head axis so the chin shroud slides around it
P[-1]["add_after"] = [arc_band(HP[0], HP[1], DR0, DR1, -30, -14, -20.0, 20.0), box(DKX - 2.4, DKX + 2.4, 19.3, 23.9, 37.6, 38.4)]   # 1.4 under the screw head
# closed pocket under the chin shroud, so that neither audio module nor ToF shows from above
CHIN_PLAN = [[70, -23.8], [84.8, -23.8, 2.5], [84.8, 23.8, 2.5], [70, 23.8]]
P[-1]["add_after"] += [isect(box(79.5, 84.8, -23.8, 23.8, 35.6, 36.8), xy(CHIN_PLAN))] + \
                      [isect(box(79.5, 84.8, s * 22.2, s * 23.8, 36.7, 38.6), xy(CHIN_PLAN)) for s in (1, -1)] + \
                      [box(78.1, 79.3, -23.0, -9.4, 36.7, 38.4)]      # closes the slit beside the audio module
P[-1]["sub_after"] = [zcyl(DKX, DKY, 36, 39.0, 1.15)]

# rear cover
def cover_side(t, top, dx0, dx1, z0):
    return [[dx0, z0], [dx0, 44.5 - t * 0.6, 4 - t], [12.0 + t * 0.4, top, 10 - t], [45.0 - t, top, 5 - t], [51.0 - t * 0.6, 46.5 - t, 3], [dx1, 43.0 - t], [dx1, z0]]
COV_FEND_OUT = [[23.0, 38.0], [31.6, 38.0], [31.6, 44.5, 3], [26.4, 50.7], [23.0, 50.7]]
COV_FEND_IN = [[22.0, 37.0], [29.8, 37.0], [29.8, 43.6], [24.6, 49.0], [22.0, 49.0]]
cov_side_o = xz(cover_side(0, 52.5, 0.0, 61.0, 38.0), -40, 40)
cov_side_i = xz(cover_side(2, 50.5, 2.0, 59.0, 37.0), -40, 40)
cov_out = isect(cov_side_o, yz(sym([(26, 37), (26, 52.5, 8)]), -1, 70), xy(PLAN_OUT))
cov_in = isect(cov_side_i, yz(sym([(24, 36), (24, 50.5, 6)]), 0, 70), xy(PLAN_IN))
cov_fend_o = [isect(cov_side_o, fender(COV_FEND_OUT, FEND_PLAN_OUT, s)) for s in (1, -1)]
cov_fend_i = [isect(cov_side_i, fender(COV_FEND_IN, FEND_PLAN_IN, s)) for s in (1, -1)]
# neck collar walls: outboard of the head (|Y| 25.5) and inboard of the lift arms (|Y| 28.8), hide servo, cable and board
FIN = [[43, 40.1], [79, 40.1], [79, 44.0, 3], [73, 48.6, 6], [65, 53.2, 4], [47, 53.2, 5], [43, 49]]
fins = [xz(FIN, s * 27.0, s * 28.2) for s in (1, -1)] + [box(43.0, 46.0, s * 24.0, s * 28.2, 40.1, 45.0) for s in (1, -1)]
chamber = [box(18, 43, -19, -17.8, 40.2, 51.4), box(18, 43, 9.5, 10.7, 40.2, 51.4), box(18, 19.2, -19, 10.7, 40.2, 51.4), box(41.8, 44.0, -19, 10.7, 40.2, 51.4)]
chamber += [zcyl(21, -15.8, 40.2, 46.8, 2.4), box(44.0, 45.2, -16, -7, 38.2, 42), box(41.8, 45.2, -16, -7, 40.2, 42)]
chamber += [box(43.5, 45.2, -16, -7, 37.7, 38.9)]
chamber += [zcyl(41.85, 8.78, 40.2, 51.4, 2.1)]
cov_sub2 = [USB_CUT, J12_WINDOW, box(44.0, 45.5, -6.0, 17.8, 40.2, 50.0), zcyl(41.85, 8.78, 38, 56, 0.9), zcyl(16.05, -8.95, 38, 56, 0.9)]
cov_sub2 += [zcyl(21, -15.8, 39, 45.5, 0.85), box(41.0, 44.0, -16.1, -6.9, 38.9, 40.2)]
cov_sub2 += [box(23, 39, y - 0.8, y + 0.8, 50, 55) for y in (-10, -7, -4, -1, 2)]                       # grille
for s in (1, -1):
    cov_sub2 += [ycyl(16.2, 41.5, s * 23, s * 36, 1.15), ycyl(16.2, 41.5, s * 25.4, s * 36, 2.1),
                 box(LP[0] - 4.7, LP[0] + 4.7, s * 23.6, s * 33, 37, LP[1]), ycyl(LP[0], LP[1], s * 23.6, s * 33, 4.7),
                 box(45.0, 54.8, s * 23.9, s * 26.9, 37, 41.6), box(13.8, 18.7, s * 20.0, s * 24.12, 37, 44.7)]
cov_sub2 += [box(59.0, 62, s * 23.5, s * 26.95, 37, 47) for s in (1, -1)]
cov_sub2 += [box(45.5, 62, -24.0, 24.0, 37, 70)]                                    # open front: neck
cov_sub2 += [box(42.0, 58.0, 23.0, 26.95, 45.0, 60)]                               # camera cable leaves the cover here
cov_sub2 += [path(SPK[1:-1], 1.3)]
printed("rear_cover", [cov_out] + cov_fend_o + [box(45.0, 60.4, s * 24, s * 28.2, 38, 42.8) for s in (1, -1)] + fins,
        [cov_in] + cov_fend_i, color=(105, 108, 116))
P[-1]["add_after"] = chamber + [box(2.0, 3.6, s * 12.5, s * 16.0, z0, z1) for s in (1, -1) for z0, z1 in ((36.05, 38.2), (37.9, 40))] \
    + [ycyl(16.2, 41.5, s * 24.2, s * 30.4, 3.4) for s in (1, -1)]
P[-1]["sub_after"] = cov_sub2
printed("speaker_lid", [box(18, 43.95, -19, 10.7, 38.9, 40.15)],
        [zcyl(21, -15.8, 38, 41, 1.15), zcyl(41.85, 8.78, 38, 41, 0.9)], color=(140, 140, 150))

# ---------------------------------------------------------------- head (tilt 0)
def head_outline(d):     # side view; d = inward offset
    return [[HR + d, HB + d, max(14 - d, 0.5)], [HF - d, HB + d, max(4.5 - d, 0.5)], [HF - d, HT - d, max(6 - d, 0.5)], [HR + d, HT - d, 12 - d]]
def head_section(d):
    return [[25.5 - d, HB + d, 6 - d], [25.5 - d, HT - d, 10 - d], [-25.5 + d, HT - d, 10 - d], [-25.5 + d, HB + d, 6 - d]]
def hsolid(d, x0, x1): return isect(xz(head_outline(d), -30, 30), yz(head_section(d), x0, x1))
neck_open = [box(HR - 6, HS + 1, -21.85, 22.8, 38, HB + 3.6), box(HR - 6, HR + 10.5, -21.85, 21.25, 38, 58.5),
             box(HR - 6, HR + 10.5, -21.85, 6.0, 58, 62.6), box(HR - 6, HR + 2.9, -18.0, 6.0, 62, 67),
             box(HR - 6, HR + 5.6, 2.0, 24.0, 46, 62.6),
             box(HR - 6, HR + 5.2, 21.0, 23.5, 38, 60), ycyl(HP[0], HP[1], -22.4, -21.8, 3.0)]
lugs = []
for s, y0, y1 in ((-1, -23.6, -21.85), (1, 22.8, 25.5)):
    lugs += [ycyl(HP[0], HP[1], y0, y1, 4.6), box(HP[0] - 4.6, HP[0] + 4.6, y0, y1, HP[1], HB + 13)]
pz = AZ - 3.2
pocket = [box(HR + 2.9, HR + 9.5, -10.7, -9.5, pz + 1.2, AZ + 13.6),
          box(HR + 2.9, HR + 9.5, 9.5, 10.7, pz + 1.2, AZ + 13.6),
          box(HR + 2.9, HR + 9.5, -10.7, 10.7, AZ + 12.4, AZ + 13.6), box(HR + 2.9, HR + 9.5, -10.7, 10.7, pz, pz + 1.2)]
# the front wall of the air pocket is a glued lid, or the sensor could never get in
AHT_LID = [box(HR + 8.3, HR + 9.5, -9.4, 9.4, pz + 1.3, AZ + 12.3)]
JX, JZ = 71.5, 63.3                  # head join screws (axis along Y)
TZ0, TZ1 = 60.8, 66.8
join_pads = [box(68.5, HS, s * 23.0, s * 23.6, TZ0 - 0.3, TZ1 + 0.3) for s in (1, -1)]
join_cuts = [ycyl(JX, JZ, s * 18, s * 28, 1.15) for s in (1, -1)] + [ycyl(JX, JZ, s * 24.2, s * 28, 2.1) for s in (1, -1)]
printed("head_rear", [hsolid(0, 40, HS)], [hsolid(2, HR + 2, 100)], group="head", color=(110, 113, 122))
P[-1]["add_after"] = lugs + pocket + join_pads
P[-1]["sub_after"] = neck_open + [box(HR + 8.2, HR + 9.6, -9.5, 9.5, pz + 1.2, AZ + 12.4),      # seat of the AHT20 lid
                                  box(HR - 2, HR + 3, -2, 2, AZ + 4, AZ + 6),             # AHT vent 4 x 2
                                  ycyl(HP[0], HP[1], 20, 28, 1.15), ycyl(HP[0], HP[1], 24.2, 28, 2.1),
                                  ycyl(HP[0], HP[1] + 7, -30, -20, 1.15), ycyl(HP[0], HP[1] + 10.8, -30, -20, 1.15),
                                  ycyl(HP[0], HP[1] + 7, -30, -23.1, 2.1), ycyl(HP[0], HP[1] + 10.8, -30, -23.1, 2.1)] + join_cuts
printed("aht_lid", AHT_LID, [xcyl(7, AZ + 3, HR + 7.5, HR + 10.5, 1.0)], group="head", color=(90, 92, 100))
face_sec = [[23.8, HB + 2.0, 4.5], [23.8, HT - 2.5, 8], [-23.8, HT - 2.5, 8], [-23.8, HB + 2.0, 4.5]]
def window_taper(x0, x1, y, z, hy0, hz0, grow):
    """rectangular window that opens outwards from x0 to x1"""
    return isect(xz([[x0, z - hz0], [x1, z - hz0 - grow], [x1, z + hz0 + grow], [x0, z + hz0]], -40, 40),
                 xy([[x0, y - hy0], [x1, y - hy0 - grow], [x1, y + hy0 + grow], [x0, y + hy0]], 0, 100))
front_sub = [hsolid(2, HF - 18, HF - 3.2), isect(ycyl(HP[0], HP[1], -20.8, 20.8, SR0 - 0.05), box(60, 90, -21, 21, 20, HB + 1.6)),
             isect(ycyl(HP[0], HP[1], -20.8, 20.8, SR0 - 0.05), box(60, HF - 3.2, -21, 21, 20, HB + 6.0)),     # the static collar swings in here
             yz(face_sec, HF - 2, HF + 1), xcyl(CY, CZ, HF - 4, HF + 1, 3.65),
             xcyl(19.5, IZ, HF - 4, HF + 1, 3.2), box(HF - 4, HF + 1, -22.7, -16.3, IZ - 3.8, IZ + 3.7),
             box(HF - 4, HF - 1.9, -15.7, 15.7, LZ + 4.3, LZ + 23.8), box(HF - 6.0, HF - 2.7, CY - 4.3, CY + 4.3, CZ - 4.3, CZ + 4.3)]
printed("head_front", [hsolid(0, HS, HF + 1)], front_sub, group="head", color=(110, 113, 122))
join_tongue = [box(68.5, HS + 0.1, s * 19.0, s * 22.85, TZ0, TZ1) for s in (1, -1)] + \
              [box(HS, HS + 3.5, s * 19.0, s * 23.7, TZ0, TZ1) for s in (1, -1)]
# chin shroud: a curved wall around the head axis, hides the servo at head 0 and clears everything when tilting
shroud = [arc_band(HP[0], HP[1], SR0, SR1, -13, 7, -20.6, 20.6)] + \
         [box(HP[0] + SR0 - 0.3, HP[0] + SR1 - 0.2, s * 20.5, s * 21.6, 45.0, HB + 1.0) for s in (1, -1)]
P[-1]["add_after"] = join_tongue + shroud + \
                     [box(HF - 9.4, HF - 3.1, s * 15.65, s * 23.7, LZ + 24.8, LZ + 27.6) for s in (1, -1)] + \
                     [box(HF - 6.0, HF - 4.6, s * 13.6, s * 15.8, LZ + 24.8, LZ + 27.6) for s in (1, -1)]      # LCD guides and front lips
P[-1]["sub_after"] = [ycyl(JX, JZ, s * 18, s * 23, 0.85) for s in (1, -1)] + \
                     [box(HS - 1, HF - 6.3, -20.8, 20.8, 38, 53.05),        # floor open for the ears and cable
                      box(HS - 1, HF - 4.6, CY - 7.0, CY + 7.0, 46.5, 50.2)]
printed("face_plate", [yz(face_sec, HF - 2, HF)],
        [xcyl(CY, CZ, HF - 3, HF + 1, 3.65), dict(cone=[[HF - 2.1, 19.5, IZ], [HF + 0.1, 19.5, IZ], 3.0, 4.1]),
         window_taper(HF - 2.1, HF + 0.1, -19.4, IZ - 0.05, 3.15, 3.5, 0.45),
         box(HF - 3, HF + 1, -13.0, 13.0, LZ + 6.0, LZ + 22.0)], group="head", color=(15, 15, 18))
printed("ear_cap_left", [ycyl(68.0, 59.0, 25.55, 26.5, 7.9)], group="head", color=(200, 200, 205))
printed("ear_cap_right", [ycyl(68.0, 59.0, -26.5, -25.55, 7.9)], group="head", color=(200, 200, 205))

# ---------------------------------------------------------------- lift (modelled at arm angle 0)
arm = []
for s in (1, -1):
    arm += [ycyl(LP[0], LP[1], s * ARM0, s * ARM1, 4.8), box(LP[0], LP[0] + R_ARM, s * ARM0, s * ARM1, LP[1] - 2.6, LP[1] + 2.6)]
arm.append(ycyl(LP[0] + R_ARM, LP[1], -ARM1, ARM1, 2.6))
printed("lift_fork", arm, [ycyl(LP[0], LP[1], 26, 34, 2.7), ycyl(LP[0], LP[1], -26, -31.2, 2.7), ycyl(LP[0], LP[1], -31.2, -34, 1.15),
                           ycyl(LP[0], LP[1], 31.8, 34, 2.1), ycyl(LP[0], LP[1], -32.6, -34, 2.1)], group="lift", color=(55, 57, 64))
P[-1]["add_after"] = [box(LP[0] - 1.7, LP[0] + 1.7, ARM0, 31.8, LP[1] + 2.2, LP[1] + 2.75)]   # D flat of the left hub
# crank: inside the left wall, stub goes through the chassis boss into the arm
a0 = math.radians(CRANK_OFFSET)
tip = (LP[0] + R_CR * math.cos(a0), LP[1] + R_CR * math.sin(a0))
def link(p, q, w, y0, y1):
    dx, dz = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dz); ox, oz = -dz / n * w / 2, dx / n * w / 2
    return xz([[p[0] + ox, p[1] + oz], [q[0] + ox, q[1] + oz], [q[0] - ox, q[1] - oz], [p[0] - ox, p[1] - oz]], y0, y1)
printed("lift_crank", [link(LP, tip, 3.6, 18.9, 20.6), ycyl(tip[0], tip[1], 18.9, 20.6, 1.8), ycyl(LP[0], LP[1], 18.9, 23.0, 4.0),
                       ycyl(LP[0], LP[1], 23.0, 31.6, 2.55)],
        [ycyl(tip[0], tip[1], 17, 23, 0.55), ycyl(LP[0], LP[1], 25, 33, 0.85), box(LP[0] - 3, LP[0] + 3, 28.5, 32, LP[1] + 2.1, LP[1] + 3)], group="lift", color=(220, 150, 40))
bought("lift_horn", [ycyl(LS[0], LS[1], 18.9, 20.7, 3.6), link(LS, (LS[0] + R_CR * math.cos(a0), LS[1] + R_CR * math.sin(a0)), 4.0, 18.9, 20.6),
                     ycyl(LS[0] + R_CR * math.cos(a0), LS[1] + R_CR * math.sin(a0), 18.9, 20.6, 2.0)], 0.5, group="pushrod",
       color=(240, 240, 240), holds=["lift_servo"])

# ---------------------------------------------------------------- screws (tip direction, length under head)
S = []
def screw(n, seat, d, L, size="M2", into=(), thread=None, group="fixed"):
    S.append(dict(name=n, size=size, type="pan head machine screw" if size == "M1.6" else "pan head self-tapping", seat=list(seat), dir=list(d),
                  length=L, into=list(into), thread=thread or into[0], group=group))
for dx in (-4.5, 4.5):
    screw(f"motor_fl_{'a' if dx < 0 else 'b'}", (XF + dx, 22.4, ZA), (0, -1, 0), 3, "M1.6", ["motor_front_left", "chassis"])
    screw(f"motor_rr_{'a' if dx < 0 else 'b'}", (XR + dx, -22.4, ZA), (0, 1, 0), 3, "M1.6", ["motor_rear_right", "chassis"])
screw("idler_front_right", (XF, -30.0, ZA), (0, 1, 0), 12, "M2", ["chassis", "wheel_front_right"])
screw("idler_rear_left", (XR, 30.0, ZA), (0, -1, 0), 12, "M2", ["chassis", "wheel_rear_left"])
for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1)):
    screw(f"tray_{int(x)}_{'L' if s > 0 else 'R'}", (x, s * TS, 21.6), (0, 0, -1), 5, "M2", ["chassis", "battery_tray"])
screw("board_yoke_right", (68.39, -16.98, 38.6), (0, 0, -1), 12, "M2", ["battery_tray", "neck_yoke", "main_board"])
screw("board_yoke_left", (68.51, 16.79, 38.6), (0, 0, -1), 12, "M2", ["chassis", "neck_yoke", "main_board"])
for x in (HX0 - 2.65, HX0 + 25.15):
    screw(f"servo_ear_{int(x)}", (x, -13.3, HP[1]), (0, 1, 0), 6, "M2", ["neck_yoke", "head_servo"])
screw("horn_a", (HP[0], -23.1, HP[1] + 7), (0, 1, 0), 4, "M2", ["head_horn", "head_rear"], group="head")
screw("horn_b", (HP[0], -23.1, HP[1] + 10.8), (0, 1, 0), 4, "M2", ["head_horn", "head_rear"], group="head")
screw("head_pivot_left", (HP[0], 24.2, HP[1]), (0, -1, 0), 5, "M2", ["neck_yoke", "head_rear"], group="head")
for s in (1, -1):
    screw(f"head_join_{'L' if s > 0 else 'R'}", (JX, s * 24.2, JZ), (0, -s, 0), 5, "M2", ["head_front", "head_rear"], group="head")
screw("speaker_lid", (21, -15.8, 38.9), (0, 0, 1), 5, "M2", ["rear_cover", "speaker_lid"])
for s in (1, -1):
    screw(f"cover_{'L' if s > 0 else 'R'}", (16.2, s * 25.4, 41.5), (0, -s, 0), 5, "M2", ["chassis", "rear_cover"])
screw("deck_L", (DKX, DKY, 39.0), (0, 0, -1), 5, "M2", ["chassis", "neck_deck"])
screw("arm_left", (LP[0], 31.8, LP[1]), (0, -1, 0), 5, "M2", ["lift_crank", "lift_fork"], group="lift")
screw("arm_right", (LP[0], -32.6, LP[1]), (0, 1, 0), 6, "M2", ["chassis", "lift_fork"], group="lift")

# ---------------------------------------------------------------- assembly order (checked: sweeps and driver access)
# move: parts travel together along the offsets (relative to the seated position) down to [0,0,0].
# "into": the move happens on a loose sub-assembly; only these parts are obstacles and nothing is added to the robot yet.
A = []
def step(title, *moves, screws=()): A.append(dict(title=title, moves=list(moves), screws=list(screws)))
def mv(parts, *offs, into=None, flexible=False, tilt_about=None):
    """offs: [dx,dy,dz(,nose-up deg about the axis along Y through tilt_about [x,z])], ending seated"""
    return dict(parts=parts.split(), path=[list(o) + [0] * (4 - len(o)) for o in offs] + [[0, 0, 0, 0]],
                into=into.split() if into else None, flexible=flexible, tilt_about=tilt_about)
step("Chassis: magnets, dock screws from below",
     mv("chassis"), mv("magnet_left magnet_right", (8, 0, 45), (8, 0, 0)), mv("dock_screw_left dock_screw_right", (0, 0, -12)))
step("Motors: lower each one pulled 10.05 to the middle, slide out to its wall, screw from outside",
     mv("motor_front_left", (0, -10.05, 45), (0, -10.05, 0)), mv("motor_rear_right", (0, 10.05, 45), (0, 10.05, 0)),
     screws=["motor_fl_a", "motor_fl_b", "motor_rr_a", "motor_rr_b"])
step("Cliff sensors from below; lift servo with horn and switch from above",
     mv("cliff_front_left cliff_front_right cliff_rear_left cliff_rear_right", (0, 0, -14)),
     mv("lift_servo lift_horn", (0, 0, 45)), mv("slide_switch", (0, 0, 45)))
step("Battery tray (with the right board post) lowered 1.2 forward, slid back 6 above its seat, 4 screws",
     mv("battery_tray", (1.2, 0, 45), (1.2, 0, 6), (0, 0, 6)), screws=["tray_37_L", "tray_62_L", "tray_34_R", "tray_61_R"])
step("Mic tube, audio module, ToF, battery with thermistor",
     mv("mic_gasket", (-6, 0, 40), (-6, 0, 0)), mv("audio", (0, 0, 40)), mv("tof", (0, 0, 40)),
     mv("battery thermistor", (0, 0, 40)))
step("Board with J2, J3, J4, J5 already plugged: lower it nose up 5 deg and 1.5 forward, slide the tongues in, lay the nose down",
     mv("main_board plug_J2_tof plug_J3_cliff_left plug_J4_cliff_right plug_J5_head", (1.5, 0, 40, 5), (1.5, 0, 0, 5), (0, 0, 0, 5), tilt_about=[13.0, 33.8]))
step("Lift crank into the left boss (before the neck deck), hook the wire",
     mv("lift_crank", (0, -7, 30), (0, -7, 0)))
step("Neck deck, then neck yoke, two M2x10 through yoke and board",
     mv("neck_deck", (0, 0, 40)), mv("neck_yoke", (0, 0, 40)), screws=["board_yoke_right", "board_yoke_left", "deck_L"])
step("Head servo lowered from above, two screws, horn", mv("head_servo", (0, 0, 40)), mv("head_horn", (0, -8, 0)),
     screws=["servo_ear_%d" % int(HX0 - 2.65), "servo_ear_%d" % int(HX0 + 25.15)])
step("Head halves on the bench: AHT20; face plate, camera, LCD, IR parts",
     mv("aht20", (16, 0, 0), into="head_rear"), mv("aht_lid", (16, 0, 0), into="head_rear aht20"), mv("face_plate", (10, 0, 0), into="head_front"),
     mv("lcd lcd_plug", (-30, 0, 0), into="head_front face_plate"), mv("camera", (-22, 0, 0), into="head_front face_plate"),
     mv("ir_led ir_rx", (-25, 0, 0), into="head_front face_plate"))
step("Rear half down onto the yoke: 2 horn screws, pivot screw", mv("head_rear aht20 aht_lid", (0, 0, 40)),
     screws=["horn_a", "horn_b", "head_pivot_left"])
step("Front half from the front, two side screws, ear caps",
     mv("head_front face_plate lcd lcd_plug camera ir_led ir_rx", (30, 0, 0)), screws=["head_join_L", "head_join_R"])
step("Ear caps (glue)", mv("ear_cap_left", (0, 8, 0)), mv("ear_cap_right", (0, -8, 0)))
step("Speaker and lid into the rear cover, 1 screw",
     mv("speaker", (0, 0, -25), into="rear_cover"), mv("speaker_lid", (-1.3, 0, -25), (-1.3, 0, 0), into="rear_cover speaker"))
A[-1]["bench_screws"] = dict(speaker_lid=["rear_cover", "speaker", "speaker_lid"])
A[-1]["screws"] = ["speaker_lid"]
step("Plug J8 and J21 (cover off), test; rear cover straight down, two side screws",
     mv("plug_J8_lcd", (0, 0, 15)), mv("rear_cover speaker speaker_lid", (0, 0, 45)), screws=["cover_L", "cover_R"])
step("J12 battery plug through the right side window (and out the same way)", mv("plug_J12_battery", (0, -14, 0)))
step("Wheels, lift fork (spread the arms over the two journals), tracks",
     mv("wheel_front_left", (0, 12, 0)), mv("wheel_front_right", (0, -12, 0)), mv("wheel_rear_left", (0, 12, 0)), mv("wheel_rear_right", (0, -12, 0)),
     mv("lift_fork", flexible=True), mv("track_left track_right", flexible=True),
     screws=["idler_front_right", "idler_rear_left", "arm_left", "arm_right"])

# ---------------------------------------------------------------- keep-outs
K = []
def keep(n, prim, rule, ignore=(), poses="all", heads=None, only=None):
    K.append(dict(name=n, prim=prim, rule=rule, ignore=list(ignore), poses=poses, heads=heads, only=only))
keep("antenna_zone_metal", box(0, 13, -32, 32, 0, 84), "no metal/wire/battery; plastic only (dock screws, magnets, dock leads stay low)",
     ignore=["magnet", "main_board", "track_"])
keep("antenna_air", box(2.0, 7.0, -6.2, 11.8, 33.0, 40.0), "5 mm of air behind the module end", ignore=["main_board"])
keep("usb_plug_body", box(29.4, 41.9, -60, -19.6, 32.7, 39.7), "12.5 x 7 overmould straight in from the right")
def pyr(apex, d, pitch, half_h, half_v, length):
    return dict(pyramid=dict(apex=apex, yaw=d, pitch=pitch, half_h=half_h, half_v=half_v, length=length))
keep("tof_view", pyr([84.6, 0, 28.0], 0, 4.0, 22.5, 22.5, 100), "45x45 deg, 4 deg up; arm low, every head angle", ignore=["tof", "floor"], poses="low_head_static")
keep("camera_view", dict(cone=[[HF + 0.2, CY, CZ], [HF + 80.2, CY, CZ], 0.3, 61.7]), "75 deg full, arm low, head 0 and up", ignore=["camera"], poses="low_head_frame", heads=[0.0, 45.0])
keep("ir_emit_view", dict(cone=[[HF - 0.95, 19.5, IZ], [HF + 80.0, 19.5, IZ], 2.9, 40.6]), "50 deg full, arm low, head 0 and up", ignore=["ir_led"], poses="low_head_frame", heads=[0.0, 45.0])
keep("ir_rx_view", dict(cone=[[HF - 0.55, -19.5, IZ], [HF + 60.0, -19.5, IZ], 1.5, 62.0]), "90 deg full, arm low, head 0 and up", ignore=["ir_rx"], poses="low_head_frame", heads=[0.0, 45.0])
for n, x, y in (("fl", 82.3, 15), ("fr", 82.3, -15), ("rl", 16, 15), ("rr", 16, -15)):
    keep(f"cliff_view_{n}", dict(cone=[[x, y, 3.99], [x, y, 0.0], 2.0, 4.3]), "60 deg full to the floor", ignore=["cliff"])
keep("boot_pin_path", zcyl(41.85, 8.78, 37.3, 60, 0.6), "paper clip to BOOT, head level", ignore=["main_board"], poses="h0_low")
keep("reset_pin_path", zcyl(16.05, -8.95, 37.3, 60, 0.6), "paper clip to RESET, head level", ignore=["main_board"], poses="h0_low")

layout = dict(
    meta=dict(units="mm", frame="robot: X forward from outer rear wall, Y left, Z up from floor",
              groups=["fixed", "head", "lift", "wheel", "pushrod"],
              pose_rules="solids are modelled at head 0 and arm angle 0. group head: rotate by head angle about joints.head.axis_point; lift: by arm angle about joints.lift.axis_point; lift_horn: by arm angle about linkage.horn_pivot; pushrod: built from linkage; camera_cable points with head_frame=1 rotate with the head; positive = nose/arm up. kind volume = reserved space, not a part",
              prims="box[x0,x1,y0,y1,z0,z1] (rot: deg about axis through point, right hand) | cyl[p0,p1,r] | cone[p0,p1,r0,r1] | "
                    "path[[pts],r] | prism{plane,pts[u,v,fillet_r],frm,to} | isect[prims] | ribbon{width,t,fold,pts[x,y,z,head_frame]} (width along X before segment fold, then square to the heading)",
              build="solid = union(add) - union(sub) + union(add_after) - union(sub_after)"),
    board=dict(file=STEP, z_battery_face=BZ0, z_upper_face=BZ1, x_offset=13, y_offset=-19.5),
    joints=dict(
        head=dict(axis_point=[HP[0], 0, HP[1]], axis="Y", limits_deg=[-22, 45], positive="face up",
                  drive="SG90 direct: horn on -Y side, plain M2 pivot on +Y side; servo travel used 67 of 180 deg"),
        lift=dict(axis_point=[LP[0], 0, LP[1]], axis="Y", arm_angle_deg=LIFT, arm_radius=R_ARM,
                  linkage=dict(type="parallelogram, 1.0 mm steel wire Z-bent", horn_pivot=[LS[0], LS[1]], crank_pivot=list(LP),
                               horn_length=R_CR, crank_length=R_CR, crank_angle_minus_arm_angle_deg=CRANK_OFFSET,
                               rod_plane_y=21.2, rod_dia=1.0, rod_end_axis="Y", rod_length=round(math.hypot(LP[0] - LS[0], LP[1] - LS[1]), 3))),
        wheels=dict(front_axle=[XF, ZA], rear_axle=[XR, ZA], wheelbase=XF - XR, tread_radius=RW, sprocket_radius=12.5,
                    track_y_abs=[TY0, TY1], d_bore="3.1 with flat 1.05 from the axis, flat up as modelled", driven=["front_left", "rear_right"], idle=["front_right", "rear_left"])),
    poses=dict(head_deg=HEAD, lift=LIFT),
    parts=P, screws=S, keepouts=K, assembly=A,
    screw_dims={"M2": dict(shank_r=0.98, head_r=1.9, head_h=1.3, pilot_d=1.7, clearance_d=2.3),
                "M1.6": dict(shank_r=0.78, head_r=1.5, head_h=1.0, clearance_d=1.8)},
    interfaces=dict(
        exceptions_note="see check_output.txt for measured wall exceptions",
        print_parts=["aht_lid", "chassis", "battery_tray", "rear_cover", "speaker_lid", "neck_deck", "neck_yoke", "head_rear", "head_front",
                     "face_plate", "ear_cap_left", "ear_cap_right", "lift_fork", "lift_crank",
                     "wheel_front_left (driven, D bore)", "wheel_rear_right (driven, D bore)", "wheel_front_right (idler)", "wheel_rear_left (idler)",
                     "track_left (TPU)", "track_right (TPU)"],
        split_planes=["chassis/rear_cover: Z=38 for X 0..61", "chassis top Z=40 for X 61..87 (front bay, open under the head)",
                      "head_rear/head_front: X=%g (tongues inside the side walls, 2 screws along Y under the ear caps)" % HS, "speaker_lid: Z 38.9..40.15 under X 18..43, Y -19..10.7, lip at its front edge, 1 screw",
                      "neck_deck: Z 38.3..40.2, X 49..85, held by 1 screw (left) and a tab of the neck_yoke (right); carries the curved neck collar r 9.15..10.4 about the head axis"],
        tongues_and_hooks=["board rear tongues: chassis, X 12.9..14.2, |Y| 13.1..19.1, lips Z 31.8..32.95 and 34.65..35.8",
                           "rear_cover: two rear locating lips X 2..3.6, |Y| 12.5..16, Z 36.05..40, seated on the two chassis ledges Z 33.6..36.0",
                           "battery: tray end stop X 14..15.2 and 64.1..65.2", "lift servo: floor cradle, clamped by battery_tray",
                           "slide switch: floor pocket X 41.8..54.9, held down by two legs of battery_tray"],
        windows=dict(tof="front wall X 85..87, Y -4..4, Z 25.0..31.6", mic="front wall dia 4.7 at Y 17 Z 24.4, gasket tube to module",
                     camera="face plate dia 7.6 at Y %g Z %g" % (CY, CZ), ir_tx="face plate dia 6 at Y 19.5 Z %g" % IZ,
                     ir_rx="face plate 6.2 x 6.7 at Y -19.5 Z %g" % (IZ - 0.05), lcd="face plate opening Y +-13, Z LZ+6..LZ+22 (26 x 16, active area 24.9 x 14.9)",
                     aht_vent="head_rear rear wall 4 x 2 at Y 0 Z %g" % (AZ + 5), speaker_grille="rear_cover top: 5 slots 16 x 1.6 at X 23..39, Y -6..6",
                     usb="right wall X 28.9..42.4, Z 32.2..40.2", j12="right wall X 46..54.9, Z 34.2..40.6", switch="floor slot X 44.6..51.0, Y -16.4..-12.7", boot="dia 1.8 at X 41.85 Y 8.78",
                     reset="dia 1.8 at X 16.05 Y -8.95"),
        hull=dict(
            body_side_profile_XZ_r=side_out, body_front_section_YZ_half=[[23.4, 6], [23.4, 29.25], [26, 31.85], [26, 52.5]],
            body_plan_XY_r=PLAN_OUT, fender_chassis_section_YZ=CH_FEND_OUT, fender_cover_section_YZ_r=COV_FEND_OUT, fender_plan_XY_r=FEND_PLAN_OUT,
            rear_cover_side_XZ_r=cover_side(0, 52.5, 0.0, 61.0, 38.0), rear_cover_section="+-26, top edge radius 8",
            shoulder_bulge="X 45..54.8, |Y| 26..28.2, Z 34..42.8, both sides", neck_collar_walls=dict(side_XZ_r=FIN, abs_y=[27.0, 28.2]),
            neck_collar=dict(static_radius=[DR0, DR1], static_deg=[-30, -14], chin_shroud_radius=[SR0, SR1], chin_shroud_deg=[-13, 4]),
            head_side_XZ_r=head_outline(0), head_section_YZ_r=head_section(0), face_plate_YZ_r=face_sec,
            silhouette="rounded nose Z40 - round head 51 W x 37 H x 28 D between two neck walls - fender shoulders - rear deck sloping down - tracks outside - U arm"),
    track=dict(tread=TREAD, tread_radius=RW, inner_radius=12.5, rib="centre rib on the track runs in a wheel groove"),
        bosses=dict(
            board_posts="dia 4.9 up to Z 33 under the board holes: left (68.51,16.79) on the chassis, right (68.39,-16.98) on the battery tray, pilot 1.7",
            battery_tray="chassis side bosses 5 wide, |Y| 17.8..21.6, Z 16.5..20.4 at X 37 and 62 (left), 34.5 and 61 (right), pilot 1.7 down",
            idler_axles="chassis inner boss dia 6.4, |Y| 19..21.6, at (73,14.5) right and (25,14.5) left, pilot 1.7",
            rear_cover="chassis bosses X 14..18.5, |Y| 20.2..24.1, Z 32..44.5, pilot 1.7 along Y at (16.2, Z 41.5)",
            neck_deck="chassis bosses X 82..85.1, |Y| 17.8..24.1, Z 32..38.2, pilot 1.7 down at (83.3, +-21)",
            lift_bearings="chassis shoulder boss |Y| 26..28.2 round (56,43): left bore dia 5.4, right stub dia 5.0 to |Y| 31.8",
            head_join="head_front tongues |Y| 19..22.85, Z %g..%g inside the rear half, pilot 1.7 along Y at (X %g, Z %g)" % (TZ0, TZ1, JX, JZ),
            head_pivot="neck_yoke post Y 18.6..20.75 at the head axis, pilot 1.7; head_rear lug Y 21.3..23.6",
            speaker_lid="rear_cover pillar at (21,-15.8), pilot 1.7 up",
            magnets="chassis rear wall boss dia 7.6, X 1.9..3.8, at (|Y| 15, Z %g), pocket dia 5.2 from X 0.7" % MZ),
        wire_holes="speaker leads dia 2.6 through the chamber front wall near (42.4, 2, 44), seal with glue; AHT20 leads dia 2 at (Y 7, Z %g) through the pocket wall; dock leads dia 1.4 through the floor at (13.6, +-5.5)" % (AZ + 3),
        walls="outer 2.0, structure 1.2 or more; measured exceptions are listed by check_layout.py"))
(HERE / "layout.json").write_text(json.dumps(layout, indent=1))
print("layout.json", len(P), "parts", len(S), "screws", len(K), "keepouts")
