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
HF = 87.0                             # head front face X (limited by the 75 mm camera cable)
HR = HP[0] - 10.0                     # head rear face X
HS = HP[0] + 8.0                        # head front/rear split X
HB, HT = HP[1] + 1.0, HP[1] + 37.5    # head bottom / top
LP = (56.0, 43.0)                     # lift pivot
LS = (53.0, 14.0)                     # lift servo shaft
R_CR, R_ARM = 8.0, 66.0
ARM0, ARM1 = 28.8, 32.8               # lift arm |Y|
LIFT = dict(low=-26.0, mid=-2.5, high=20.0)
HEAD = [-22.0, 0.0, 45.0]
CRANK_OFFSET = 176.6                  # crank angle = arm angle + this (rod square to crank at mid)

# ---------------------------------------------------------------- electronics
part("main_board", "board", "fixed", [dict(step=STEP, transform="X=x+13, Y=-y-19.5, Z=34.6-z (turned 180 deg about X)")],
     mass=16.0, color=(20, 130, 60), note="real board 1.6 thick: Z 33.0..34.6")
bought("battery", [box(14, 64, -17, 17, 21.6, 27.6)], 24.0, color=(60, 70, 160))
part("battery_swell", "volume", "fixed", [box(14, 64, -17, 17, 27.6, 28.6)], color=(150, 150, 220), note="1 mm swelling room, then 0.4 insulator sheet")
bought("thermistor", [xcyl(-2, 25, 64.1, 67.0, 1.5)], 0.1)
# motors: face on the chassis wall inner face |Y|=21.4, shaft outwards
for nm, x, s in (("motor_front_left", XF, 1), ("motor_rear_right", XR, -1)):
    bought(nm, [box(x - 6, x + 6, s * 21.4, s * (21.4 - 24.0), ZA - 5, ZA + 5),
                box(x - 8.65, x + 8.65, s * (21.4 - 24.0), s * (21.4 - 30.3), ZA - 5.25, ZA + 5.25),
                ycyl(x, ZA, s * 21.4, s * 31.4, 1.5)], 15.0, color=(190, 190, 195), holds=["wheel_"])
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
bought("audio", [box(74.4, 79.4, -7.6, 19.0, 21.0, 37.8)], 4.0, color=(160, 40, 120))
bought("mic_gasket", [dict(cyl=[[79.4, 17, 24.4], [85.0, 17, 24.4], 2.2])], 0.1, color=(30, 30, 30))
bought("speaker", [zcyl(31, 0, 46.2, 50.5, 10.0)], 4.0, color=(30, 30, 30))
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
CY, CZ = 10.0, HB + 6.2               # camera lens
LZ = HB + 5.7                         # LCD module board bottom
bought("lcd", [box(HF - 7.6, HF - 6.0, -15.5, 15.5, LZ, LZ + 28), box(HF - 6.0, HF - 3.1, -15.5, 15.5, LZ + 4.75, LZ + 23.25)], 7.0, group="head", color=(30, 160, 220))
bought("lcd_plug", [box(HF - 12.6, HF - 7.6, -10, 10, LZ + 21.8, LZ + 26.8)], 0.5, group="head", color=(230, 200, 40))
bought("camera", [box(HF - 5.8, HF - 2.8, CY - 4, CY + 4, CZ - 4, CZ + 4), xcyl(CY, CZ, HF - 2.8, HF, 3.5)], 2.0, group="head", color=(20, 20, 20))
IZ = LZ + 20.8
bought("ir_led", [xcyl(19.5, IZ, HF - 10.7, HF - 2.0, 2.9)], 0.4, um=False, group="head", color=(150, 80, 220))
bought("ir_rx", [box(HF - 7.1, HF - 2.0, -22.55, -16.45, IZ - 3.6, IZ + 3.5)], 0.5, um=False, group="head", color=(60, 30, 30))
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
wire("w_lcd_neck", [path([(49, 14, 41.6), (52, 15, 45), (HP[0], 15.2, HP[1] + 1.5)], 1.7)], mass=0.8)
wire("w_head_sensors", [path([(64.3, -21, 36.3), (73, -20, 37.3), (73, 11, 37.3), (72, 15, 40.5), (HP[0], 15.4, HP[1] - 0.5)], 0.95)], mass=0.6)
wire("w_motor_left", [path([(73, -10.2, 15), (66.2, -7, 18), (65.6, 8, 22), (65.6, 19.9, 25.6), (42, 19.8, 26.5), (39, 20.6, 33), (39, 20.4, 36.0), (39, 18.4, 36.0)], 1.0)])
wire("w_motor_right", [path([(26, 9.6, 15), (33, 7, 16), (34.8, -9, 17), (34.8, -12, 18), (39, -14, 19), (39, -19.8, 19), (41, -20.3, 25), (43, -20.4, 30), (43, -20.6, 33), (43, -20.3, 36.2), (43, -8.3, 36.2)], 1.0)])
wire("w_battery", [path([(64.9, -8, 24.6), (64.9, -20.2, 25.3), (58, -20.2, 28), (56, -20.3, 30.5), (55, -23.8, 33), (53, -25.4, 37.2), (50.6, -25.6, 37.6), (50.6, -24.6, 37.6)], 0.9)], mass=1.0)
wire("w_thermistor", [path([(65.5, -2, 26.2), (65.5, 2, 29.0), (62, 10, 29.2), (42, 12, 29.5), (37, 16.1, 32.8)], 0.5)])
wire("w_switch", [path([(48, -14.6, 19.3), (50, -19, 20), (54, -20.4, 24.5), (63, -20.4, 24.6), (65.1, -20.2, 25), (65.1, -14, 26), (67, -12.8, 29), (67, -11.5, 33.0)], 0.8)], mass=0.6)
wire("w_cliff_front_left", [path([(82, 14, 11), (82, 14, 20.35), (66, 14, 20.35), (65.6, 19, 23.5), (62, 19.6, 24.4), (44, 19.4, 24.2), (34, 20.6, 28), (32, 20.7, 30), (29.4, 21.5, 31.0)], 0.6)])
wire("w_cliff_rear_left", [path([(16, 16, 11), (16, 20, 19), (22, 20.6, 23), (28, 20.6, 28), (29.4, 21.5, 30.8)], 0.7)])
wire("w_cliff_front_right", [path([(82, -14, 11), (82, -14, 20.35), (66, -14, 20.35), (65.6, -19, 23.5), (62, -19.8, 24.4), (40, -19.8, 24.0), (30, -20.6, 26.5), (28, -20.7, 30), (25.4, -21.5, 31.0)], 0.6)])
wire("w_cliff_rear_right", [path([(16, -16, 11), (16, -20, 21), (20, -20.6, 23), (24, -20.6, 28), (25.4, -21.5, 30.8)], 0.7)])
wire("w_tof", [path([(80.0, -15, 30.3), (72, -20.4, 30.4), (64, -20.4, 30.4), (58, -21, 31), (56.6, -22.6, 31.4), (52.6, -22.6, 31.3)], 0.85)])
wire("w_dock_left", [path([(13.6, 5.5, 5.8), (13.6, 6.5, 12.5), (13.8, 20.6, 12.5), (16, 20.6, 22), (34, 20.4, 25), (36.3, 20.4, 30), (36.5, 20.4, 36.0), (37, 13.4, 35.6)], 0.6)])
wire("w_dock_right", [path([(13.6, -5.5, 5.8), (13.6, -6.5, 12.5), (13.8, -20.6, 12.5), (16, -20.6, 21.5), (19, -20.6, 26), (19.8, -20.6, 36), (24, -14, 36.4), (39.3, 13.0, 36.4)], 0.6)])
wire("w_audio", [box(70.2, 74.4, -7.5, 13.0, 34.7, 37.4)], mass=1.0)
wire("w_speaker", [path([(75, 18.5, 37.0), (74, 19.5, 39), (71, 21.8, 37), (60, 22.4, 36.8), (46, 22.4, 37.2), (42.9, 19, 42), (40, 16, 43), (37, 8.5, 47.5)], 0.8)])
# head side of the two looms, from the pivot to each module (they turn with the head)
neck_end = (HP[0], 15.3, HP[1] + 0.5)
wire("w_lcd_head", [path([neck_end, (69, 15.5, 55), (70, 12, LZ + 22), (HF - 12.0, 9, LZ + 24)], 1.2)], mass=0.5, group="head")
wire("w_aht_head", [path([neck_end, (68.8, 14, 58), (68.8, 7, AZ + 3), (HR + 6.6, 7, AZ + 3)], 0.7)], mass=0.3, group="head")
wire("w_ir_led_head", [path([neck_end, (71, 18.5, 56), (73, 19.5, IZ - 5), (HF - 10.5, 19.5, IZ)], 0.6)], mass=0.3, group="head")
wire("w_ir_rx_head", [path([neck_end, (69, 13, 60), (70.5, -17, 64), (73, -19.5, IZ - 4), (HF - 7.0, -19.5, IZ - 2)], 0.6)], mass=0.3, group="head")

