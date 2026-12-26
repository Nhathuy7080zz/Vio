"""Generate layout.json (robot frame, mm): Vio in the shape of Anki Vector. Shared numbers live in datums.py, the head and
the lift in parts_head.py, everything else here; layout.py only builds.   make_layout.py [--out <file>] [--no-head]"""
import argparse, json, math, pathlib, sys, traceback
from types import SimpleNamespace
import datums as D
from datums import *
import layout as G
from layout import round_poly

HERE = pathlib.Path(__file__).parent
STEP = "../../pcb/3d/vio_rev_a_main_board.step"      # relative to this folder
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=str(HERE / "layout.json"))
ap.add_argument("--no-head", action="store_true")
ARGS = ap.parse_args()

# ---------------------------------------------------------------- primitives
def box(x0, x1, y0, y1, z0, z1, **kw):
    return dict(box=[x0, x1, min(y0, y1), max(y0, y1), z0, z1], **kw)
def cyl(p0, p1, r): return dict(cyl=[list(p0), list(p1), r])
def ycyl(x, z, y0, y1, r): return cyl((x, y0, z), (x, y1, z), r)
def xcyl(y, z, x0, x1, r): return cyl((x0, y, z), (x1, y, z), r)
def zcyl(x, y, z0, z1, r): return cyl((x, y, z0), (x, y, z1), r)
def path(pts, r): return dict(path=[[list(p) for p in pts], r])
def xz(pts, y0, y1): return dict(prism=dict(plane="XZ", pts=pts, frm=y0, to=y1))   # pts [x,z(,fillet_r)]
def yz(pts, x0, x1): return dict(prism=dict(plane="YZ", pts=pts, frm=x0, to=x1))   # pts [y,z(,fillet_r)]
def xy(pts, z0=-5, z1=100): return dict(prism=dict(plane="XY", pts=pts, frm=z0, to=z1))   # pts [x,y(,fillet_r)]
def rprism(plane, pts, frm, to, r, only=None):       # true arcs, edges of the two end faces rounded with r
    return dict(rprism=dict(plane=plane, pts=pts, frm=frm, to=to, r=r, **(dict(only=only) if only else {})))
def isect(*p): return dict(isect=list(p))
def mirror(pts, s): return [[p[0], s * p[1]] + list(p[2:]) for p in pts]      # plan [x,y]
def mirror_yz(pts, s): return [[s * p[0], p[1]] + list(p[2:]) for p in pts]   # section [y,z]
def arc_band(cx, cz, r0, r1, a0, a1, y0, y1, n=12):
    """curved wall concentric with an axis along Y (side view angle, 0 = +X, positive up)"""
    a = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    pts = [[cx + r1 * math.cos(t), cz + r1 * math.sin(t)] for t in a] + [[cx + r0 * math.cos(t), cz + r0 * math.sin(t)] for t in a[::-1]]
    return xz(pts, y0, y1)
def sym(half):
    """mirror a half profile [(y>0, z, r)] bottom->top into a closed YZ outline"""
    return [list(p) for p in half] + [[-p[0], p[1]] + list(p[2:]) for p in reversed(half)]
def inset(pts, d):
    """closed outline [[u, v, r?]] moved inwards by d, rounded corners stay concentric"""
    n, out = len(pts), []
    turn = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(n))
    k = 1 if turn > 0 else -1
    def line(p, q):
        dx, dy = q[0] - p[0], q[1] - p[1]; ln = math.hypot(dx, dy)
        nx, ny = -dy / ln * k, dx / ln * k                    # inward normal
        return nx, ny, nx * p[0] + ny * p[1] + d
    for i, p in enumerate(pts):
        a, b = line(pts[i - 1], p), line(p, pts[(i + 1) % n])
        det = a[0] * b[1] - b[0] * a[1]
        r = p[2] if len(p) > 2 else 0
        out.append([(a[2] * b[1] - b[2] * a[1]) / det, (a[0] * b[2] - b[0] * a[2]) / det] + ([max(r - d, 0.5)] if r else []))
    return out
def wedge(x0, x1, s, y0, z0, z1, yw=21.6, zmin=0.0):
    """block on a side wall, from |Y| y0 out into the wall at yw; 45 degree underside from z0 on the free edge, flat below zmin"""
    zb = max(zmin, z0 - (yw - y0)); yb = y0 + z0 - zb
    return yz(mirror_yz([[y0, z0], [y0, z1], [yw, z1], [yw, zb]] + ([[yb, zb]] if yb < yw - 1e-6 else []), s), x0, x1)

# ---------------------------------------------------------------- writers
P, S, K, A, EXC = [], [], [], [], []
def part(name, kind, group, add, sub=(), mass=None, unmeasured=False, color=None, note="", **kw):
    P.append(dict(name=name, kind=kind, group=group, add=list(add), sub=list(sub), mass_g=mass, unmeasured=unmeasured, color=color, note=note, **kw))
def bought(n, add, mass, um=True, group="fixed", color=(40, 90, 200), **kw): part(n, "bought", group, add, mass=mass, unmeasured=um, color=color, **kw)
def printed(n, add, sub=(), group="fixed", color=(120, 122, 128), **kw): part(n, "printed", group, add, sub, color=color, **kw)
def wire(n, add, mass=0.3, color=(26, 26, 28), group="fixed", **kw): part(n, "wire", group, add, mass=mass, color=color, **kw)      # buy black wire: it does not show
def plug(n, *a, **kw): part(n, "plug", "fixed", [box(*a)], mass=0.3, color=(240, 240, 230), unmeasured=True, **kw)
def screw(n, seat, d, L, size="M2", into=(), thread=None, bears=None, group="fixed"):
    """into = every part it touches, thread = holds the thread, bears = lies under the head"""
    S.append(dict(name=n, size=size, type="pan head machine screw" if size == "M1.6" else "pan head self-tapping", seat=list(seat), dir=list(d),
                  length=L, into=list(into), thread=thread or into[0], bears=bears or into[-1], group=group))
def keep(n, prim, rule, ignore=(), poses="all", heads=None, only=None):
    K.append(dict(name=n, prim=prim, rule=rule, ignore=list(ignore), poses=poses, heads=heads, only=only))
def exc(check, part, why, box=None, min=None): EXC.append(dict(check=check, part=part, why=why, **(dict(box=box) if box else {}), **(dict(min=min) if min is not None else {})))
def mkstep(title, *moves, screws=()): return dict(title=title, moves=list(moves), screws=list(screws))
def step(title, *moves, screws=()): A.append(mkstep(title, *moves, screws=screws))
def mv(parts, *offs, into=None, flexible=False, tilt_about=None):
    """offs: [dx,dy,dz(,nose-up deg about the axis along Y through tilt_about [x,z])], ending seated"""
    return dict(parts=parts.split(), path=[list(o) + [0] * (4 - len(o)) for o in offs] + [[0, 0, 0, 0]],
                into=into.split() if into else None, flexible=flexible, tilt_about=tilt_about)

C = dict(body=(74, 79, 90), dark=(56, 60, 70), wheel=(196, 200, 208), track=(28, 28, 31), strip=(18, 19, 23), inner=(120, 124, 134))

# ---------------------------------------------------------------- own datums (inside the body; nobody else needs them)
XF, ZF, XR, ZR = *FRONT, *REAR
FG = 1.4                              # even gap between track and the lower edge of the body
def FL(x): return belt_top(x) + FG    # that edge: a straight line parallel to the upper run
RIM = SPLIT_Z
SKIN = 2.0                            # skin of the rear cover and of the chassis fenders
MF = 21.2                             # motor face |Y| (0.2 pad on the wall: 1.2 under the M1.6 heads)
SCL = 1.2                             # M2 clearance hole radius
TI, TO = 21.4, 23.4                   # tub wall |Y|
AUX = 72.5                            # audio module rear face X
CSX, CSZ = 15.6, 41.5                 # rear cover side screws
DX, DY, LEAD0 = 16.0, 5.5, (13.5, 3.2)  # dock contact screws X, |Y|; hole of their leads X, |Y|
MGZ = 19.2                            # magnets: lowest place on the flat part of the rear wall
CLF, CLR = 80.8, 16.0                 # cliff sensors X
CHX = 57.0                            # the chest is open on top from here on
CHZ = DECK_Z0 - 0.2                   # its walls end here, the neck plate closes it
CHR = 72.4                            # in front of this the chest is rounded up to its top, |Y| > TNG is chassis, the middle a tongue of the neck plate
TNG = 19.6
SWX, SWY = 48.35, -17.05              # slide switch: middle of the body
LSB = -12.8                           # base of the lift servo; it slides 0.5 towards the switch and 1 the other way until its horn is at |Y| 20.6
TOFX, TOFZ = 81.7, 28.0               # middle of the ToF module (0.7 back and 1.8 down: it must fit behind the rounded chest)
# V rib in a V groove, 45 degree flanks: both print on their side without support
TREAD = dict(lug_height=0.8, lug_pitch=6.0, lug_width=2.5, lugs_inside_tread_radius=True, rib_width=3.8, rib_tip=1.8, rib_height=1.2, groove_width=5.0, groove_bottom=1.9, groove_depth=1.55)
TRACK_SCALE = 0.99                    # printed length of the track over its path round the wheels
RIB_Y = (TY0 + TY1) / 2

# ================================================================ hardware in the body
part("main_board", "board", "fixed", [dict(step=STEP, transform="X=x+13, Y=-y-19.5, Z=34.6-z (turned 180 deg about X)")],
     mass=16.0, color=(20, 130, 60), note="real board 1.6 thick: Z 33.0..34.6")
CX0, CX1, CY0, CY1, CZ0, CZ1 = CELL
bought("battery", [box(*CELL)], 24.0, color=(60, 70, 160), connects=["w_battery", "thermistor", "w_thermistor"])
part("battery_swell", "volume", "fixed", [box(CX1, CX1 + 1.0, CY0, CY1, CZ0, CZ1)], color=(150, 150, 220), note="1 mm swelling room towards the head, filled with soft foam")
part("battery_joint", "volume", "fixed", [box(37.0, 43.0, -20.0, -2.0, 41.8, 48.0)], color=(150, 150, 220), note="room for an inline XH plug pair in the battery lead")
bought("thermistor", [zcyl(35.35, -21.0, 69.4, 73.4, 1.5)], 0.1, connects=["battery", "w_thermistor"], note="taped to the front face of the cell near its top")
# motors: face on the chassis wall pad |Y| = MF, D shafts outwards
# the encoder board stands out 4.5 on one flat side: front motor with it down, rear motor with it up; its socket is removed
for nm, x, z, k, dn, up in (("motor_front_left", XF, ZF, 1, 9.5, 5), ("motor_rear_right", XR, ZR, -1, 5, 9.5)):
    bought(nm, [box(x - 6, x + 6, k * MF, k * (MF - 25.0), z - 5, z + 5),
                box(x - 6, x + 6, k * (MF - 25.0), k * (MF - 30.5), z - dn, z + up),
                ycyl(x, z, k * MF, k * (MF + 10), 1.5)], 15.0, color=(190, 190, 195), holds=["wheel_"])
    P[-1]["sub"] = [box(x - 2, x + 2, k * 22.0, k * 33, z + 1.0, z + 2)]
# lift servo MG90S flat, shaft +Y: 22.8 body, 28.4 turret, 32.5 to the tip of the spline
bought("lift_servo", [box(36.2, 59.0, LSB, LSB + 22.8, 7.8, 20.2), box(58.9, 63.7, LSB + 17.3, LSB + 20.1, 7.8, 20.2),
                      ycyl(HORN[0], HORN[1], LSB + 22.7, LSB + 28.4, 6.0), ycyl(HORN[0] - 6.0, HORN[1], LSB + 22.7, LSB + 28.4, 2.7), ycyl(HORN[0], HORN[1], LSB + 28.3, LSB + 32.5, 2.4)], 13.5, color=(40, 90, 200),
       note="MG90S, rear ear cut off flush with the body")
def tof_rot(q): return dict(q, rot=dict(axis="y", deg=-4, about=[TOFX, 0, TOFZ]))
bought("tof", [tof_rot(box(TOFX - 2.2, TOFX + 2.2, -11.7, 11.7, TOFZ - 5.1, TOFZ + 5.1)),
               tof_rot(box(TOFX - 2.0, TOFX - 0.4, -17.45, 17.45, TOFZ + 0.2, TOFZ + 5.1))], 2.0, color=(34, 28, 48))
AUZ = 21.6 + AUDIO_DZ
bought("audio", [box(AUX, AUX + 5, -7.6, 19.0, AUZ, AUZ + 16.6)], 4.0, color=(160, 40, 120))
MIC = (17.0, 24.4 + AUDIO_DZ)
bought("mic_gasket", [dict(cyl=[[AUX + 5, *MIC], [85.4, *MIC], 2.2])], 0.1, color=(30, 30, 30), connects=["audio", "chassis"])
# speaker: looks backwards and SPK_TILT upwards; its frame of axes: n out of the front, u up along the front
SC, SK = SPK_C, math.radians(SPK_TILT)
def spk(s, d):
    """side view point: s along the front face (up), d in front of it"""
    return [SC[0] + s * math.sin(SK) - d * math.cos(SK), SC[1] + s * math.cos(SK) + d * math.sin(SK)]
def spk_cyl(d0, d1, r): (x0, z0), (x1, z1) = spk(0, d0), spk(0, d1); return cyl((x0, 0, z0), (x1, 0, z1), r)
bought("speaker", [spk_cyl(0, -4.3, 10.0)], 4.0, color=(30, 30, 30))
CLIFF = (("cliff_front_left", CLF, 15.0), ("cliff_front_right", CLF, -15.0), ("cliff_rear_left", CLR, 15.0), ("cliff_rear_right", CLR, -15.0))
for nm, x, y in CLIFF: bought(nm, [box(x - 2.9, x + 2.9, y - 5.1, y + 5.1, 4.0, 11.0)], 0.8, color=(10, 10, 10))
bought("slide_switch", [box(SWX - 6.35, SWX + 6.35, SWY - 3.35, SWY + 3.35, 8.0, 14.4), box(SWX - 4.85, SWX + 4.85, SWY - 0.65, SWY + 0.65, 14.4, 19.2),
                        box(SWX - 1.95, SWX + 1.95, SWY - 1.95, SWY + 1.95, 3.0, 8.0)], 1.5, color=(34, 34, 37))
for nm, s in (("dock_screw_left", 1), ("dock_screw_right", -1)):
    bought(nm, [zcyl(DX, s * DY, 3.0, 5.0, 2.75), zcyl(DX, s * DY, 5.0, 6.0, 3.0), box(13.0, DX, s * 2.4, s * (DY + 1.2), 5.5, 6.0),
                zcyl(DX, s * DY, 6.0, 9.0, 1.25)], 0.8, um=True, color=(200, 200, 205),
           note="M3x4 pan head steel, washer 0.5 + ring lug 0.5 under the head, self-taps into the 2 mm floor; head face Z 3")
for nm, s in (("magnet_left", 1), ("magnet_right", -1)): bought(nm, [xcyl(s * 15, MGZ, 0.8, 2.8, 2.5)], 0.3, color=(210, 210, 220))

# mated plugs (the wire bend is inside their box)
plug("plug_J2_tof", 48.6, 56.6, -22.5, -19.2, 29.7, 33.0, connects=["main_board", "w_tof"])
plug("plug_J4_cliff_right", 21.4, 29.4, -22.5, -19.2, 29.7, 33.0, connects=["main_board", "w_cliff_front_right", "w_cliff_rear_right"])
plug("plug_J3_cliff_left", 25.4, 33.4, 19.2, 22.5, 29.7, 33.0, connects=["main_board", "w_cliff_front_left", "w_cliff_rear_left"])
plug("plug_J12_battery", 46.8, 54.4, -24.5, -19.3, 34.7, 40.4, connects=["main_board", "w_battery"])
plug("plug_J5_head", 56.3, 64.3, -23.0, -19.2, 34.6, 37.6, connects=["main_board"])
plug("plug_J8_lcd", 44.9, 48.3, 4.1, 14.0, 39.0, 41.0, connects=["main_board"])

# body wires. The belly is empty now, so they run under the board and end in its holes from below
wire("w_motor_left", [path([(73, -9.9, 10), (71.6, -11.2, 14), (69.8, -11.2, 25.2), (64, -4, 25.4), (52, 10, 25.6), (43.5, 15.5, 27), (40.7, 17.6, 29), (40.7, 18.35, 33)], 1.0)], connects=["motor_front_left", "main_board"])
wire("w_motor_right", [path([(27, 9.9, 20), (27.2, 11.2, 22.4), (29, 9.8, 24.2), (37, -2, 24.6), (43, -8, 26.5), (44, -8.3, 33)], 1.0)], connects=["motor_rear_right", "main_board"])
LEAD = ([(31, -26.4, 52), (32, -28.0, 50), (33.4, -27.8, 46.4), (37.4, -24.4, 45.4), (40, -20.8, 45)],                  # from the cell to the plug pair
        [(41.4, -1.2, 42.6), (44.2, -1.6, 41), (45.9, -5, 39.1), (45.9, -23.0, 39.1), (46.6, -25.2, 39.1), (49.4, -25.3, 38.2), (50.6, -24.5, 37.2)])      # from there to J12
wire("w_battery", [path([(x, y, z + dz) for x, y, z in q], 0.65) for q in LEAD for dz in (0, 1.35)], mass=1.0, connects=["battery", "plug_J12_battery"],
     note="lead of the cell and a short extension with an inline XH plug pair; 2 wires of dia 1.3 one above the other")