# flat camera cable: [x,y,z,head_frame]; leaves J21, turns back over the socket, 45 deg fold at segment "fold"
part("camera_cable", "ribbon", "fixed", [dict(ribbon=dict(width=12.5, t=0.3, fold=3, pts=[
    [24.45, 19.2, 35.6, 0], [24.45, 20.4, 36.4, 0], [24.45, 19.6, 37.6, 0], [24.45, 16.0, 38.6, 0], [31.0, 12.0, 38.65, 0],
    [43.5, 12.0, 38.6, 0], [44.6, 12.0, 43.1, 0], [HP[0], 12.0, HP[1] - 0.3, 0], [HF - 9.0, 10.6, HB + 2.6, 1], [HF - 5.8, CY, CZ - 3.4, 1]]))],
     mass=0.8, color=(230, 140, 30), length_limit=75.0, insertion=3.5, unmeasured=True)

# ---------------------------------------------------------------- drivetrain
for nm, x, s, drive in (("wheel_front_left", XF, 1, True), ("wheel_front_right", XF, -1, False),
                        ("wheel_rear_left", XR, 1, False), ("wheel_rear_right", XR, -1, True)):
    sub = [ycyl(x, ZA, s * 23.0, s * 36, 1.55 if drive else 1.15)] + ([] if drive else [ycyl(x, ZA, s * 30.0, s * 36, 2.2)])
    printed(nm, [ycyl(x, ZA, s * TY0, s * TY1, 12.45)], sub, group="wheel", color=(150, 152, 158), holds=["motor_"])
for nm, s in (("track_left", 1), ("track_right", -1)):
    def stadium(r):
        a = [[XF + r * math.sin(t), ZA + r * math.cos(t)] for t in [math.pi * i / 16 for i in range(17)]]
        b = [[XR - r * math.sin(t), ZA - r * math.cos(t)] for t in [math.pi * i / 16 for i in range(17)]]
        return a + b
    bought(nm, [xz(stadium(RW), s * TY0, s * TY1)], 6.0, um=True, group="wheel", color=(25, 25, 28))
    P[-1]["sub"] = [xz(stadium(12.5), s * 23, s * 36)]

# ---------------------------------------------------------------- chassis
SEC_OUT = sym([(23.4, 6), (23.4, 29.25), (26, 31.85), (26, 60)])
SEC_IN = sym([(21.4, 8), (21.4, 29.4), (24, 32), (24, 61)])
side_out = [[0, 10], [4, 6], [87, 6], [87, 40], [61, 40], [61, 38], [0, 38]]
shell = isect(xz(side_out, -40, 40), yz(SEC_OUT, -1, 90))
cavity = isect(xz([[2, 8], [85, 8], [85, 60], [2, 60]], -40, 40), yz(SEC_IN, 0, 90))

def j12_bulge(z0, z1): return [box(45.0, 60.4, s * 24, s * 28.2, z0, z1) for s in (1, -1)]
def usb_cut(): return box(28.9, 42.4, -19.9, -32, 32.2, 40.2)