wire("w_thermistor", [path([(35.35, -21.0, 69.5), (34.9, -21.0, 66), (34.9, -21.0, 52.4), (36.0, -21.0, 49.6), (39, -21.4, 49.4), (43.9, -20.7, 47.0), (44.3, -10, 45.4), (43.6, -5, 40), (38.2, -3.4, 36.6), (38.2, -3.4, 34.6)], 0.4)], connects=["thermistor", "main_board"])
wire("w_switch", [path([(SWX, SWY, 19.3), (52, SWY - 0.2, 22.6), (62, -12.4, 26.4), (66.98, -11.3, 28.4), (66.98, -11.3, 33.0)], 0.8)], mass=0.6, connects=["slide_switch", "main_board"])
wire("w_cliff_front_left", [path([(77.8, 15, 10.4), (74, 15.4, 9.4), (64.6, 17.4, 9.2), (60.2, 19.9, 12), (60.0, 20.0, 24), (57, 19.4, 26.6), (38, 19.4, 26.8), (32, 20.4, 28.4), (29.4, 21.3, 29.8)], 0.6)], connects=["cliff_front_left", "plug_J3_cliff_left"])
wire("w_cliff_rear_left", [path([(16, 16, 11), (16, 19.6, 18), (20, 20.3, 23), (26, 20.4, 28.2), (28.4, 21.3, 29.8)], 0.7)], connects=["cliff_rear_left", "plug_J3_cliff_left"])
wire("w_cliff_front_right", [path([(77.8, -15, 10.8), (74, -15.2, 12), (62, -19.6, 22.4), (40, -20.3, 25), (30, -20.6, 27.8), (26.4, -21.3, 29.8)], 0.6)], connects=["cliff_front_right", "plug_J4_cliff_right"])
wire("w_cliff_rear_right", [path([(16, -16, 11), (16, -19.8, 20), (20, -20.4, 24), (23.6, -20.6, 28.4), (24.4, -21.3, 29.8)], 0.7)], connects=["cliff_rear_right", "plug_J4_cliff_right"])
wire("w_tof", [path([(79.9, -9.4, 23.4), (78.4, -11.6, 23.4), (72, -12.8, 24.6), (64, -14.0, 25.4), (56, -19.2, 27.4), (52.6, -21.3, 29.8)], 0.85)], connects=["tof", "plug_J2_tof"])
wire("w_dock_left", [path([(13.6, 3.2, 5.8), (13.6, 3.2, 9.6), (13.6, 5.0, 13), (14.2, 10, 20.4), (24, 13, 23.6), (36.7, 13.3, 27), (36.7, 13.32, 33.0)], 0.6)], connects=["dock_screw_left", "main_board"])
wire("w_dock_right", [path([(13.6, -3.2, 5.8), (13.6, -3.2, 9.6), (13.6, -2.6, 13), (14.2, 1, 21), (24, 6, 25.6), (39.3, 11, 28.4), (39.3, 13.32, 33.0)], 0.6)], connects=["dock_screw_right", "main_board"])
wire("w_audio", [box(70.0, AUX, -7.5, 13.0, 34.7, 37.4)], mass=1.0, connects=["audio", "main_board"])
SPKW = [(75.0, -8.4, 32.0), (74.6, -9.5, 37.2), (72.0, -10.2, 37.5), (64.4, -10.2, 37.4), (62, -9, 38.6), (54, -6, 39.2), (50.6, 1.5, 39.4), (43.5, 2.2, 39.0), (36.5, 6.8, 38.6), (24.3, 8, 39.0), (22.8, 8, 41), (22.8, 8, 51.0), (18.4, 6, 54.4)]
wire("w_speaker", [path(SPKW, 0.8)], connects=["audio", "speaker", "speaker_lid"])
wire("w_servo_lift", [path([(59.8, -9.4, 14.0), (61.3, -9.8, 16), (61.3, -10.0, 22.4), (56, -7, 24.8), (46, -1.6, 27.4), (44.25, -0.2, 29.6), (44.25, -0.2, 33.0)], 0.9)], mass=1.0, connects=["lift_servo", "main_board"])

# ================================================================ outer shapes
HW = HULL_W
HULL_LOW = [list(p) for p in HULL]
HULL_LOW[0][1] = HULL_LOW[-1][1] = 0.0                                          # the block runs on downwards; the other cuts trim it
HULL_LOW[-2][0] = HULL_LOW[-1][0] = 75.0
HULL_LOW[-2][1] = HULL[3][1] + (HULL[4][1] - HULL[3][1]) * (75 - HULL[3][0]) / (HULL[4][0] - HULL[3][0])
def hull_profile(d): return inset(HULL_LOW, d)
def plan(d, z0=-20.0, z1=130.0):
    """rounded plan of the back, d inside the skin"""
    w = HW - d; return rprism("XY", [[d, -w, HULL_RPLAN - d], [95, -w], [95, w], [d, w, HULL_RPLAN - d]], z0, z1, 0.05)
def hull(d=0.0):
    """the whole back, d inside its outer skin"""
    return rprism("XZ", hull_profile(d), -(HW - d), HW - d, HULL_RSIDE - d, only=[[-1, 60, 20, 100]])
def hull_z(x, d=0.0):
    """height of the top line of the back at x, d inside the skin"""
    q = [p for p in round_poly(hull_profile(d), 64)]
    e = [(a, b) for a, b in zip(q, q[1:] + q[:1]) if min(a[0], b[0]) <= x <= max(a[0], b[0]) and abs(a[0] - b[0]) > 1e-9]
    return max(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in e)

LIP = polar(60, LIP_DEG)
CHK = (48.3, 51.12)                                                           # the edge leaves the cheek disc here and runs to the arm hub
FENDX, HUBR = 46.0, 6.3                                                        # front end of the chassis fender; edge round the arm hub
def front_cut(s):
    """everything in front of the side edge of the back: disc of the cheek, arm hub, front of the fender"""
    a, b = s * 26.0, s * 60.0
    return [ycyl(PX, PZ, a, b, COVER_R), ycyl(LP[0], LP[1], s * 29.2, b, HUBR),
            xz([[PX, PZ], LIP, [140, 140], [140, 45], [LP[0], 45], [45.95, 43.13], list(CHK)], a, b),
            xz([[LP[0], 45.2], [140, 45.2], [140, -30], [FENDX, -30], [FENDX, LP[1] - 4.8], [LP[0], LP[1]], [45.95, 43.13]], s * 29.2, b)]
# foot of the cheek with 0.3 around it: neither cover nor chassis may stand here
BEAR_R = 6.4                                                                   # and the round end of the cheek about the lift pivot
CHEEK_FREE = [[42.2, 36.2], [42.2, 37.2], [47.5, 51.4], [60, 60], [95, 60], [95, 36.2]]

# chest: rounded front of the chassis; its upper end is the neck plate of HEAD
CHEST_R = 4.5
CHEST_PTS = [[30, -20], [87, -20], [87, 34, 9], [78.96, DECK_Z1, 7], [30, DECK_Z1]]
CHEST_OUT = rprism("XZ", CHEST_PTS, -TO, TO, CHEST_R)
SLOPE = (DECK_Z1 - 34) / (87 - 78.96)
CHEST_IN = rprism("XZ", [[40, -20], [85, -20], [85, 33.09, 7], [85 - (60 - 33.09) / SLOPE, 60], [40, 60]], -TI, TI, 4.0)
FLOOR = [[0, 13.5, 6], [7.5, 6, 6], [87, 6, 3], [87, 60], [0, 60]]
def tub_plan(d): return rprism("XY", [[d, -(TO - d), 7 - d], [60, -(TO - d)], [60, TO - d], [d, TO - d, 7 - d]], -20, 130, 0.05)

fender_side = [[-1, FL(-1)], [FENDX, FL(FENDX)], [FENDX, RIM], [-1, RIM]]
tub = [isect(tub_plan(0), xz(FLOOR, -40, 40), box(-1, 60, -30, 30, 0, RIM)),
       isect(CHEST_OUT, xz(FLOOR, -40, 40), xz([[55, 0], [90, 0], [90, 50], [CHR, 50], [CHR, CHZ], [55, CHZ]], -30, 30)),      # rounded from CHR on; a tongue of the neck plate closes its middle
       box(55, CHR, -TO, TO, 30, CHZ)]                                          # straight walls under the neck plate
fenders = isect(plan(0), xz(fender_side, -40, 40))

# ================================================================ chassis
def cav_fender(d, z1, x1=42.4): return isect(plan(d), xz([[-1, FL(-1) + 1.6], [x1, FL(x1) + 1.6], [x1, z1], [-1, z1]], -40, 40))
cavity = [isect(tub_plan(2.0), xz([[2, 14.33], [8.33, 8], [100, 8], [100, 60], [2, 60]], -40, 40)),
          isect(CHEST_IN, box(44, 90, -30, 30, 8, 60)), cav_fender(SKIN, 60)]
# inner lip that centres the rear cover: both rear corners, and the right side in front of the cover screw. Not behind the antenna
def rim_lip(s, d0, d1, z0, z1, y0=13.5, x1=8.5):
    r = [HULL_RPLAN - d for d in (d0, d1)]; t = [math.pi / 2 * i / 10 for i in range(11)]; c = (HULL_RPLAN, HW - HULL_RPLAN)
    a = [[d0, y0]] + [[c[0] - r[0] * math.cos(q), c[1] + r[0] * math.sin(q)] for q in t]
    b = [[d1, y0]] + [[c[0] - r[1] * math.cos(q), c[1] + r[1] * math.sin(q)] for q in t]
    return isect(xy(mirror(a + b[::-1], s), z0, z1), box(-1, x1, -40, 40, z0, z1))
lips = [rim_lip(s, *q) for s in (1, -1) for q in ((1.9, 3.4, 34.0, 36.8), (2.2, 3.4, 36.7, 38.8))]      # they end at X 8.5: the cover still has to slide
lips += [box(17.5, 27.4, -(HW - 1.9), -(HW - 3.4), 34.0, 36.8), box(20.0, 24.4, -(HW - 2.2), -(HW - 3.4), 36.7, 38.2)]
# USB socket: a tidy tunnel from the skin to the board edge; its roof belongs to the rear cover
UX0, UX1, UZ0, UZ1 = 28.9, 42.4, 32.2, 39.9
usb = [xz([[UX0 - 1.2, FL(UX0 - 1.2) + 0.2], [43.2, FL(43.2) + 0.2], [43.2, UZ0], [UX0 - 1.2, UZ0]], -23.2, -30.4),
       box(UX0 - 1.2, UX0, -23.2, -30.4, 30, 36.9), box(UX1, UX1 + 1.2, -19.7, -30.4, FL(UX1) + 0.4, 36.2),
       box(31.5, 43.2, -19.7, -23.4, 31.0, UZ0), box(31.5, 43.2, -19.7, -20.5, 31.0, 36.9)]
USB_HOLE = box(30.9, 40.4, -19, -21, 34.25, 38.15)                             # the socket itself
# rear tongues of the board: slot Z 33.0..35.0, 39.5 between the cheeks
tongues = []
for s in (1, -1):
    tongues += [box(11.6, 12.9, s * 13.1, s * 23.0, 31.75, 36.2), box(12.8, 13.9, s * 13.1, s * 19.1, 31.75, BZ0), box(12.8, 13.9, s * 13.1, s * 19.1, 35.02, 36.2),
                box(11.6, 13.9, s * 19.75, s * 23.0, 24, 36.2), yz(mirror_yz([[13.1, 31.9], [19.9, 31.9], [19.9, 25.1]], s), 11.6, 12.8)]