ch_sub_first = [cavity]
ch_add = []
# relief pockets in the wall (1.2 left): plugs, pushrod
reliefs = [box(20, 35, 20, 22.5, 29.5, 33.6), box(20, 31, -22.5, -20, 29.5, 33.6), box(40, 58.5, 20, 22.2, 8, 40),
           box(47, 58.5, -23.6, -20, 29.5, 33.6), box(52, 60, -25.8, -20, 29.8, 38), box(60, 66, -23.8, -20, 29.8, 38),
           box(46, 56, -25.8, -20, 34, 38.1), box(56, 67, -24.2, -20, 34.2, 38)]
# inner structure added after the cavity
tongues = []
for s in (1, -1):
    tongues += [box(11.6, 12.9, s * 13.1, s * 21.6, 31.8, 35.8), box(12.9, 14.2, s * 13.1, s * 19.1, 31.8, 32.95),
                box(12.9, 14.2, s * 13.1, s * 19.1, 34.65, 35.8), box(11.6, 14.2, s * 19.6, s * 21.6, 28, 35.8)]
posts = []
for (px, py) in ((68.39, -16.98), (68.51, 16.79)):
    s = 1 if py > 0 else -1
    posts += [zcyl(px, py, 25.0, 33.0, 2.45), box(66.1, 70.8, s * 17.0, s * 21.6, 26.8, 29.4)]
tray_bosses = [box(x - 2.5, x + 2.5, s * 17.8, s * 21.6, 16.5, 20.4) for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1))]
idler_bosses = [ycyl(XF, ZA, -19.0, -21.6, 3.2), ycyl(XR, ZA, 19.0, 21.6, 3.2)]
cradle = [box(34.6, 36.0, -7.6, 9.8, 7.9, 14), box(59.2, 60.6, -7.6, 9.8, 7.9, 14), box(36, 59, -9.2, -7.8, 7.9, 14),
          box(63.9, 65.3, 9.2, 13.4, 7.9, 16)]
switch_pocket = [box(40.6, 41.8, -19.3, -9.8, 7.9, 12), box(54.9, 56.1, -19.3, -9.8, 7.9, 12)]
magnet_boss = [xcyl(s * 15, MZ, 1.9, 3.8, 3.8) for s in (1, -1)]
collars = []
for x, y in ((82.3, 15), (82.3, -15), (16, 15), (16, -15)):
    collars.append(box(x - 4.1, x + 4.1, y - 6.3, y + 6.3, 4.6, 8.0))
cover_boss = [box(14, 18.5, s * 20.2, s * 24.1, 38 - 6, 44.5) for s in (1, -1)]
lift_boss = []
for s in (1, -1):
    lift_boss += [box(LP[0] - 4.2, LP[0] + 4.2, s * 26.0, s * 28.2, 37.9, LP[1]), ycyl(LP[0], LP[1], s * 26.0, s * 28.2, 4.2)]
lift_boss.append(ycyl(LP[0], LP[1], -28.2, -31.8, 2.5))     # right arm journal stub
bay = [box(80.2, 85.1, s * 16.0, s * 21.6, 27.0, 29.9) for s in (1, -1)]            # ToF ear ledges
bay += [box(73.0, 74.2, -8.9, -7.75, 20, 36), box(73.0, 85.1, -9.1, -7.75, 19.8, 20.8), box(79.55, 80.0, -8.9, -7.75, 20, 36),
        box(73.0, 80.0, -9.1, -7.75, 19.8, 20.8), box(73.0, 80.0, -8.9, -7.75, 20, 21.0),
        box(73.0, 74.2, 19.15, 21.6, 19.8, 36), box(73, 85.1, 19.15, 21.6, 19.8, 20.8)]
deck_boss = [box(82.0, 85.1, s * 17.8, s * 24.1, 32.0, 38.2) for s in (1, -1)]

cuts = [usb_cut()]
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
cuts += [zcyl(68.39, -16.98, 24.5, 34, 0.85), zcyl(68.51, 16.79, 24.5, 34, 0.85)]
cuts += [zcyl(x, s * 19.3, 15.5, 21, 0.85) for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1))]
cuts += [ycyl(16.2, 41.5, s * 19, s * 25, 0.85) for s in (1, -1)]
cuts += [ycyl(LP[0], LP[1], 20, 29, 2.7), ycyl(LP[0], LP[1], -24, -32, 0.85)]
cuts += [zcyl(83.3, s * 21.0, 31, 39, 0.85) for s in (1, -1)]
cuts += [box(46.5, 57.5, -26, -30, 29, 31)]
# cover rear lip ledge and front tongue slots
ledges = [box(2.0, 3.6, y0, y1, 33.6, 36.0) for y0, y1 in ((12.5, 17.0), (-17.0, -12.5))]

printed("chassis", [shell] + j12_bulge(34, 38),
        ch_sub_first, color=(95, 98, 105))
P[-1]["add_after"] = tongues + posts + tray_bosses + idler_bosses + cradle + switch_pocket + magnet_boss + collars + cover_boss + lift_boss + bay + deck_boss + ledges
P[-1]["sub_after"] = reliefs + [box(45.0, 54.8, s * 23.9, s * 26.9, 34.2, 39) for s in (1, -1)] + cuts

# ---------------------------------------------------------------- small printed parts
printed("battery_tray", [box(12.8, 64.6, -17.6, 17.6, 20.4, 21.6)] + [box(x - 2.5, x + 2.5, s * 17.5, s * 21.2, 20.4, 21.6) for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1))]
        + [box(x0, x0 + 1.3, -17.6, -11.5, 14.45, 20.5) for x0 in (42.0, 53.4)] + [box(12.8, 13.95, -17.6, 17.6, 21.5, 23.6), box(64.05, 64.6, 8, 17.6, 21.5, 24)],
        [box(42.8, 53.8, -17.7, -11.0, 20, 22)] + [zcyl(x, s * 19.3, 20, 23, 1.15) for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1))],
        color=(170, 120, 60))
# neck yoke: stands on the two front board screws, holds the head servo and the left pivot
yoke_add = []
for (px, py) in ((68.39, -16.98), (68.51, 16.79)):
    yoke_add.append(zcyl(px, py, 34.65, 40.4, 2.45))
EX0, EX1 = HX0 - 4.85, HX0 + 27.35
yoke_add += [box(65.9, 71.0, -18.6, 18.6, 38.6, 40.4),                        # cross beam over the neck wires
             box(EX0, EX1, -10.75, -7.3, 38.6, 40.55),                          # keel under the servo
             box(EX0, EX0 + 4.75, -10.75, -7.3, 40.5, 49.5), box(EX1 - 4.75, EX1, -10.75, -7.3, 40.5, 49.5),
             box(HP[0] - 5, HP[0] + 4, 18.6, 20.75, 38.6, 49.6), box(HP[0] - 5, 71.0, 14.4, 20.8, 38.6, 40.4)]
yoke_sub = [zcyl(68.39, -16.98, 33, 45, 1.15), zcyl(68.51, 16.79, 33, 45, 1.15),
            zcyl(68.39, -16.98, 36.6, 46, 2.1), zcyl(68.51, 16.79, 36.6, 46, 2.1),
            box(HX0 - 0.1, HX0 + 22.6, -10.9, -5, HP[1] - 5.95, 56),
            ycyl(HP[0], HP[1], 18, 22, 0.85)] + [ycyl(x, HP[1], -12, -6, 0.85) for x in (EX0 + 2.2, EX1 - 2.2)]
printed("neck_yoke", yoke_add, yoke_sub, color=(200, 120, 60))

# rear cover
# neck deck: closes the body top around the neck; dropped on the board before the yoke, which traps it
def grow(prim, g=0.3):
    if "box" in prim:
        x0, x1, y0, y1 = prim["box"][:4]
        return box(x0 - g, x1 + g, y0 - g, y1 + g, 36.0, 42.0)
    (x, y, _), _p1, r = prim["cyl"]
    return zcyl(x, y, 36.0, 42.0, r + g)
deck_cut = [grow(q) for q in yoke_add]
deck_cut += [box(48.5, 60.0, 18.4, 25, 36, 42),                     # lift crank and pushrod
             box(48.5, 55.3, -25, -11.4, 36, 42),                   # J12 plug
             box(55.6, 65.0, -24.5, -18.6, 36, 42),                 # J5 plug stays reachable
             box(HX0 - 4.9, HX0 + 27.4, -13.6, -10.4, 36, 39.0)]
deck_cut += [path([(49, 14, 41.6), (52, 15, 45), (HP[0], 15.2, HP[1] + 1.5)], 2.1),
             path([(73, 11, 37.3), (72, 15, 40.5), (HP[0], 15.4, HP[1] - 0.5)], 1.35),
             path([(73, -20, 37.3), (73, 11, 37.3)], 1.35), path([(64.3, -21, 36.3), (73, -20, 37.3)], 1.35)]
deck_cut += [path([(75, 18.5, 37.0), (74, 19.5, 39), (71, 21.8, 37)], 1.2)]
deck_cut += [zcyl(83.3, s * 21.0, 37, 41, 1.15) for s in (1, -1)] + [zcyl(83.3, s * 21.0, 39.0, 41, 2.1) for s in (1, -1)]
def head_env(x):
    """lowest Z of the head side outline at this X over the whole tilt range"""
    pts = round_poly([[HP[0] - 10 + 0, HB, 14], [HF, HB, 3], [HF, HT, 6], [HP[0] - 10, HT, 12]])
    low = 99.0
    for i in range(68):                           # -22..45 deg in 1 deg steps
        t = math.radians(-22 + i); c, s = math.cos(t), math.sin(t)
        q = [(HP[0] + c * (u - HP[0]) - s * (v - HP[1]), HP[1] + s * (u - HP[0]) + c * (v - HP[1])) for u, v in pts]
        for (u0, v0), (u1, v1) in zip(q, q[1:] + q[:1]):
            if min(u0, u1) <= x <= max(u0, u1) and u0 != u1:
                low = min(low, v0 + (v1 - v0) * (x - u0) / (u1 - u0))
    return low
cheek_top = [(x, min(46.5, head_env(x) - 0.8)) for x in range(58, 85)]
cheek_top = [(x, z) for x, z in cheek_top if z >= 40.3 and x >= 62]
cx0, cx1 = cheek_top[0][0], cheek_top[-1][0]
cheeks = [xz([[cx0, 40.0]] + [[x, round(z, 2)] for x, z in cheek_top] + [[cx1, 40.0]], s * 24.4, s * 25.6) for s in (1, -1)]
cheeks += [box(61.5, cx1, s * 23.0, s * 25.6, 40.0, 40.35) for s in (1, -1)]
printed("neck_deck", [box(49.0, 84.9, -23.9, 23.9, 38.3, 40.2)], deck_cut, color=(125, 128, 138))
P[-1]["add_after"] = cheeks

def cover_side(t, top, dx0, dx1, z0):
    return [[dx0, z0], [dx0, top, 6 if t == 0 else 4.5], [45.0 - t, top, 5 - t], [51.0 - t * 0.6, 46.5 - t, 3], [dx1, 43.0 - t], [dx1, z0]]