def board_post(px, y, z0, zmin):                                              # dia 4.9 up to the board, on a block with a 45 degree underside
    s = 1 if y > 0 else -1; y0 = abs(y) - 2.45
    return [zcyl(px, y, z0 + 0.5, BZ0, 2.45), wedge(px - 2.45, px + 2.45, s, y0, z0, 30.6, TI + 0.2, zmin)]
posts = board_post(68.51, 16.79, 25.6, 23.0) + board_post(68.39, -16.98, 25.6, 23.0)      # 0.4 over the front motor on its way in
TRAY = ((38.1, 18.7, 21.6), (63.4, 18.7, 23.9), (38.0, -16.6, 21.6))           # board_tray screws x, y, seat z
tray_boss = [wedge(35.8, 40.4, 1, 16.6, 15.6, 20.4), box(61.2, 65.8, 16.6, 21.6, 19.4, 22.7), box(35.6, 40.2, -19.0, -14.2, 7.9, 20.4)]      # the second one hangs over the shaft of the front motor on its way in
axle_boss = [ycyl(XF, ZF, -19.45, -21.6, 3.4), ycyl(XR, ZR, 19.45, 21.6, 3.4), ycyl(XF, ZF, -23.3, -24.1, 3.2), ycyl(XR, ZR, 23.3, 24.1, 3.2)]      # 0.1 beside the motor on its way in; thrust ring for the free wheel
motor_pads = [box(x - 6.2, x + 6.2, k * MF, k * 21.6, z - 5.3, z + 5.3) for x, z, k in ((XF, ZF, 1), (XR, ZR, -1))]
CRZ = 11.4                                                                     # low cradles: the front motor slides over them
cradle = [box(34.5, 35.8, -7.6, 2.4, 7.9, CRZ), box(59.4, 60.7, -6.5, 3.4, 7.9, CRZ), box(64.1, 65.4, 3.4, 8.4, 7.9, CRZ)]      # open along Y: servos of different height slide until the horn is right
switch_pocket = [box(SWX - 8.0, SWX - 6.75, -21.6, -13.7, 7.9, CRZ), box(SWX + 6.75, SWX + 8.0, -21.6, -19.6, 7.9, CRZ)]      # glued in; the front rib is short: the encoder passes beside it
magnet_boss = [xcyl(s * 15, MGZ, 1.9, 3.8, 3.8) for s in (1, -1)]
collars = [box(x - 4.6, x + 4.6, y - 6.8, y + 6.8, 6.0, 8.6 if x > 50 else 8.0) for _, x, y in CLIFF]
for _, x, y in CLIFF:                                                          # two hooks over the ends of each sensor: pushed up against them its face is at Z 4
    x0 = x + 0.5 if x > 50 else x - 1.3
    collars += [q for s in (1, -1) for q in (box(x0, x0 + 2.6, y + s * 5.4, y + s * 6.8, 6.0, 12.3), box(x0, x0 + 2.6, y + s * 4.2, y + s * 6.8, 11.0, 12.3))]
CP0, CP1 = CSX - 2.2, CSX + 2.2                                               # posts for the side screws of the rear cover
cover_post = [xz([[CP0, FL(CP0) + 0.5], [CP1, FL(CP1) + 0.5], [CP1, z], [CP0, z]], s * a, s * b) for s in (1, -1) for a, b, z in ((24.5, 28.9, CSZ + 3.0), (28.7, 30.4, 36.8))]
# front hold-down of the rear cover: noses that its tongues slide under during the last 3 mm
hooks = [xz([[40.4, FL(40.4) + 1], [41.9, FL(41.9) + 1], [41.9, 41.4], [38.4, 41.4], [38.4, 40.0], [40.4, 40.0]], 27.1, 29.0),
         xz([[42.6, 30], [44.9, 30], [44.9, 42.7], [40.5, 42.7], [40.5, 41.4], [42.6, 41.4]], -20.4, -23.4)]
YSX, YSZ = 77.0, 38.0                                                          # screws of the neck yoke, along Y through the cheek foot into the chest wall
hub_fill = [xz([[42.0, FL(42.0) + 0.1], [47.3, FL(47.3) + 0.1], [47.3, 36.2], [42.0, 36.2]], s * 23.0, s * 29.1) for s in (1, -1)]      # closes the gap up to the foot of the cheek, under the arm hub
hub_fill += [xz([[47.2, FL(47.2) + 0.1], [56.0, FL(56) + 0.1], [56.0, 35.0], [47.2, 35.0]], s * 24.5, s * 25.8) for s in (1, -1)]      # curtain behind the foot: hides the board
hub_fill += [xz([[38.0, FL(38) - 0.75], [47.3, FL(47.3) - 0.75], [47.3, FL(47.3) + 0.3], [38.0, FL(38) + 0.3]], 24.4, 25.6)]      # and the pushrod
yoke_boss = [isect(CHEST_OUT, wedge(CHR, 80.0, s, TNG, 35.2, 45, 23.3)) for s in (1, -1)]      # thick upper edge of the chest, holds these screws
# audio module: its left edge stands in a groove of the wall, the rest is glued to the upright plate of board_tray
audio_rib = [wedge(AUX - 1.6, AUX - 0.4, 1, 17.2, 27.4, 31.0, 21.6), wedge(AUX + 5.4, AUX + 6.6, 1, 17.8, 30.1, 34.4, 21.6)]
# ToF: its ears lie on ledges and are pushed forward against ribs of the front wall; the slope of the ribs sets the 4 degrees
def tof_front(z): return TOFX - 0.4 - math.tan(math.radians(4)) * (z - TOFZ) + 0.05      # front face of the ears at height z
TZ = TOFZ - 0.15                                                               # ledge
tof_seat = [xz([[85.2, TZ + 4.4], [tof_front(TZ + 4.4), TZ + 4.4], [tof_front(TZ), TZ], [79.2, TZ], [79.2, TZ - 1.0], [85.2, TZ - 7.0]], s * 12.1, s * y1) for s, y1 in ((1, 14.5), (-1, 17.9))]
j2_bulge = [yz([[-23.2, 28.2], [-23.9, 28.9], [-23.9, 34.5], [-23.2, 34.5]], 47.0, 59.7)]      # wall round the J2 plug, 0.5 beside the track

cuts = [box(UX0, UX1, -23.0, -40, UZ0, 45), USB_HOLE,
        box(46.3, 66.3, -20, -30, 34.5, 60),                                   # notch for J12 and J5
        xz([[39.5, 29.4], [46.5, 29.4], [50, 32.6], [53, 33.4], [55.2, 36.5], [56.2, 36.5], [56.2, 60], [39.5, 60]], 20, 24.4), xz([[39.5, 32.1], [45.0, 32.1], [47.0, 33.2], [47.0, 60], [39.5, 60]], 24.3, 26.6), ycyl(LP[0], LP[1], 20, 26.4, 5.0),                       # notch for the crank
        box(40.5, 57.4, 20, 22.2, 9.5, 60),                                      # pushrod, screw of the lift horn
        box(48.2, 58.5, -20, -22.7, 29.3, 60), box(21, 31.0, -20, -22.9, 29.3, 34.4), box(25, 35.0, 20, 22.9, 29.3, 34.4)]      # J2, J4, J3
cuts += [q for s in (1, -1) for q in (xz(CHEEK_FREE, s * 25.8, s * 29.2), ycyl(LP[0], LP[1], s * 25.8, s * 29.2, BEAR_R))]
for x, z, s in ((XF, ZF, 1), (XR, ZR, -1)):                                    # driven axle + M1.6 motor screws
    cuts += [ycyl(x, z, s * 20, s * 27, 2.3)] + [ycyl(x + dx, z, s * 20, s * 27, 1.0) for dx in (-4.5, 4.5)] + [ycyl(x + dx, z, s * 22.4, s * 27, 1.7) for dx in (-4.5, 4.5)]
cuts += [ycyl(XF, ZF, -17.5, -24.3, 1.25), ycyl(XR, ZR, 17.5, 24.3, 1.25)]
cuts += [box(x - 3.3, x + 3.3, y - 5.5, y + 5.5, 3.0, 11.05) for _, x, y in CLIFF]
cuts += [box(SWX - 4.2, SWX + 4.2, SWY - 2.35, SWY + 2.35, 3, 9)]              # switch lever slot, centred on the switch
cuts += [box(35.8, 59.4, -13.4, 11.2, 7.8, 8.2), box(59.3, 64.1, 3.5, 8.3, 7.8, 8.2)]      # bed of the lift servo: a 12.4 wide body fits under the tray
cuts += [box(66.6, 79.4, -10.2, -3.4, 7.2, 9), box(75.0, 79.4, -19.7, -3.4, 8.0, 9)]       # encoder board of the front motor, and its way in
dock_boss = [zcyl(DX, s * DY, 7.9, 9.0, 2.8) for s in (1, -1)]                 # 3 mm of thread for the dock screws
cuts += [box(20.6, 33.4, 2.5, 9.9, 7.7, 9.2)]                                   # a little air under the encoder of the rear motor
cuts += [zcyl(DX, s * DY, 5, 9.2, 1.25) for s in (1, -1)] + [zcyl(LEAD0[0], s * LEAD0[1], 5, 9, 0.7) for s in (1, -1)]
cuts += [xcyl(s * 15, MGZ, 0.7, 4.0, 2.6) for s in (1, -1)]
TWZ = TOFZ - 1.6                                                               # ToF window
cuts += [yz([[-4.2, TWZ - 3.2, 1.6], [4.2, TWZ - 3.2, 1.6], [4.2, TWZ + 3.2, 1.6], [-4.2, TWZ + 3.2, 1.6]], 84.0, 90), xcyl(*MIC, AUX + 5.3, 85.5, 2.35), xcyl(*MIC, 85, 88, 1.0)]
cuts += [box(70.0, 78.2, -19.39, 19.39, 38.75, 41), box(70, 78.2, -TNG, TNG, CHZ, 50)]      # room over the upper edge of the audio module; the tongue of the neck plate
cuts += [zcyl(68.51, 16.79, 26.2, 34, 0.85), zcyl(68.39, -16.98, 26.2, 34, 0.85)]
cuts += [zcyl(x, y, z - 5.2, z, 0.85) for x, y, z in TRAY]
cuts += [ycyl(CSX, CSZ, s * 23.8, s * 30, 0.85) for s in (1, -1)]
cuts += [ycyl(YSX, YSZ, s * 19.0, s * 24, 0.85) for s in (1, -1)]