cov_out = isect(xz(cover_side(0, 52.5, 0.0, 61.0, 38.0), -40, 40), yz(sym([(26, 37), (26, 52.5, 8)]), -1, 70))
cov_in = isect(xz(cover_side(2, 50.5, 2.0, 59.0, 37.0), -40, 40), yz(sym([(24, 36), (24, 50.5, 6)]), 0, 70))
chamber = [box(18, 43, s * 17.8, s * 19, 40.2, 51.4) for s in (1, -1)] + [box(18, 19.2, -19, 19, 40.2, 51.4), box(41.8, 43, -19, 19, 40.2, 51.4)]
chamber += [zcyl(21, -15.8, 40.2, 46, 2.4), box(43.0, 44.2, -16, -7, 38.2, 40.2), box(41.8, 44.2, -16, -7, 40.15, 42)]
chamber += [box(42.9, 44.2, -16, -7, 38.2, 38.95)]
chamber += [zcyl(41.85, 8.78, 40.2, 51.4, 2.1)]
cov_sub2 = [usb_cut(), box(43.0, 45.5, -6.0, 17.8, 40.2, 50.0), zcyl(41.85, 8.78, 38, 56, 0.9), zcyl(16.05, -8.95, 38, 56, 0.9)]
cov_sub2 += [zcyl(21, -15.8, 39, 45.5, 0.85), box(41.0, 43.1, -16.1, -6.9, 38.9, 40.2)]
cov_sub2 += [box(31 - 8 + 0.0, 31 + 8, y - 0.8, y + 0.8, 50, 55) for y in (-6, -3, 0, 3, 6)]                       # grille
for s in (1, -1):
    cov_sub2 += [ycyl(16.2, 41.5, s * 23, s * 30, 1.15), ycyl(16.2, 41.5, s * 25.0, s * 30, 2.1),
                 box(LP[0] - 4.5, LP[0] + 4.5, s * 23.6, s * 30, 37, LP[1]), ycyl(LP[0], LP[1], s * 23.6, s * 30, 4.6),
                 box(45.0, 54.8, s * 23.9, s * 26.9, 37, 41.6), box(13.8, 18.7, s * 20.0, s * 24.12, 37, 44.7)]
cov_sub2 += [box(59.0, 62, s * 23.5, s * 27, 37, 47) for s in (1, -1)]
cov_sub2 += [box(45.5, 62, -24.0, 24.0, 37, 70)]                                    # open front: neck
cov_sub2 += [path([(75, 18.5, 37.0), (71, 21.8, 36.8), (60, 22.4, 36.8), (46, 22.4, 37.2), (42.9, 19, 42), (40, 16, 43)], 1.3)]
printed("rear_cover", [cov_out] + [box(45.0, 60.4, s * 24, s * 28.2, 38, 42.8) for s in (1, -1)], [cov_in], color=(105, 108, 116))
P[-1]["add_after"] = chamber + [box(2.0, 3.6, s * 12.5, s * 16.0, z0, z1) for s in (1, -1) for z0, z1 in ((36.05, 38.2), (37.9, 40))]
P[-1]["sub_after"] = cov_sub2
printed("speaker_lid", [box(18, 43, -19, 19, 38.9, 40.15)],
        [zcyl(21, -15.8, 38, 41, 1.15), zcyl(41.85, 8.78, 38, 41, 0.9)], color=(140, 140, 150))

# ---------------------------------------------------------------- head (tilt 0)
def head_outline(d):     # side view; d = inward offset
    return [[HR + d, HB + d, max(14 - d, 0.5)], [HF - d, HB + d, max(3 - d, 0.5)], [HF - d, HT - d, max(6 - d, 0.5)], [HR + d, HT - d, 12 - d]]
def head_section(d):
    return [[25.5 - d, HB + d, 6 - d], [25.5 - d, HT - d, 10 - d], [-25.5 + d, HT - d, 10 - d], [-25.5 + d, HB + d, 6 - d]]
def hsolid(d, x0, x1): return isect(xz(head_outline(d), -30, 30), yz(head_section(d), x0, x1))
neck_open = [box(HR - 6, HS + 1, -21.85, 21.25, 38, HB + 2.9), box(HR - 6, HR + 10.5, -21.85, 21.25, 38, 58.5),
             box(HR - 6, HR + 10.5, -21.85, 6.0, 58, 62.6), box(HR - 6, HR + 2.9, -18.0, 6.0, 62, 67),
             box(HR - 6, HR + 4, 2.0, 20.0, 46, 60),
             box(HR - 6, HR + 5.2, 21.0, 23.5, 38, 60), ycyl(HP[0], HP[1], -22.45, -21.8, 3.0)]
lugs = []
for s, y0, y1 in ((-1, -23.6, -21.85), (1, 21.3, 23.6)):
    lugs += [ycyl(HP[0], HP[1], y0, y1, 4.6), box(HP[0] - 4.6, HP[0] + 4.6, y0, y1, HP[1], HB + 13)]
pz = AZ - 3.2
pocket = [box(HR + 8.3, HR + 9.5, -10.7, 10.7, pz + 1.2, AZ + 13.6), box(HR + 2.9, HR + 9.5, -10.7, -9.5, pz + 1.2, AZ + 13.6),
          box(HR + 2.9, HR + 9.5, 9.5, 10.7, pz + 1.2, AZ + 13.6),
          box(HR + 2.9, HR + 9.5, -10.7, 10.7, AZ + 12.4, AZ + 13.6), box(HR + 2.9, HR + 9.5, -10.7, 10.7, pz, pz + 1.2)]
SZ0, SZ1 = HB + 1.8, HB + 7.0        # front/rear screw bosses
printed("head_rear", [hsolid(0, 40, HS)], [hsolid(2, HR + 2, 100)], group="head", color=(110, 113, 122))
P[-1]["add_after"] = lugs + pocket + [box(HS - 3, HS, s * 18.8, s * 23.8, SZ0, SZ1) for s in (1, -1)]
P[-1]["sub_after"] = neck_open + [xcyl(7, AZ + 3, HR + 7.5, HR + 10.5, 1.0),      # AHT20 lead hole
                                  box(HR - 2, HR + 3, -2, 2, AZ + 4, AZ + 6),             # AHT vent 4 x 2
                                  ycyl(HP[0], HP[1], 20, 28, 1.15), ycyl(HP[0], HP[1], 22.6, 28, 2.1),
                                  ycyl(HP[0], HP[1] + 7, -30, -20, 1.15), ycyl(HP[0], HP[1] + 10.8, -30, -20, 1.15),
                                  ycyl(HP[0], HP[1] + 7, -30, -22.8, 2.1), ycyl(HP[0], HP[1] + 10.8, -30, -22.8, 2.1)] + \
                                 [zcyl(HS - 1.4, s * 21.4, 45, SZ1, 1.15) for s in (1, -1)]
face_sec = [[23.0, HB + 2.4, 4.5], [23.0, HT - 2.5, 8], [-23.0, HT - 2.5, 8], [-23.0, HB + 2.4, 4.5]]
front_sub = [hsolid(2, HF - 18, HF - 3.0), yz(face_sec, HF - 2, HF + 1), xcyl(CY, CZ, HF - 4, HF + 1, 3.8),
             xcyl(19.5, IZ, HF - 4, HF + 1, 3.2), box(HF - 4, HF + 1, -22.7, -16.3, IZ - 3.8, IZ + 3.7),
             box(HF - 4, HF - 1.9, -16, 16, LZ + 4.3, LZ + 23.8), box(HF - 6.0, HF - 2.7, CY - 4.3, CY + 4.3, CZ - 4.3, CZ + 4.3)]
printed("head_front", [hsolid(0, HS, HF + 1)], front_sub, group="head", color=(110, 113, 122))
P[-1]["add_after"] = [box(HS, HS + 4.4, s * 18.8, s * 23.6, SZ0, SZ1 + 0.3) for s in (1, -1)] + \
                     [box(HF - 9.4, HF - 7.65, s * 14.0, s * 23.6, LZ + 13.8, LZ + 16.8) for s in (1, -1)] + \
                     [box(HF - 9.4, HF - 6.0, s * 15.65, s * 17.2, LZ + 7.8, LZ + 16.8) for s in (1, -1)]
P[-1]["sub_after"] = [zcyl(HS - 1.4, 21.4, 45, SZ1 - 1.2, 0.85), zcyl(HS - 1.4, -21.4, 45, SZ1 - 1.2, 0.85),
                      box(HS - 1, HF - 6.3, -18.2, 18.0, 38, 53.05)]       # floor open for the ears and the flat cable
printed("face_plate", [yz(face_sec, HF - 2, HF)],
        [xcyl(CY, CZ, HF - 3, HF + 1, 3.8), xcyl(19.5, IZ, HF - 3, HF + 1, 3.0), box(HF - 3, HF + 1, -22.6, -16.4, IZ - 3.4, IZ + 3.3),
         box(HF - 3, HF + 1, -13.0, 13.0, LZ + 6.0, LZ + 22.0)], group="head", color=(15, 15, 18))
printed("ear_cap_left", [ycyl(HP[0], HP[1] + 9.5, 25.55, 26.0, 5.0)], group="head", color=(200, 200, 205))
printed("ear_cap_right", [ycyl(HP[0], HP[1] + 9.5, -26.0, -25.55, 5.0)], group="head", color=(200, 200, 205))

# ---------------------------------------------------------------- lift (modelled at arm angle 0)
arm = []
for s in (1, -1):
    arm += [ycyl(LP[0], LP[1], s * ARM0, s * ARM1, 4.8), box(LP[0], LP[0] + R_ARM, s * ARM0, s * ARM1, LP[1] - 2.6, LP[1] + 2.6)]
arm.append(ycyl(LP[0] + R_ARM, LP[1], -ARM1, ARM1, 2.6))
printed("lift_fork", arm, [ycyl(LP[0], LP[1], 26, 34, 2.7), ycyl(LP[0], LP[1], -26, -32.0, 2.7), ycyl(LP[0], LP[1], -32.0, -34, 1.15),
                           ycyl(LP[0], LP[1], 31.8, 34, 2.1), ycyl(LP[0], LP[1], -32.2, -34, 2.1)], group="lift", color=(55, 57, 64))
P[-1]["add_after"] = [box(LP[0] - 2.0, LP[0] + 2.0, ARM0, 31.8, LP[1] + 1.95, LP[1] + 2.75)]   # D flat of the left hub
# crank: inside the left wall, stub goes through the chassis boss into the arm
a0 = math.radians(CRANK_OFFSET)
tip = (LP[0] + R_CR * math.cos(a0), LP[1] + R_CR * math.sin(a0))
def link(p, q, w, y0, y1):
    dx, dz = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dz); ox, oz = -dz / n * w / 2, dx / n * w / 2
    return xz([[p[0] + ox, p[1] + oz], [q[0] + ox, q[1] + oz], [q[0] - ox, q[1] - oz], [p[0] - ox, p[1] - oz]], y0, y1)
printed("lift_crank", [link(LP, tip, 3.6, 18.9, 20.6), ycyl(tip[0], tip[1], 18.9, 20.6, 1.8), ycyl(LP[0], LP[1], 18.9, 23.0, 4.0),
                       ycyl(LP[0], LP[1], 23.0, 31.6, 2.55)],
        [ycyl(tip[0], tip[1], 17, 23, 0.55), ycyl(LP[0], LP[1], 25, 33, 0.85), box(LP[0] - 3, LP[0] + 3, 28.5, 32, LP[1] + 1.8, LP[1] + 3)], group="lift", color=(220, 150, 40))
bought("lift_horn", [ycyl(LS[0], LS[1], 18.9, 20.7, 3.6), link(LS, (LS[0] + R_CR * math.cos(a0), LS[1] + R_CR * math.sin(a0)), 4.0, 18.9, 20.6),
                     ycyl(LS[0] + R_CR * math.cos(a0), LS[1] + R_CR * math.sin(a0), 18.9, 20.6, 2.0)], 0.5, group="pushrod",
       color=(240, 240, 240), holds=["lift_servo"])

# ---------------------------------------------------------------- screws (tip direction, length under head)
S = []
def screw(n, seat, d, L, size="M2", into=(), group="fixed", pan=True):
    S.append(dict(name=n, size=size, type="pan head machine screw" if size == "M1.6" else "pan head self-tapping", seat=list(seat), dir=list(d), length=L, into=list(into), group=group))
for dx in (-4.5, 4.5):
    screw(f"motor_fl_{'a' if dx < 0 else 'b'}", (XF + dx, 22.4, ZA), (0, -1, 0), 3, "M1.6", ["motor_front_left", "chassis"])
    screw(f"motor_rr_{'a' if dx < 0 else 'b'}", (XR + dx, -22.4, ZA), (0, 1, 0), 3, "M1.6", ["motor_rear_right", "chassis"])
screw("idler_front_right", (XF, -30.0, ZA), (0, 1, 0), 12, "M2", ["chassis", "wheel_front_right"])
screw("idler_rear_left", (XR, 30.0, ZA), (0, -1, 0), 12, "M2", ["chassis", "wheel_rear_left"])
for x, s in ((37, 1), (62, 1), (34.5, -1), (61, -1)):
    screw(f"tray_{int(x)}_{'L' if s > 0 else 'R'}", (x, s * 19.3, 21.6), (0, 0, -1), 5, "M2", ["chassis", "battery_tray"])