printed("chassis", tub + [fenders], cavity + front_cut(1) + front_cut(-1), color=C["dark"],
        add_after=lips + usb + tongues + posts + tray_boss + axle_boss + motor_pads + cradle + switch_pocket + magnet_boss + dock_boss + collars + cover_post + hooks
                  + hub_fill + yoke_boss + audio_rib + tof_seat + j2_bulge,
        sub_after=cuts)

# ---------------------------------------------------------------- board tray: clamps the lift servo, carries the audio module
printed("board_tray", [box(36.4, 63.6, -8.8, 16.6, 20.4, 21.6), box(36.4, 57.4, -13.2, -8.7, 20.4, 21.6), box(35.7, 40.5, 8, 21.1, 20.4, 21.6), box(35.6, 40.4, -19.1, -8, 20.4, 21.6), box(61.0, 65.8, 10, 21.1, 22.7, 23.9)]
        + [box(62.2, 63.6, -8.8, 16.6, 20.4, 23.9), box(62.2, AUX - 0.3, -8.8, 13.6, 22.7, 23.9), box(AUX - 1.5, AUX - 0.3, -8.8, 13.6, 22.7, 28.4)],
        [zcyl(x, y, 20, 25, SCL) for x, y, z in TRAY], color=C["inner"])

# ================================================================ rear cover
T = 0.1                                                                       # overlap of the inner structure with the skin
inner = lambda *q: isect(hull(SKIN - T), *q)
def socket(x, z, *tail):
    """solid between bay and head: front wall of the bay, 45 degree underside from x = 36.5 up to the point (x, z) on the socket"""
    return [[52, 84], [CX1 + 1.5, 84], [CX1 + 1.5, 41.1], [CX1 + 2.7, 41.1], [CX1 + 2.7, z - (x - CX1 - 2.7)], [x, z], *tail, [52, 61.5]]
BX0, BX1 = CX0 - 0.5, CX1 + 1.5                                               # bay for the cell
EW0, EW1 = CY1 + 0.5, CY1 + 2.0                                               # its end walls |Y|
LX0, LX1 = 25.7, BX0                                                          # wall of speaker_lid
SLX, SLY = 22.8, 21.0                                                          # its screws
# left of the middle it ends at 186 deg: camera cable and wires hang down behind the head there; right of it at 205 deg: room for the inline plug of the battery
cov = [inner(xz(socket(*polar(RS, 186)), 1.5, 24.6)), inner(xz(socket(*polar(RS, 205)), -26.0, 1.5))] \
      + [inner(xz(socket(42.0, 56.7), 24.5, EW1)), inner(xz(socket(42.0, 56.7), -25.9, -EW1))]
for s in (1, -1):
    cov += [inner(box(LX1 + 0.2, LX1 + 1.7 if s < 0 else CX1 + 2, s * EW0, s * EW1, 41.1, 90)),      # end wall; on the right only a post: the lead of the cell passes here
            inner(box(LX0 - 0.2, LX1 + 1.7, s * 26.3, s * 32, 42.2, 90)), inner(box(LX0 - 1.6, LX0 - 0.2, s * 24.4, s * 32, CSZ + 3.2, 90)),
            box(SLX - 2.2, LX0 - 0.2, s * (SLY - 2.3), s * (SLY + 2.4), 41.3, 50), inner(box(SLX - 2.2, LX0 - 0.2, s * (SLY - 2.3), s * 32, CSZ + 3.2, 50))]      # boss of the speaker_lid screw, above the cover posts
    # closed rim round the cheek and the arm hub: the skin does not end as an open edge
    cov += [inner(arc_band(PX, PZ, COVER_R - 0.3, 18.0, 126, 231, s * 26.1, s * 31)), inner(xz([[46.6, 50.6], [49.5, 50.6], [46.2, 43.0], [44.0, 42.6]], s * 29.2, s * 31), box(40, 60, -40, 40, RIM, 90)),
            inner(arc_band(LP[0], LP[1], 6.0, 7.8, 128, 200, s * 29.2, s * 31), box(40, 60, -40, 40, RIM, 90))]
    cov += [inner(box(LX1 + 0.2, 46.2, s * EW0, s * 31, 72.5, 90))]                 # solid shoulder beside the lid
    cov += [inner(box(LX0 - 1.6, LX1 + 0.3, s * 22.9, s * 31, 74.8, 90))]
    cov += [inner(ycyl(CSX, CSZ, s * 29.1, s * 31, 3.9))]                       # screw boss
cov += [inner(box(36.4, 40.2, 27.7, 31, 38.4, 39.8)),                              # left tongue
        inner(box(UX0 - 0.3, 43.3, -26.9, -31, UZ1, UZ1 + 1.2)), box(36.7, 42.3, -19.7, -27.0, UZ1, UZ1 + 1.2),      # roof of the USB tunnel; its front edge is the right tongue
        box(36.7, 42.3, -19.7, -20.5, 37.1, UZ1 + 0.1), box(UX0 - 1.2, UX0, -26.9, -30.3, 37.1, UZ1 - 0.2)]
# sound duct from the speaker to the grille: closed towards the inside of the body
DS, DW = 13.0, 11.6                                                            # half height along the speaker front, half width
(dx0, dz0), (dx1, dz1) = spk(-DS, 0.5), spk(DS, 0.5)
front_half = xz([spk(-40, 0.5), spk(40, 0.5), spk(40, 60), spk(-40, 60)], -30, 30)      # duct ends 0.5 in front of the baffle: 1 mm foam ring
lo = spk(-11.4, 1.9)                                                           # its floor falls 45 degrees towards the skin: no support
lo1 = spk(-DS, (lo[1] - lo[0] - 1.7 - (spk(-DS, 0)[1] - spk(-DS, 0)[0])) / (math.sin(SK) + math.cos(SK)))
duct_in = [[dx0, dz0], lo1, [lo1[0] - 20, lo1[1] - 20], [lo1[0] - 20, dz1 + 20], [dx1 - 20, dz1 + 20], [dx1, dz1]]
cov += [inner(front_half, xz(duct_in, s * DW, s * (DW + 1.2))) for s in (1, -1)]
cov += [inner(xz([spk(-11.4, 0.5), lo, [lo[0] - 20, lo[1] - 20], [lo[0] - 20, lo[1] - 21.7], lo1, [dx0, dz0]], -DW - 0.1, DW + 0.1)),
        inner(front_half, xz([[dx1 + 3, dz1 - 3], [dx1 - 20, dz1 + 20], [dx1 - 20, dz1 + 18.3], [dx1 + 3, dz1 - 4.7]], -DW - 0.1, DW + 0.1))]

# battery lid: drops into a pocket on the top of the back; dark strip, one screw deep in the strip
BLX0, BLX1, BLY = 26.1, 42.2, 26.5
LSX = 37.4                                                                     # its screw
def lid_plan(g): return [[BLX0 - g, -BLY - g, 3.4 + g], [BLX1 + g, -BLY - g, 3.4 + g], [BLX1 + g, BLY + g, 3.4 + g], [BLX0 - g, BLY + g, 3.4 + g]]
STRIP = [28.7, 40.2, 13.0]
def strip_plan(g): return [[STRIP[0] - g, -STRIP[2] - g, 5.7 + g], [STRIP[1] + g, -STRIP[2] - g, 5.7 + g], [STRIP[1] + g, STRIP[2] + g, 5.7 + g], [STRIP[0] - g, STRIP[2] + g, 5.7 + g]]
LIDZ = 76.2                                                                    # flat underside of the lid, 0.6 over the cell (thin foam)
STZ = round(hull_z(STRIP[0]) - 1.2, 2)                                         # flat underside of the strip
def lid_side(g):
    """side view of the lid (g = gap round it): flat underside, slope at the front parallel to the head socket"""
    x = lambda z: 40.2 + (z - LIDZ) * 2.0 / 2.3 + 1.325 * g
    return [[BLX0 - 1, LIDZ - g / 2], [x(LIDZ - g / 2), LIDZ - g / 2], [BLX1 + g, LIDZ + (BLX1 + g - x(LIDZ)) * 1.15], [BLX1 + g, 100], [BLX0 - 1, 100]]