screw("board_yoke_right", (68.39, -16.98, 36.6), (0, 0, -1), 10, "M2", ["chassis", "neck_yoke", "main_board"])
screw("board_yoke_left", (68.51, 16.79, 36.6), (0, 0, -1), 10, "M2", ["chassis", "neck_yoke", "main_board"])
for x in (HX0 - 2.65, HX0 + 25.15):
    screw(f"servo_ear_{int(x)}", (x, -13.3, HP[1]), (0, 1, 0), 6, "M2", ["neck_yoke", "head_servo"])
screw("horn_a", (HP[0], -22.8, HP[1] + 7), (0, 1, 0), 3, "M2", ["head_rear", "head_horn"], "head")
screw("horn_b", (HP[0], -22.8, HP[1] + 10.8), (0, 1, 0), 3, "M2", ["head_rear", "head_horn"], "head")
screw("head_pivot_left", (HP[0], 22.6, HP[1]), (0, -1, 0), 4, "M2", ["head_rear", "neck_yoke"], "head")
for s in (1, -1):
    screw(f"head_join_{'L' if s > 0 else 'R'}", (HS - 1.4, s * 21.4, HB + 1.8), (0, 0, 1), 4, "M2", ["head_rear", "head_front"], "head")
for x in (21,):
    screw(f"speaker_lid_{x}", (x, -15.8, 38.9), (0, 0, 1), 5, "M2", ["speaker_lid", "rear_cover"])
for s in (1, -1):
    screw(f"cover_{'L' if s > 0 else 'R'}", (16.2, s * 25.0, 41.5), (0, -s, 0), 5, "M2", ["rear_cover", "chassis"])
    screw(f"deck_{'L' if s > 0 else 'R'}", (83.3, s * 21.0, 39.0), (0, 0, -1), 5, "M2", ["neck_deck", "chassis"])
screw("arm_left", (LP[0], 31.8, LP[1]), (0, -1, 0), 5, "M2", ["lift_fork", "lift_crank"], "lift")
screw("arm_right", (LP[0], -32.2, LP[1]), (0, 1, 0), 6, "M2", ["lift_fork", "chassis"], "lift")

# ---------------------------------------------------------------- keep-outs
K = []
def keep(n, prim, rule, ignore=(), poses="all", heads=None, only=None):
    K.append(dict(name=n, prim=prim, rule=rule, ignore=list(ignore), poses=poses, heads=heads, only=only))
for n, x, s in (("front_left", XF, 1), ("rear_right", XR, -1)):
    keep(f"insert_motor_{n}_gearbox", box(x - 6, x + 6, s * 21.39, s * -12.6, ZA - 5, ZA + 5), "motor slides straight out to its wall", poses="h0_low", only=["chassis"])
    keep(f"insert_motor_{n}_encoder", box(x - 8.65, x + 8.65, s * -2.8, s * -18.9, ZA - 5.25, ZA + 5.25), "same, encoder end", poses="h0_low", only=["chassis"])
for i, (x, y) in enumerate(((68.39, -16.98), (68.51, 16.79))):
    keep(f"driver_board_screw_{i}", zcyl(x, y, 38.0, 100, 1.9), "screwdriver to the board/yoke screws before the servo goes in", poses="h0_low", only=["neck_yoke", "neck_deck", "chassis"])
keep("antenna_zone_metal", box(0, 13, -32, 32, 0, 84), "no metal/wire/battery; plastic only (dock screws, magnets, dock leads stay low)",
     ignore=["magnet", "main_board", "track_"])
keep("antenna_air", box(2.0, 7.0, -6.2, 11.8, 33.0, 40.0), "5 mm of air behind the module end", ignore=["main_board"])
keep("usb_plug_body", box(29.4, 41.9, -60, -19.6, 32.7, 39.7), "12.5 x 7 overmould straight in from the right")
def pyr(apex, d, pitch, half_h, half_v, length):
    return dict(pyramid=dict(apex=apex, yaw=d, pitch=pitch, half_h=half_h, half_v=half_v, length=length))
keep("tof_view", pyr([84.6, 0, 28.0], 0, 4.0, 22.5, 22.5, 100), "45x45 deg, 4 deg up; arm low, every head angle", ignore=["tof", "floor"], poses="low_head_static")
keep("camera_view", dict(cone=[[HF + 0.2, CY, CZ], [HF + 80.2, CY, CZ], 0.3, 61.7]), "75 deg full, arm low, head 0 and up", ignore=["camera"], poses="low_head_frame", heads=[0.0, 45.0])
keep("ir_emit_view", dict(cone=[[HF + 0.1, 19.5, IZ], [HF + 80.1, 19.5, IZ], 2.9, 40.2]), "50 deg full, arm low, head 0 and up", ignore=["ir_led"], poses="low_head_frame", heads=[0.0, 45.0])
keep("ir_rx_view", dict(cone=[[HF + 0.1, -19.5, IZ], [HF + 60.1, -19.5, IZ], 2.0, 62.0]), "90 deg full, arm low, head 0 and up", ignore=["ir_rx"], poses="low_head_frame", heads=[0.0, 45.0])
for n, x, y in (("fl", 82.3, 15), ("fr", 82.3, -15), ("rl", 16, 15), ("rr", 16, -15)):
    keep(f"cliff_view_{n}", dict(cone=[[x, y, 3.99], [x, y, 0.0], 2.0, 4.3]), "60 deg full to the floor", ignore=["cliff"])