LSZ = round(hull_z(LSX) - 1.6, 2)                                             # seat of the screw head: on the strip, its top just under the surface
PLY = -7.0                                                                     # the corner opening of the bay goes to here: a plug pair 8 x 6 x 18 turns through it
GRZ = 60.0                                                                     # speaker grille: 5 slots on the rear slope
grille = [yz([[-10 + abs(i) * 1.2, GRZ + i * 3.6 - 0.8, 0.75], [10 - abs(i) * 1.2, GRZ + i * 3.6 - 0.8, 0.75], [10 - abs(i) * 1.2, GRZ + i * 3.6 + 0.8, 0.75], [-10 + abs(i) * 1.2, GRZ + i * 3.6 + 0.8, 0.75]], -5, 13.5) for i in (-2, -1, 0, 1, 2)]
cov_cut = [ycyl(PX, PZ, -26.1, 26.1, RS), xz([[PX, PZ], LIP, [140, 140], [140, 30], [PX, 30]], -26.2, 26.2)] + front_cut(1) + front_cut(-1) + [q for s in (1, -1) for q in (xz(CHEEK_FREE, s * 25.8, s * 29.2), ycyl(LP[0], LP[1], s * 25.8, s * 29.2, BEAR_R))]
cov_cut += [box(BX0, BX1, -EW0, EW0, 41.1, LIDZ), box(28.9, CX1 + 0.6, -EW0 + 1, -30.0, 41.1, 72),             # bay; window of the lead in its right end
            xz([[CX1 - 1, 41.1], [CX1 + 2.7, 41.1], [CX1 + 2.7, 51.2], [CX1 + 3.5, 52.0], [CX1 - 1, 52.0]], PLY, -29.9), box(BX1 - 0.2, 37.25, -23.2, -18.8, 69.0, 90), box(BX1 - 0.2, 36.2, -22.0, -20.0, 50, 70),      # corner opening for the lead and its plug; thermistor and its wires
            isect(xy(lid_plan(0.2), 70, 100), xz(lid_side(0.2), -40, 40)), zcyl(LSX, 0, 72.4, 90, 0.85)]
cov_cut += [box(UX0, UX1, -28, -40, 30, UZ1), USB_HOLE] + grille
for s in (1, -1): cov_cut += [zcyl(SLX, s * SLY, 40, 46.5, 0.85), ycyl(CSX, CSZ, s * 28, s * 40, SCL), ycyl(CSX, CSZ, s * 30.5, s * 40, 2.25)]
printed("rear_cover", [isect(hull(), box(-1, 80, -40, 40, RIM, 100))], [hull(SKIN)], color=C["body"], add_after=cov, sub_after=cov_cut)

printed("battery_lid", [isect(hull(), xy(lid_plan(0), 70, 100), xz(lid_side(0), -40, 40))], [xy(strip_plan(0.2), STZ - 0.1, 100), zcyl(LSX, 0, 60, 90, SCL)], color=C["body"])
printed("battery_strip", [isect(hull(), xy(strip_plan(0), STZ, 100))], [zcyl(LSX, 0, 70, 90, SCL), zcyl(LSX, 0, LSZ, 90, 2.15)], color=C["strip"], note="glued into the lid: the dark touch bar; the black screw head lies flush in it")

# ---------------------------------------------------------------- speaker lid: rear wall and floor of the battery bay, with the sealed chamber on its back
CUZ0, CUZ1, CUY = 49.0, 73.4, 16.0
def on_front(z, d): return [spk((z - SC[1] - d * math.sin(SK)) / math.cos(SK), d)[0], z]
LTOP = round(hull_z(LX0, SKIN) - 0.3, 2)
behind = xz([spk(-40, -4.4), spk(40, -4.4), spk(40, -40), spk(-40, -40)], -30, 30)
pegs = [isect(xcyl(8.3 * math.cos(math.radians(a)), spk(8.3 * math.sin(math.radians(a)), 0)[1] - 1.6, 5, LX0 + 0.1, 1.4), behind) for a in (90, 210, 330)]
printed("speaker_lid", [yz([[-26.0, UZ1], [26.0, UZ1], [26.0, 74.5], [22.7, 74.5], [21.0, LTOP], [-21.0, LTOP], [-22.7, 74.5], [-26.0, 74.5]], LX0, LX1), box(LX0, CX1 + 2.6, -26.0, 1.5, UZ1, UZ1 + 1.2), box(LX0, 35.5, 1.4, 26.0, UZ1, UZ1 + 1.2)]
        + [box(BX1, CX1 + 2.7, PLY - 0.3, -25.7, UZ1 + 1.1, 43.0)]                      # threshold in the corner opening: the cell does not show from the front
        + [box(SLX - 2.5, LX0 + 0.5, s * (SLY - 2.4), s * (SLY + 2.4), UZ1, UZ1 + 1.2) for s in (1, -1)]
        + [isect(xz([[LX0 + 0.1, CUZ0], on_front(CUZ0, 0), on_front(CUZ1, 0), [LX0 + 0.1, CUZ1]], -40, 40), yz([[-CUY, CUZ0, 3], [CUY, CUZ0, 3], [CUY, CUZ1, 3], [-CUY, CUZ1, 3]], 0, 40))],
        [isect(xz([[LX0, CUZ0 + 1.4], on_front(CUZ0 + 1.4, -1.6), on_front(CUZ1 - 1.4, -1.6), [LX0, CUZ1 - 1.4]], -40, 40), yz([[-CUY + 1.4, CUZ0 + 1.4, 1.6], [CUY - 1.4, CUZ0 + 1.4, 1.6], [CUY - 1.4, CUZ1 - 1.4, 1.6], [-CUY + 1.4, CUZ1 - 1.4, 1.6]], 0, 40)),
         spk_cyl(1, -3, 10.4)],
        color=C["inner"], add_after=pegs, sub_after=[zcyl(22.8, 8, 48, 51, 0.95)] + [zcyl(SLX, s * SLY, 39, 43, SCL) for s in (1, -1)])

# ================================================================ wheels and tracks
G0, G1 = RIB_Y - TREAD["groove_width"] / 2, RIB_Y + TREAD["groove_width"] / 2
DRIVEN = ("front_left", "rear_right")
def wheel(nm, x, z, k):
    drive, r = nm in DRIVEN, z - TT - 0.05
    hub = 0.42 * r; gd, gb = TREAD["groove_depth"], TREAD["groove_bottom"] / 2
    face = TY1 - 1.8                                                           # recessed face between rim and hub, like Vector's wheels
    printed("wheel_" + nm, [ycyl(x, z, k * TY0, k * TY1, r)],
            [ycyl(x, z, k * G0, k * G1, r + 1), ycyl(x, z, k * face, k * 40, r - 1.8)], group="wheel", color=C["wheel"], holds=["motor_"],
            add_after=[dict(cone=[[x, k * G0, z], [x, k * (RIB_Y - gb), z], r, r - gd]), ycyl(x, z, k * (RIB_Y - gb), k * (RIB_Y + gb), r - gd),
                       dict(cone=[[x, k * (RIB_Y + gb), z], [x, k * G1, z], r - gd, r]), ycyl(x, z, k * TY0, k * (TY1 - 0.4), hub)],
            sub_after=[isect(ycyl(x, z, k * 20, k * 31.6, 1.55), box(x - 3, x + 3, k * 20, k * 32, z - 3, z + 1.05)), ycyl(x, z, k * (TY1 - 1.0), k * 40, 2.2)] if drive else [ycyl(x, z, k * 20, k * 40, 1.65), ycyl(x, z, k * 30.0, k * 40, 3.2)])
wheel("front_left", XF, ZF, 1); wheel("front_right", XF, ZF, -1); wheel("rear_left", XR, ZR, 1); wheel("rear_right", XR, ZR, -1)
for nm, s in (("track_left", 1), ("track_right", -1)):
    w, wt, n = TREAD["rib_width"] / 2, TREAD["rib_tip"] / 2, 6; hs = TREAD["rib_height"] / n; yw = [wt + (w - wt) * i / (n - 1) for i in range(n)] + [w + 0.1]      # 45 degree flanks as steps of 0.2, one per printed layer
    ring = lambda h, y0, y1: xz(belt(-TT - h), s * (RIB_Y + y0), s * (RIB_Y + y1))
    bought(nm, [xz(belt(0), s * TY0, s * TY1)], 6.0, um=True, group="wheel", color=C["track"], sub=[xz(belt(-TT), s * 20, s * 40)],
           add_after=[xz(belt(-TT + 0.05), s * (RIB_Y - w), s * (RIB_Y + w))], sub_after=[ring(n * hs, -wt, wt)] + [ring((n - i - 1) * hs, k * yw[i], k * yw[i + 1]) for i in range(n) for k in (1, -1)])
def closed_len(p): return sum(math.dist(a, b) for a, b in zip(p, p[1:] + p[:1]))
PATH_LEN = closed_len(belt(-TT, 200))                                          # inner length of the track as modelled
PITCH = {k: round(z - TT + TT / 2, 2) for k, z in (("front", ZF), ("rear", ZR))}      # wheel radius + half the track

# ================================================================ screws (tip direction, length under the head)
for dx, q in ((-4.5, "a"), (4.5, "b")):
    screw("motor_fl_" + q, (XF + dx, 22.4, ZF), (0, -1, 0), 3, "M1.6", ["motor_front_left", "chassis"], bears="chassis")
    screw("motor_rr_" + q, (XR + dx, -22.4, ZR), (0, 1, 0), 3, "M1.6", ["motor_rear_right", "chassis"], bears="chassis")
screw("idler_front_right", (XF, -30.0, ZF), (0, 1, 0), 12, "M3", ["chassis", "wheel_front_right"])
screw("idler_rear_left", (XR, 30.0, ZR), (0, -1, 0), 12, "M3", ["chassis", "wheel_rear_left"])
for x, y, z in TRAY: screw(f"tray_{int(x)}_{'L' if y > 0 else 'R'}", (x, y, z), (0, 0, -1), 5, "M2", ["chassis", "board_tray"])
for s, q in ((1, "L"), (-1, "R")):
    screw("speaker_lid_" + q, (SLX, s * SLY, UZ1), (0, 0, 1), 5, "M2", ["rear_cover", "speaker_lid"])
    screw("cover_" + q, (CSX, s * 30.5, CSZ), (0, -s, 0), 5, "M2", ["chassis", "rear_cover"])
screw("battery_lid", (LSX, 0, LSZ), (0, 0, -1), 6, "M2", ["rear_cover", "battery_lid", "battery_strip"])

# ================================================================ exceptions of my parts (repeated in LAYOUT.md)
exc("wall", "chassis", "0.7 of skin in front of the dock magnets: they must be close to the dock, no load", [-0.1, 2, -18, 18, 16, 22.5], 0.6)
exc("wall", "chassis", "web between motor shaft hole and M1.6 screw head: given by the motor, 9.0 between its holes", [20, 34, -24, -21, 7, 19], 0.45)
exc("wall", "chassis", "web between motor shaft hole and M1.6 screw head: given by the motor, 9.0 between its holes", [66, 80, 21, 24, 11, 23], 0.45)
exc("wall", "chassis", "blind round the USB socket: the plug must come within 1 mm of the board edge; closes the view, no load", [30, 44, -21, -19.5, 30, 37], 0.75)
exc("fit", "chassis|rear_cover", "height: the cover lies on the rim of the chassis, 0.2 of air under the noses", min=0.09)
exc("fit", "rear_cover|speaker_lid", "height: pulled against the walls of the bay by its two screws", min=0.0)
exc("wall", "rear_cover", "blind over the USB socket, as in the chassis", [36, 43, -21, -19.5, 37, 40.2], 0.75)
exc("wall", "battery_strip", "decoration, glued flat into the lid: 1.0 at its rear edge, narrow ring beside the screw head", [28, 41, -13.5, 13.5, 77, 82], 0.6)
exc("fit", "tof|chassis", "pushed against the ribs on purpose: they set the 4 degrees; glued", min=0.0)
exc("fit", "mic_gasket|chassis", "soft tube, slightly pressed", min=0.0)
exc("fit", "speaker|speaker_lid", "rests on three pegs, glued all round", min=0.0)
for q in ("left", "right"): exc("fit", "magnet_%s|chassis" % q, "bought size 5 x 2 is exact, glued", min=0.1)

exc("fit", "chassis|neck_yoke", "length: seam behind the crest of the chest, kept at 0.2; the yoke is screwed", min=0.09)
for q, why in (("main_board", "the USB socket itself, seen through its opening"), ("w_speaker", "black wire behind the USB socket, only without a USB plug"), ("plug_J4_cliff_right", "corner of the plug behind the USB opening, only without a USB plug: black marker"),
               ("battery", "corner of the cell, drawn at its largest size, deep in the 0.6 gap beside the head: black tape"), ("w_battery", "black wire deep in the 0.6 gap beside the head"),
               ("w_servo_lift", "black wire, 0.4 slit under the fender, exactly from the left")):
    EXC.append(dict(check="visible", part=q, max=14 if q == "w_speaker" else 4 if q in ("main_board", "plug_J4_cliff_right") else 3.5 if q == "battery" else 2.5, why=why))

# ================================================================ head and lift (owner HEAD)
R = {}
for n, f in dict(chassis="-Z", board_tray="-Z", rear_cover="-Z", battery_lid="-Z", battery_strip="-Z", speaker_lid="-Z").items(): next(p for p in P if p["name"] == n)["print_down"] = f
for p in P:
    if p["name"].startswith("wheel_"): p["print_down"] = "-Y" if p["name"].endswith("left") else "+Y"      # inner face
if not ARGS.no_head:
    mark = [len(q) for q in (P, S, K, EXC)]
    try:
        import parts_head
        ctx = SimpleNamespace(**{k: globals()[k] for k in ("box cyl xcyl ycyl zcyl path xz yz xy isect rprism arc_band inset mirror mirror_yz sym wedge part bought printed wire plug screw keep exc mv mkstep "
                                                           "G D P S K C CHEST_OUT CHEST_PTS CHEST_R CHR TNG CHEEK_FREE FL TI TO SCL hull hull_z").split()})
        R = parts_head.add(ctx) or {}
    except Exception:
        for q, n in zip((P, S, K, EXC), mark): del q[n:]
        traceback.print_exc(); print("WARNING: parts_head skipped, the layout has no head and no lift", file=sys.stderr)
have = {p["name"] for p in P}

# ================================================================ assembly order (checked: sweeps and driver access)
# move: parts travel together along the offsets (relative to the seated position) down to [0,0,0].
# "into": the move happens on a loose sub-assembly; only these parts are obstacles and nothing is added to the robot yet.
step("Chassis: magnets (glue) from inside, dock screws with washers and ring lugs from below",
     mv("chassis"), mv("magnet_left magnet_right", (8, 0, 45), (8, 0, 0)), mv("dock_screw_left dock_screw_right", (0, 0, -12)))
step("Motors (socket of the encoder board removed, six wires soldered flat). Rear one with the encoder board UP: lowered 10 to the middle, then out to its wall. Front one with the encoder board DOWN: lowered 13.6 behind and 10 beside its place, kept 0.6 above the floor, forward under the board post, out to its wall, down; screws from outside",
     mv("motor_rear_right", (0, 10.05, 45), (0, 10.05, 0.45), (0, 0, 0.45)), mv("motor_front_left", (-13.6, -10.05, 45), (-13.6, -10.05, 0.6), (0, -10.05, 0.6), (0, 0, 0.6)),
     screws=["motor_fl_a", "motor_fl_b", "motor_rr_a", "motor_rr_b"])
step("Bench: lift servo without its rear ear, set to its middle, horn on, its screw; hook the long end of the pushrod into the horn from the chassis side",
     mv("lift_horn", (0, 12, 0), into="lift_servo"), screws=["lift_horn"])
A[-1]["bench_screws"] = {"lift_horn": ["lift_servo", "lift_horn"]}
step("Cliff sensors from below, up against their hooks, glue; lift servo with horn and pushrod: slide it sideways until the horn stands 0.8 from the wall of the chassis (|Y| 20.6), hot glue at its base; then the switch with a drop of glue",
     mv(" ".join(q[0] for q in CLIFF), (0, 0, -14)), mv("lift_servo lift_horn", (0, 0, 45)), mv("slide_switch", (1.6, 0.6, 45), (1.6, 0.6, 10), (0, 0, 8)))
step("Board tray down on the lift servo, 3 screws", mv("board_tray", (0, 0, 45)), screws=[f"tray_{int(x)}_{'L' if y > 0 else 'R'}" for x, y, z in TRAY])
step("ToF: down behind the chest, forward and down along its slope until the ears rest on the ledges and touch the ribs, glue behind the ears. Mic tube (soft, with tweezers), audio module with a strip of double-sided tape on the plate",
     mv("tof", (-16.1, 0, 45), (-16.1, 0, 14.8), (-1.2, 0, 1.6)), mv("mic_gasket", flexible=True), mv("audio", (0, 0, 40)))
step("Solder all wires to the board (motors, lift servo, switch, audio, dock, thermistor on 90 of wire). Plug J2, J3, J4. Board nose up 5 deg and 1.5 forward, slide it back into the tongues, lay the nose down",
     mv("main_board plug_J2_tof plug_J3_cliff_left plug_J4_cliff_right", (1.5, 0, 40, 5), (1.5, 0, 0, 5), (0, 0, 0, 5), tilt_about=[13.0, 34.0]))
step("Short extension lead (XH 2-pin) into J12, power switch off. The cell is joined last", mv("plug_J12_battery", (0, -14, 0)))
for q in list(R.get("steps_early", [])) + list(R.get("steps_neck", [])): A.append(q)
step("Bench: speaker into the front of speaker_lid (glue all round, it must be airtight), wires through the hole, seal the hole; strip into the battery lid (glue)",
     mv("speaker", (-14, 0, 5.7), into="speaker_lid"), mv("battery_strip", (0, 0, 12), into="battery_lid"))
step("Rear cover upside down behind the robot: speaker_lid with a 1 mm foam ring round the speaker into it from below, 2 screws",
     mv("speaker_lid speaker", (0, 0, -60), into="rear_cover"))
A[-1]["bench_screws"] = {"speaker_lid_" + q: ["rear_cover", "speaker_lid", "speaker"] for q in "LR"}
A[-1]["screws"] = ["speaker_lid_L", "speaker_lid_R"]
step("Join the speaker wire (140 long, already sealed into speaker_lid) to the lead of the SPK socket behind the robot; its spare 60 lies coiled under the speaker, X 14..24. Rear cover from behind and above, the last 3 straight forward (its tongues slide under the noses of the chassis), 2 side screws",
     mv("rear_cover speaker_lid speaker", (-44, 0, 40), (-9.2, 0, 8.4), (-3, 0, 0)), screws=["cover_L", "cover_R"])
step("Fish the extension lead and the thermistor up through the bay (the plug pair turns through the corner opening), join the cell outside, tape the thermistor on; let the plug pair down through the corner opening, then the cell, foam in front of and over it. Battery lid, 1 screw. The cell comes out the same way",
     mv("battery thermistor", (0, 0, 60)), mv("battery_lid battery_strip", (0, 0, 20)), screws=["battery_lid"])
step("Wheels: the two driven ones with a drop of glue on the D shaft, the idlers with their screws",
     mv("wheel_front_left", (0, 12, 0)), mv("wheel_front_right", (0, -12, 0)), mv("wheel_rear_left", (0, 12, 0)), mv("wheel_rear_right", (0, -12, 0)), screws=["idler_front_right", "idler_rear_left"])
for q in R.get("steps_final", []): A.append(q)
step("Tracks", mv("track_left track_right", flexible=True))
for q in A:
    for m in q["moves"]: m["parts"] = [n for n in m["parts"] if n in have]
    q["moves"] = [m for m in q["moves"] if m["parts"]]
seated = {n for q in A for m in q["moves"] for n in m["parts"]}
missing = [p["name"] for p in P if p["kind"] in ("printed", "bought", "plug", "board") and p["name"] not in seated]
if missing: print("WARNING: no assembly step for", ", ".join(missing), file=sys.stderr)
used = [n for q in A for n in q["screws"]]
if set(used) != {q["name"] for q in S} or len(used) != len(set(used)): print("WARNING: screws and assembly steps differ:", set(used) ^ {q["name"] for q in S}, file=sys.stderr)