keep("insert_board", box(14.3, 66, -19.4, 19.4, 35.9, 60), "board goes in from above: only rear_cover, neck/head, wires may occupy (removed first)",
     ignore=["rear_cover", "speaker_lid", "neck_yoke", "head_", "w_", "plug_", "camera_cable", "speaker", "lift_", "main_board", "lcd", "screws", "neck_deck", "aht20", "ir_", "camera", "face_plate", "ear_cap"])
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
                    track_y_abs=[TY0, TY1], driven=["front_left", "rear_right"], idle=["front_right", "rear_left"])),
    poses=dict(head_deg=HEAD, lift=LIFT),
    parts=P, screws=S, keepouts=K,
    screw_dims={"M2": dict(shank_r=0.98, head_r=1.9, head_h=1.3, pilot_d=1.7, clearance_d=2.3),
                "M1.6": dict(shank_r=0.78, head_r=1.5, head_h=1.0, clearance_d=1.8)},
    interfaces=dict(
        print_parts=["chassis", "battery_tray", "rear_cover", "speaker_lid", "neck_deck", "neck_yoke", "head_rear", "head_front",
                     "face_plate", "ear_cap_left", "ear_cap_right", "lift_fork", "lift_crank",
                     "wheel_front_left (driven, D bore)", "wheel_rear_right (driven, D bore)", "wheel_front_right (idler)", "wheel_rear_left (idler)",
                     "track_left (TPU)", "track_right (TPU)"],
        split_planes=["chassis/rear_cover: Z=38 for X 0..61", "chassis top Z=40 for X 61..87 (front bay, open under the head)",
                      "head_rear/head_front: X=%g (2 screws from below)" % HS, "speaker_lid: Z 38.9..40.15 under X 18..43, lip at its front edge, 1 screw",
                      "neck_deck: Z 38.3..40.2, X 49..85, trapped under the neck_yoke, 2 screws at X 83.3; carries two neck cheeks at |Y| 24.4..25.6"],
        tongues_and_hooks=["board rear tongues: chassis, X 12.9..14.2, |Y| 13.1..19.1, lips Z 31.8..32.95 and 34.65..35.8",
                           "rear_cover: two rear locating lips X 2..3.6, |Y| 12.5..16, Z 36.05..40, seated on the two chassis ledges Z 33.6..36.0",
                           "battery: tray end stop X 14..15.2 and 64.1..65.2", "lift servo: floor cradle, clamped by battery_tray",
                           "slide switch: floor pocket X 41.8..54.9, held down by two legs of battery_tray"],
        windows=dict(tof="front wall X 85..87, Y -4..4, Z 25.0..31.6", mic="front wall dia 4.7 at Y 17 Z 24.4, gasket tube to module",
                     camera="face plate dia 7.6 at Y %g Z %g" % (CY, CZ), ir_tx="face plate dia 6 at Y 19.5 Z %g" % IZ,
                     ir_rx="face plate 6.2 x 6.7 at Y -19.5 Z %g" % (IZ - 0.05), lcd="face plate opening Y +-13, Z LZ+6..LZ+22 (26 x 16, active area 24.9 x 14.9)",
                     aht_vent="head_rear rear wall 4 x 2 at Y 0 Z %g" % (AZ + 5), speaker_grille="rear_cover top: 5 slots 16 x 1.6 at X 23..39, Y -6..6",
                     usb="right wall X 28.9..42.4, Z 32.2..40.2", switch="floor slot X 44.6..51.0, Y -16.4..-12.7", boot="dia 1.8 at X 41.85 Y 8.78",
                     reset="dia 1.8 at X 16.05 Y -8.95"),
        hull=dict(
            body_side_profile_XZ=side_out, body_front_section_YZ_half=[[23.4, 6], [23.4, 29.25], [26, 31.85], [26, 52.5]],
            rear_cover_side_XZ_r=cover_side(0, 52.5, 0.0, 61.0, 38.0), rear_cover_section="+-26, top edge radius 8",
            shoulder_bulge="X 45..54.8, |Y| 26..28.2, Z 34..42.8, both sides (J12 plug right, mirrored left)",
            head_side_XZ_r=head_outline(0), head_section_YZ_r=head_section(0), face_plate_YZ_r=face_sec,
            silhouette="low nose Z40 - tall round head 51 W x 37 H x 29 D - rounded back hump Z52.5 - tracks outside - U arm"),
        bosses=dict(
            board_posts="chassis, dia 4.9, Z 25..33 under the board holes (68.39,-16.98) and (68.51,16.79), pilot 1.7",
            battery_tray="chassis side bosses 5 wide, |Y| 17.8..21.6, Z 16.5..20.4 at X 37 and 62 (left), 34.5 and 61 (right), pilot 1.7 down",
            idler_axles="chassis inner boss dia 6.4, |Y| 19..21.6, at (73,14.5) right and (25,14.5) left, pilot 1.7",
            rear_cover="chassis bosses X 14..18.5, |Y| 20.2..24.1, Z 32..44.5, pilot 1.7 along Y at (16.2, Z 41.5)",
            neck_deck="chassis bosses X 82..85.1, |Y| 17.8..24.1, Z 32..38.2, pilot 1.7 down at (83.3, +-21)",
            lift_bearings="chassis shoulder boss |Y| 26..28.2 round (56,43): left bore dia 5.4, right stub dia 5.0 to |Y| 31.8",
            head_join="head_rear and head_front blocks |Y| 18.8..23.8, Z %g..%g, pilot 1.7 up at X %g" % (SZ0, SZ1, HS - 1.4),
            head_pivot="neck_yoke post Y 18.6..20.75 at the head axis, pilot 1.7; head_rear lug Y 21.3..23.6",
            speaker_lid="rear_cover pillar at (21,-15.8), pilot 1.7 up",
            magnets="chassis rear wall boss dia 7.6, X 1.9..3.8, at (|Y| 15, Z %g), pocket dia 5.2 from X 0.7" % MZ),
        wire_holes="speaker leads dia 2.6 through the chamber front wall to (40,16,43), seal with glue; AHT20 leads dia 2 at (Y 7, Z %g) through the pocket wall; dock leads dia 1.4 through the floor at (13.6, +-5.5)" % (AZ + 3),
        walls="outer 2.0 (chassis, cover, head); local reliefs down to 1.15-1.3 behind the tracks at plugs and pushrod"))
(HERE / "layout.json").write_text(json.dumps(layout, indent=1))
print("layout.json", len(P), "parts", len(S), "screws", len(K), "keepouts")