# ================================================================ keep-outs
have_k = {q["name"] for q in K}
keep("antenna_zone_metal", box(0, 13, -32, 32, 0, 84), "no metal and no wire; plastic only (dock screws, magnets, dock leads stay low). Battery: 15 away in every direction instead",
     ignore=["magnet", "main_board", "track_"])
keep("antenna_air", box(2.0, 7.0, -6.2, 11.8, 33.0, 40.0), "5 mm of air behind the module end", ignore=["main_board"])
keep("usb_plug_body", box(29.4, 41.9, -60, -20.6, 32.7, 39.7), "12.5 x 7 overmould straight in from the right, up to 1.1 from the board edge")
def pyr(apex, d, pitch, half_h, half_v, length): return dict(pyramid=dict(apex=apex, yaw=d, pitch=pitch, half_h=half_h, half_v=half_v, length=length))
keep("tof_view", pyr([TOFX + 2.2, 0, TWZ + 0.0], 0, 4.0, 22.5, 22.5, 100), "45x45 deg, 4 deg up; arm low, every head angle", ignore=["tof", "floor"], poses="low_head_static")
for nm, x, y in CLIFF:
    _, a, b = nm.split("_"); keep(f"cliff_view_{a[0]}{b[0]}", dict(cone=[[x, y, 3.99], [x, y, 0.0], 2.0, 4.3]), "60 deg full to the floor", ignore=["cliff"])
CAMZ, IRZ, LEDY, RXY = 52.2, 69.0, 18.7, -18.85                                # only used when parts_head brings no views of its own
for n, prim, rule, ign in (("camera_view", dict(cone=[[FX + 0.2, 12.5, CAMZ], [FX + 80.2, 12.5, CAMZ], 0.3, 61.7]), "75 deg full, arm low, head 0 and up", "camera"),
                           ("ir_emit_view", dict(cone=[[FX - 0.15, LEDY, IRZ], [FX + 80.0, LEDY, IRZ], 2.9, 40.3]), "50 deg full, arm low, head 0 and up", "ir_led"),
                           ("ir_rx_view", dict(cone=[[FX - 0.55, RXY, IRZ], [FX + 60.0, RXY, IRZ], 1.5, 62.0]), "90 deg full, arm low, head 0 and up", "ir_rx")):
    if n not in have_k: keep(n, prim, rule, ignore=[ign], poses="low_head_frame", heads=[0.0, 45.0])

# ================================================================ interfaces: texts made from the numbers above
def rg(a, b): return "%g..%g" % tuple(round(v, 2) for v in sorted((a, b)))
printed_names = [p["name"] for p in P if p["kind"] == "printed"]
INTERFACES = dict(
    print_parts=[n + ("" if not n.startswith("wheel_") else " (driven, D bore)" if n[6:] in DRIVEN else " (idler)") for n in printed_names] + ["track_left (TPU)", "track_right (TPU)"],
    split_planes=["chassis/rear_cover: Z=%g for X 0..%g" % (RIM, FENDX), "chassis/neck plate: Z=%g for X %g..78 (the chest is open on top; from X %g on only for |Y| < %g)" % (CHZ, CHX, CHR, TNG),
                  "speaker_lid: rear wall and floor of the battery bay, X %s, Z %s, two screws from below" % (rg(LX0, CX1 + 2.6), rg(UZ1, LTOP)),
                  "battery_lid: on top, X %s, |Y| < %g, one screw at (%g, 0)" % (rg(BLX0, BLX1), BLY, LSX)],
    print_faces=dict(chassis="floor (Z 6)", board_tray="underside (Z 20.4)", rear_cover="split face (Z %g)" % RIM, battery_lid="flat underside", battery_strip="flat underside",
                     speaker_lid="floor (Z %g)" % UZ1, wheel="inner face", track="side"),
    windows=dict(tof="front wall 8.4 x 6.4, corners r 1.6, at Y 0 Z %g" % TWZ, mic="front wall dia 2 at Y %g Z %g, pocket dia 4.7 behind it for the tube" % MIC,
                 speaker_grille="rear slope: 5 slots 1.6 high, pitch 3.6, middle Z %g" % GRZ, usb="right side X %s, Z %s; opening for the socket X 30.9..40.4, Z 34.25..38.15" % (rg(UX0, UX1), rg(UZ0, UZ1)),
                 switch="floor slot X %s, Y %s" % (rg(SWX - 4.2, SWX + 4.2), rg(SWY - 2.35, SWY + 2.35)), boot_reset="no holes: both keys are reached with the rear cover off"),
    hull=dict(back_side_profile_XZ_r=HULL, half_width=HW, long_edges_r=HULL_RSIDE, rear_corners_r=HULL_RPLAN, skin=SKIN, fender_line="Z = belt_top(x) + %g" % FG, chest_edges_r=CHEST_R,
              cover_edge="r %g about the head axis from %g deg, then r %g about the lift pivot" % (COVER_R, LIP_DEG, HUBR), socket_r=RS),
    track=dict(tread=TREAD, thickness=TT, path_length=round(PATH_LEN, 1), print_length=round(PATH_LEN * TRACK_SCALE, 1), print_scale=TRACK_SCALE, note="print the loop 1 % shorter: rib and groove guide it, a tighter track only loads the axles"),
    bosses=dict(board_posts="dia 4.9 up to Z 33, left (68.51,16.79), right (68.39,-16.98), both on the chassis, pilot 1.7, 8.5 deep",
                neck_yoke="inside the chest walls at (X %g, Z %g), |Y| 19.6..23.4, pilot 1.7 along Y" % (YSX, YSZ), rear_cover="chassis posts at (X %g, Z %g), |Y| 24.5..28.9, pilot 1.7" % (CSX, CSZ),
                cover_hooks="chassis noses at X 38.4..40.4, |Y| 27.1..29, Z 40..41.4 (left) and X 40.5..42.6, |Y| 20.4..23.4, Z 41.4..42.7 (right)",
                speaker_lid="rear_cover at (%g, +-%g), pilot 1.7 up from Z 41.3" % (SLX, SLY), battery_lid="rear_cover at (%g, 0), pilot 1.7 down" % LSX),
    screws={q["name"]: "%sx%g at (%s) into %s, clamps %s" % (q["size"], q["length"], ", ".join("%g" % round(c, 2) for c in q["seat"]), q["thread"], q["bears"]) for q in S},
    walls="skin 2.0, structure 1.2 or more; exceptions are in the list `exceptions`")
INTERFACES.update(R.get("interfaces", {}))
EXC += R.get("exceptions", [])

joints = dict(
    head=dict(axis_point=[PX, 0, PZ], axis="Y", limits_deg=[HEAD[0], HEAD[-1]], positive="face up"),
    lift=dict(axis_point=[LP[0], 0, LP[1]], axis="Y", arm_angle_deg=LIFT, arm_radius=R_ARM),
    wheels=dict(front_axle=[XF, ZF], rear_axle=[XR, ZR], wheelbase=XF - XR, tread_radius=dict(front=ZF, rear=ZR), wheel_radius=dict(front=ZF - TT - 0.05, rear=ZR - TT - 0.05),
                pitch_radius=PITCH, pitch_ratio_front_to_rear=round(PITCH["front"] / PITCH["rear"], 4), track_y_abs=[TY0, TY1], d_bore="3.1 with flat 1.05 from the axis, flat up as modelled",
                driven=list(DRIVEN), idle=["front_right", "rear_left"],
                note="left track is driven by the front wheel, right track by the rear wheel: for the same track speed the right motor turns %.3f times as fast" % (PITCH["front"] / PITCH["rear"])))
for k, v in R.get("joints", {}).items(): joints.setdefault(k, {}).update(v)

layout = dict(
    meta=dict(units="mm", frame="robot: X forward from outer rear wall, Y left, Z up from floor",
              groups=["fixed", "head", "lift", "wheel", "pushrod"],
              pose_rules="solids are modelled at head 0 and arm angle 0. group head: rotate by head angle about joints.head.axis_point; lift: by arm angle about joints.lift.axis_point; lift_horn and pushrod: four-bar of joints.lift.linkage; camera_cable points with head_frame=1 rotate with the head; positive = nose/arm up. kind volume = reserved space, not a part",
              prims="box[x0,x1,y0,y1,z0,z1] (rot: deg about axis through point, right hand) | cyl[p0,p1,r] | cone[p0,p1,r0,r1] | path[[pts],r] | prism{plane,pts[u,v,fillet_r],frm,to} | "
                    "rprism{plane,pts,frm,to,r,only} (true arcs, end edges rounded with r) | isect[prims] | ribbon{width,t,fold,pts[x,y,z,head_frame]} (width along X before segment fold, then square to the heading)",
              build="solid = union(add) - union(sub) + union(add_after) - union(sub_after)"),
    board=dict(file=STEP, z_battery_face=BZ0, z_upper_face=BZ1, x_offset=13, y_offset=-19.5),
    joints=joints, poses=dict(head_deg=HEAD, lift=LIFT),
    parts=P, screws=S, keepouts=K, assembly=A, exceptions=EXC,
    screw_dims={"M3": dict(shank_r=1.48, head_r=3.0, head_h=2.4, pilot_d=2.5, clearance_d=3.3), "M2": dict(shank_r=0.98, head_r=2.0, head_h=1.6, pilot_d=1.7, clearance_d=2.3), "M1.6": dict(shank_r=0.78, head_r=1.6, head_h=1.3, clearance_d=1.8)},
    interfaces=INTERFACES)
if __name__ == "__main__":
    pathlib.Path(ARGS.out).write_text(json.dumps(layout, indent=1))
    print(ARGS.out, len(P), "parts", len(S), "screws", len(K), "keepouts", len(A), "steps", "| head missing" if not R else "")
