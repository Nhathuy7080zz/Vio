"""Head, neck and lift of Vio: add(ctx) puts parts, screws and assembly steps into the layout. Numbers that others share
are in datums.py; everything else about these parts is here. Head parts are modelled at tilt 0, lift parts at arm angle 0."""
import math
import datums as D
import flex

PX, PZ, FX, HW = D.PX, D.PZ, D.FX, D.HW
LX, LZ = D.LP
RAD = math.pi / 180
SCL, PIL = 1.2, 0.85                  # M2 clearance hole and pilot radius
# ---------------------------------------------------------------- head shell
FORE, CHIN = 70.0, 284.0              # the barrel runs from here round the back to here; tangents go on to the face
R_LIP, R_CHIN, R_EDGE = 5.0, 4.2, 4.5 # forehead and chin radius; long side edges
WALL = 2.0
HS = 68.0                             # plane between head_front and head_rear: both halves print with it on the bed
PLATE = dict(y=22.5, z0=47.8, z1=77.6, r=5.0, x0=73.2, x1=74.6)      # recess of the face plate, plate from x0 to x1
FLOOR = 72.0                          # back of the wall behind the face plate
CY, CZ, RXZ = 12.9, 52.6, 52.6        # camera lens, IR receiver mirrored to it at -CY
LEDY, LEDZ = 18.7, 68.6
LCD0, LZ0 = 67.9, 52.0                # LCD board: back X, bottom Z
JOIN = [(19.3, 74.7), (-19.3, 74.7), (-19.3, 51.3), (19.6, 62.5)]    # screws under the face plate (y, z)
# ---------------------------------------------------------------- head servo
SB = 3.6                              # Y of the base of the SG90 (22.7 body, 27.1 turret, 30.7 to the tip of the spline)
HF = 28.0                             # |Y| of the outer face of its horn. The spacer under the ear sets it: horn faces 31.2 to 32.2 above the base fit
SEAT_Y = -17.0                        # end of the post under the ear; the servo turns in above it, then the spacer goes in (2.3 for this servo)
SD = D.SERVO_DEG
EAR = 8.6                             # screw of the near ear, from the shaft; the hole in the ear is opened to a slot
HORN_DEG, HORN_L = 45.0, 8.5          # double horn: direction, both arms cut to this length
# ---------------------------------------------------------------- slot for cable and wires (head frame angles)
SLOT0, SLOT1, SLOT_Y = 180.0, 222.0, (1.4, 23.6)
LIP_C, LIP_R = (19.2, SLOT1 + 3.9), 1.3       # round lower lip: polar centre, radius
AHT_DEG, AHT_Y = 128.0, (7.9, 22.9)
LOOM = dict(servo=(0.9, 2.7, 5.4, 16, 9), lcd=(1.15, 4.8, 7.5, 20, 11), sensors=(0.8, 6.8, 9.6, 16, 9))      # radius, Y in the slot (side by side, right of the camera cable), Y under aht_lid (left of the servo), where it changes over
# ---------------------------------------------------------------- lift
LOW = D.LIFT["low"]
CRANK_R, PIN_R = 4.1, 3.6             # bearing radii left (driven) and right
CRANK_OFF = D.CRANK_AT_MID - D.LIFT["mid"]
ROD_Y = 21.2
HUB_R = 5.4

def polar(r, deg, c=(PX, PZ)): return [c[0] + r * math.cos(deg * RAD), c[1] + r * math.sin(deg * RAD)]
def turn(pts, c, deg):
    """side view points turned about c, fillet radii kept"""
    k, s = math.cos(deg * RAD), math.sin(deg * RAD)
    return [[c[0] + k * (p[0] - c[0]) - s * (p[1] - c[1]), c[1] + s * (p[0] - c[0]) + k * (p[1] - c[1])] + list(p[2:]) for p in pts]

def outline(d=0.0):
    """side view of the head moved inwards by d: tangent polygon whose fillets are the arcs of the barrel"""
    r, n = D.RB - d, 4; st = (CHIN - FORE) / n
    barrel = [polar(r / math.cos(st / 2 * RAD), FORE + st * (i + .5)) + [r] for i in range(n)]
    def at(deg):                                              # tangent of the barrel at deg, met with the face plane
        x = FX - d; p = polar(r, deg); return [x, p[1] - (x - p[0]) / math.tan(deg * RAD), max((R_CHIN if deg > 180 else R_LIP) - d, 0.5)]
    return [at(CHIN), at(FORE)] + barrel

def hub_end(top, bottom, r=HUB_R, n=2):
    """round end of the lift arm: tangent polygon from the lower to the upper edge, its fillets are one arc about the pivot"""
    f = lambda q, k: math.degrees(math.atan2(q[1] - LZ, q[0] - LX) + k * math.acos(r / math.dist(q, (LX, LZ))))
    a, b = f(top, 1), f(bottom, -1) + 360; st = (b - a) / n
    return [polar(r / math.cos(st / 2 * RAD), b - st * (i + .5), (LX, LZ)) + [r] for i in range(n)]

def _swap(p, y): return p[0], y, p[1]

def cable_y():
    """crease, free length and sideways course of the camera cable along its length"""
    b0, b1 = 17.0, 7.0
    y0 = 19.6 + 6.25 / math.tan((90 + b0) / 2 * RAD)                 # centre of the crease
    free = 75.0 - 3.5 - (y0 - 19.1) - 0.4; k = [1.0] * 56 + [0.5] * 20; ds = [free / sum(k) * v for v in k]      # finer in the bend at the camera
    s = [sum(ds[:i]) + ds[i] / 2 for i in range(len(ds))]
    def beta(s1): return [b0 if t < s1 else b0 + (b1 - b0) * (t - s1) / 12 if t < s1 + 12 else b1 if t < 54 else max(0.0, b1 * (1 - (t - 54) / 9)) for t in s]
    lo, hi = 5.0, 40.0
    for _ in range(60):
        m = (lo + hi) / 2
        if sum(math.sin(b * RAD) * d for b, d in zip(beta(m), ds)) < y0 - CY: lo = m
        else: hi = m
    b = beta(lo); y = [y0]
    for a, d in zip(b, ds): y.append(y[-1] - math.sin(a * RAD) * d)
    return y0, ds, b, y

def flex_scene(half, gap, y0, y1, crank=True):
    """what a flexible part between |Y| y0 and y1 must keep clear of; everything grown by half its thickness + gap"""
    g = half + gap; C, P = [], []; ro = 26 if crank else 21.0 + g
    lid = 11.1 - (g if crank else half + 0.1)                 # the looms are glued to the lid
    for k in range(40):
        a = SLOT1 + 5.0 + 2.5 * k
        if a < SLOT1 + 22: C.append([*polar(19.5, a), 1.0 + g, 1])
    a = SLOT0
    while a > 112: C.append([*polar(19.5, a), 1.0 + g, 1]); a -= 2.5
    C.append([*polar(*LIP_C), LIP_R + half + max(gap, 0.35), 1])
    for k in range(24): C.append([*polar(D.RS + 1, 128 + 2.5 * k), 1.0 + g, 0])                          # socket, ends at 186
    if crank: C.append([LX, LZ, CRANK_R + half + 0.5, 0])
    b = lambda x0, x1, z0, z1: [0, [x0, z0], [x1, z0], [x1, z1], [x0, z1]]
    C.append([35.0, 41.3, 1.4 * math.sqrt(2) + g + 0.15, 0])                                           # lower edge of the cell bay
    P += [b(20, 36.4 + g, 39.9 - g, 80), b(57 - g, 84, 30, 41.0 + g), b(57 - g, 58.4 + g, 30, 42.35 + g), b(10, 45, 30, 37.1 + half),
          [1, [LCD0 - g, LZ0 - g], [77, LZ0 - g], [77, 82], [LCD0 - g, 82]]]
    q = [[v, u] for u, v in ((-13.5, lid), (-13.5, 19), (8, 19), (8, lid))]                     # AHT20 pocket
    P.append([1] + turn([[PX + v, PZ + u] for v, u in q], (PX, PZ), AHT_DEG))
    w = 1.2                                                                                               # chin wall under the cable
    for k in range(6):
        a0 = SLOT1 + 17 + 8 * k; a1 = min(a0 + 8, CHIN)
        if a0 < CHIN: P.append([1, polar(D.RB - w - g, a0), polar(D.RB - w - g, a1), polar(ro, a1), polar(ro, a0)])
    t = polar(D.RB - w - g, CHIN); sl = -1 / math.tan(CHIN * RAD); e = lambda x: [x, t[1] + (x - t[0]) * sl]
    P.append([1, e(62), e(76), [76, 38], [62, 38]])
    return C, P

def camera_cable():
    y0, ds, b, y = cable_y(); side = [d * math.cos(a * RAD) for a, d in zip(b, ds)]
    C, P = flex_scene(0.15, 0.3, 8, 23.2)
    P.append([0, [44.4, 30], [48.8, 30], [48.8, 42.45], [44.4, 42.45]])                                  # plug J8 with its wires
    q = dict(name="camera_cable", start=[24.45, 37.5], start_deg=2.0, end=[FX - 5.1, CZ - 4.0], end_deg=90.0, rmin=2.05, circles=C, polys=P,
             guess=[[24.45, 37.5, 0], [36.9, 38.6, 0], [46.6, 43.3, 0], [50.5, 53.5, 1], [66, 47.2, 1], [70.3, 47.0, 1], [FX - 5.1, CZ - 4.0, 1]])
    return q, side, [-22.0, -11.0, 0.0, 22.0, 45.0]

def camera_result(r, side):
    y0, ds, b, y = cable_y()
    keep = [i for i in range(len(y)) if i % 2 == 0 or 8 < i < 44 or i > len(y) - 13]                     # finer at the slot and in the bend at the camera
    pts = [[[24.45, 19.2, 35.6], [24.45, 21.5, 36.9]] + [[p[i][0], round(y[i], 3), p[i][1]] for i in keep] for p in r["pts"]]
    over = 75.0 - sum(side) / 1.0
    return dict(width=12.5, t=0.3, fold=2, head_deg=r["head_deg"], pts=pts, crease_y=round(y0, 2), heading_deg=[round(b[i], 1) for i in keep[:-1]],
                rmin=r["rmin"], end_error=r["end_error"], intrusion=r["intrusion"],
                taut_length=[[h, None if v is None else round(v + over, 1)] for h, v in r["taut"]])

def anchor(name, u=-1.0):
    """point under aht_lid (head frame x, z) where a loom is glued on, and its direction there"""
    v = 11.1 - LOOM[name][0] - 0.1
    return turn([[PX + v, PZ + u]], (PX, PZ), AHT_DEG)[0], AHT_DEG - 90

def loom(name, start, start_deg, length):
    """bundle of wires from a fixed point through the slot to its anchor in the head"""
    n = int(round(length)); r = LOOM[name][0]; e, deg = anchor(name)
    C, P = flex_scene(r, 0.35, 2, 9, crank=False)
    g = r + 0.35; P.append([1] + turn([[PX + v, PZ + u] for v, u in ((-5.9 - g, 6.1 + g), (6, 6.1 + g), (6, -6.1), (-5.9 - g, -6.1))], (PX, PZ), SD))      # it passes behind the servo
    q = dict(name="w_" + name, start=list(start), start_deg=start_deg, end=e, end_deg=deg, rmin=2.5 + r, circles=C, polys=P,
             guess=[[*start, 0], [47.5, 47.0, 0], [47, 52, 1], [44.8, 60.5, 1], [48.0, 68.0, 1], [*e, 1]])
    return q, [length / n] * n, []

# ================================================================ parts
def add(ctx):
    box, cyl, xcyl, ycyl, zcyl, path = ctx.box, ctx.cyl, ctx.xcyl, ctx.ycyl, ctx.zcyl, ctx.path
    xz, yz, xy, isect, rprism = ctx.xz, ctx.yz, ctx.xy, ctx.isect, ctx.rprism
    part, bought, printed, wire, screw = ctx.part, ctx.bought, ctx.printed, ctx.wire, ctx.screw
    mv, mkstep = ctx.mv, ctx.mkstep
    BODY, HEADC, DARK, BLACK, GOLD, SILVER = (74, 79, 90), (88, 93, 105), (52, 56, 65), (12, 13, 16), (232, 180, 62), (206, 209, 216)
    hull = lambda d, y=0.0: rprism("XZ", outline(d), -(HW - d - y), HW - d - y, max(R_EDGE - d, 0.6))
    around = lambda v0, v1, y0, y1, u0, u1, deg: box(PX + v0, PX + v1, y0, y1, PZ + u0, PZ + u1, rot=dict(axis="y", deg=-deg, about=[PX, 0, PZ]))
    H = dict(group="head")

    # ------------------------------------------------------------ hardware in the head
    bought("lcd", [box(LCD0, LCD0 + 1.6, -15.5, 15.5, LZ0, LZ0 + 28), box(LCD0 + 1.6, LCD0 + 4.5, -15.5, 15.5, LZ0 + 4.75, LZ0 + 23.25)], 7.0, color=(20, 22, 28), connects=["head_front", "lcd_plug", "face_plate"], **H)
    bought("lcd_plug", [box(LCD0 - 5.0, LCD0, -10, 10, LZ0 + 21.8, LZ0 + 26.8)], 0.5, color=(230, 200, 40), connects=["lcd"], **H)
    bought("camera", [box(FX - 5.8, FX - 2.8, CY - 4, CY + 4, CZ - 4, CZ + 4), xcyl(CY, CZ, FX - 2.8, FX, 3.5)], 2.0, color=(26, 26, 32), connects=["head_front", "camera_cable"], **H)
    bought("ir_led", [xcyl(LEDY, LEDZ, FX - 8.9, FX - 7.9, 2.9), xcyl(LEDY, LEDZ, FX - 7.9, FX - 0.2, 2.5)], 0.4, um=False, color=(30, 27, 38), connects=["head_front", "face_plate"], **H)
    bought("ir_rx", [box(FX - 5.7, FX - 2.1, -CY - 3.05, -CY + 3.05, RXZ - 3.55, RXZ + 3.55), xcyl(-CY, RXZ, FX - 2.1, FX - 0.8, 2.9)], 0.5, um=False, color=(26, 26, 32), connects=["head_front"], **H)
    bought("aht20", [around(14.3, 17.5, *AHT_Y, -5.2, 5.2, AHT_DEG)], 1.0, color=(120, 40, 160), connects=["aht_lid"], **H)
    y = lambda h: SB - h                                                                           # h above the base of the servo
    ear, lobe = polar(-EAR, SD), polar(6.0, SD)
    s_add = [around(-5.9, 16.9, y(22.7), y(0), -6.1, 6.1, SD), around(-10.7, 16.9, y(18.3), y(15.9), -6.1, 6.1, SD),
             ycyl(PX, PZ, y(27.1), y(22.6), 6.0), ycyl(*lobe, y(27.1), y(22.6), 2.7), ycyl(PX, PZ, y(30.7), y(27.0), 2.4)]
    bought("head_servo", s_add, 9.0, color=(40, 120, 220), connects=["head_rear", "head_horn"], sub=[ycyl(*polar(-q, SD), y(19), y(15), 1.1) for q in (8.4, 8.8)],
           note="SG90, far ear cut off flush with the body, hole of the near ear opened to a slot", **H)
    hy = y(30.7)                                                                                   # tip of the spline
    bought("head_horn", [ycyl(PX, PZ, -HF, 4.0 - HF, 3.5), around(-HORN_L, HORN_L, -HF, 1.6 - HF, -2.3, 2.3, HORN_DEG)], 0.5, color=(30, 30, 33),
           sub=[ycyl(PX, PZ, hy, -20, 2.4), ycyl(PX, PZ, -30, hy, 1.05), ycyl(PX, PZ, -30, 0.4 - HF, 2.2)],
           connects=["head_servo", "neck_yoke"], holds=["head_servo"], note="double horn from the servo bag, both arms cut to 8.5, blackened with a marker")

    # ------------------------------------------------------------ rear half of the head
    inner = lambda d, x0, x1: isect(hull(d), box(x0, x1, -30, 30, 30, 100))
    chin_relief = lambda x0, x1: isect(rprism("XZ", outline(1.2), 5.6, 19.6, 0.4), box(x0, x1, 0, 30, 40, 50))
    hole = lambda s, r, a, b: ycyl(PX, PZ, s * a, s * b, r)
    a0, a1 = SLOT0, LIP_C[1]
    slot = [polar(16.0, a0 + (a1 - a0) * i / 10) for i in range(11)] + [polar(25.0, a1 - (a1 - a0) * i / 10) for i in range(11)]
    ew = [round(ear[0], 3), round(ear[1], 3)]
    pocket = [isect(hull(1.0), around(12.3, 21, y0, y1, u0, u1, AHT_DEG)) for y0, y1, u0, u1 in
              ((6.2, 7.4, -12.9, 7.2), (6.4, 24.0, -12.9, -11.7), (6.4, 24.0, 6.0, 7.2))]
    sg = lambda v: 1 if v > 0 else -1
    boss = [isect(hull(1.0), xcyl(yy, zz, 63.4, HS, 2.4)) for yy, zz in JOIN] + [isect(hull(1.0), box(63.4, HS, yy, sg(yy) * 24.5, zz - 2.4, zz + 2.4)) for yy, zz in JOIN]
    stop = isect(hull(1.0), around(7.5, 15.5, -24.5, y(18.5), 6.5, 8.0, SD))                # the servo leans on it behind; put in turned forward, then turned back
    post = isect(ycyl(ew[0], ew[1], -24.5, SEAT_Y, 3.0), around(-20, -6.3, -30, 0, -9, 9, SD))   # under the near ear, clear of the body
    vents = [around(17, 23, 8.2, 20.4, -0.6, 0.6, a) for a in (95.0, 102.5, 110.0)]
    printed("head_rear", [isect(hull(0), box(30, HS, -30, 30, 30, 100))], [inner(WALL, 30, 100), xz(slot, *SLOT_Y)], color=HEADC, print_down="+X",
            add_after=pocket + boss + [stop, post] + [isect(hull(0), ycyl(*polar(*LIP_C), *SLOT_Y, LIP_R)), isect(hull(0), ycyl(*polar(19.5, SLOT0), *SLOT_Y, 1.0))] + [      # round lips of the slot
                hole(1, 8.8, 25.3, 25.95), hole(-1, 9.0, 25.3, 25.9),                                  # thrust pads, 0.15 to 0.2 from the cheeks
                hole(1, 3.4, 21.2, 23.6)],
            sub_after=[chin_relief(55, HS + 1),
                       hole(-1, 4.1, 20, 27), hole(-1, 6.4, 20, 24.5), ycyl(*lobe, -20, -24.5, 3.1), hole(1, 6.2, 25.5, 27), ycyl(ew[0], ew[1], -23.5, 0, PIL), ycyl(ew[0], ew[1], 20, 27, 2.5),    # driver hole for the ear screw, behind the cheek
                       box(PX - 2.8, PX + 2.8, 24.7, 26.5, PZ - 2.8, PZ + 2.8), hole(1, PIL, 20, 26)]
                      + [xcyl(yy, zz, 62.0, HS + 1, PIL) for yy, zz in JOIN] + vents + [around(13.0, 17.8, 7.4, 23.3, -5.6, 5.6, AHT_DEG)]
                      + [box(LCD0 - 0.4, HS + 1, -16.3, 16.3, LZ0 + 20, LZ0 + 28.3)], **H)
    printed("ear_spacer", [isect(ycyl(ew[0], ew[1], SEAT_Y, y(18.3), 2.9), around(-20, -6.2, -30, 0, -9, 9, SD))], [ycyl(ew[0], ew[1], -20, 0, SCL)], color=(90, 92, 100), print_down="-Y",
            note="scale it along Y in the slicer for another servo: horn face at |Y| 28.0", **H)
    a_ = lambda v0, v1, y0, y1, u0, u1: around(v0, v1, y0, y1, u0, u1, AHT_DEG)
    printed("aht_lid", [a_(11.1, 12.3, 6.2, 22.7, -12.7, 7.0), a_(11.1, 12.3, 4.5, 6.5, -6.0, 3.0)]                       # the looms are glued under its right part
            + [a_(12.2, 14.3, y0, y0 + 2, u0, u0 + 2) for y0 in (8.2, 20.6) for u0 in (-5.0, 3.0)] + [a_(12.2, 13.3, 7.65, 8.85, -11.4, 5.7)],
            [a_(10, 14, 9.2, 11.2, -9.6, -8.0)], color=(90, 92, 100), print_down=[round(-math.cos(AHT_DEG * RAD), 4), 0, round(-math.sin(AHT_DEG * RAD), 4)], **H)

    # ------------------------------------------------------------ front half of the head, face plate
    rect = lambda d: [[-PLATE["y"] + d, PLATE["z0"] + d, PLATE["r"] - d], [PLATE["y"] - d, PLATE["z0"] + d, PLATE["r"] - d], [PLATE["y"] - d, PLATE["z1"] - d, PLATE["r"] - d], [-PLATE["y"] + d, PLATE["z1"] - d, PLATE["r"] - d]]
    XP = PLATE["x0"]
    col = [isect(hull(1.0), xcyl(yy, zz, 70.4, FLOOR + 0.1, 3.4)) for yy, zz in JOIN] + [isect(hull(1.0), xcyl(yy, zz, HS, FLOOR, 2.4)) for yy, zz in JOIN] \
        + [isect(hull(1.0), box(HS, FLOOR + 0.1, sg(yy) * 17.3, sg(yy) * 24.5, zz - 2.4, zz + 2.4)) for yy, zz in JOIN]
    rests = [box(LCD0 + 1.65, FLOOR + 0.1, -7.6, 7.6, LZ0 + 0.6, LZ0 + 4.0)] + [box(LCD0 + 1.65, FLOOR + 0.1, s * 10.5, s * 15.3, LZ0 + 24.0, LZ0 + 27.8) for s in (1, -1)]
    rails = [isect(hull(1.0), box(HS, FLOOR + 0.1, s * 16.3, s * 17.6, z0, z1)) for s, z0, z1 in ((1, 57.5, 80), (-1, 57.5, 80))]
    cam_fence = [box(LCD0 + 1.8, FLOOR + 0.1, s * (CY + 4.6), s * (CY + 5.8), CZ - 2.5, CZ + 1.9) for s in (1, -1)]
    led_tube = [xcyl(LEDY, LEDZ, HS, FLOOR + 0.1, 3.9)]
    cam_ring = [box(72.4, XP + 0.5, CY - 5.5, CY + 5.5, 47.0, CZ + 2.0)]                              # stop in front of the camera, stands into a pocket of the plate
    windows = [box(66, XP + 0.1, -15.9, 15.9, LZ0 + 4.3, LZ0 + 23.7), box(66, LCD0 + 1.8, -16.3, 16.3, LZ0 - 0.4, LZ0 + 28.3),
               xcyl(CY, CZ, 70, XP + 1, 3.8), box(66, FX - 2.7, CY - 4.6, CY + 4.6, CZ - 4.8, CZ + 4.4),
               box(66, XP + 0.1, -CY - 3.3, -CY + 3.3, RXZ - 3.8, RXZ + 3.8), xcyl(LEDY, LEDZ, 66, XP + 1, 2.7), box(66, XP + 0.1, 15.5, 16.6, LEDZ - 1.7, LEDZ + 1.7), box(66, XP + 1, CY - 5.6, CY + 5.6, CZ + 2.0, LZ0 + 5.3), xcyl(LEDY, LEDZ, 60, FX - 7.7, 3.2)]
    printed("head_front", [isect(hull(0), box(HS, 90, -30, 30, 30, 100))], [isect(hull(WALL), box(HS - 1, FLOOR, -30, 30, 30, 100)), yz(rect(0.0), XP, 90)], color=HEADC,
            add_after=col + rests + rails + cam_fence + led_tube + cam_ring,
            sub_after=windows + [chin_relief(HS - 1, FLOOR - 0.6)] + [xcyl(yy, zz, 60, 80, SCL) for yy, zz in JOIN] + [xcyl(yy, zz, 71.4, 80, 2.15) for yy, zz in JOIN], print_down="-X", **H)
    printed("face_plate", [yz(rect(0.2), XP, PLATE["x1"])],
            [xcyl(CY, CZ, 70, 80, 3.8), xcyl(-CY, RXZ, 70, 80, 3.2), xcyl(LEDY, LEDZ, 70, 80, 2.7), box(70, 80, -13.0, 13.0, LZ0 + 6.0, LZ0 + 22.0),
             box(70, XP + 0.6, CY - 5.7, CY + 5.7, 40, CZ + 2.2), box(70, XP + 0.4, -CY - 3.4, -CY + 3.4, RXZ - 3.9, RXZ + 3.9)], color=BLACK, print_down="+X", **H)
    for i, (yy, zz) in enumerate(JOIN):
        screw(f"head_join_{i + 1}", (71.4, yy, zz), (-1, 0, 0), 8, "M2", ["head_front", "head_rear"], thread="head_rear", bears="head_front", group="head")
    screw("head_servo_ear", (ew[0], y(15.9), ew[1]), (0, -1, 0), 8, "M2", ["head_servo", "ear_spacer", "head_rear"], thread="head_rear", bears="head_servo", group="head")

    # ------------------------------------------------------------ head pivot: horn right, journal left, gold covers
    printed("head_journal", [hole(1, 6.0, 25.5, 27.95), box(PX - 2.6, PX + 2.6, 24.75, 25.6, PZ - 2.6, PZ + 2.6)], [hole(1, SCL, 20, 30), hole(1, 2.25, 26.35, 30)], color=DARK, print_down="+Y", connects=["head_rear"], **H)
    screw("head_pivot_left", (PX, 26.35, PZ), (0, -1, 0), 5, "M2", ["head_journal", "head_rear"], thread="head_rear", bears="head_journal", group="head")
    for s, nm in ((1, "left"), (-1, "right")):
        printed("disc_" + nm, [hole(s, D.DISC_R, 28.2, 29.0)], [hole(s, 2.6, 28.0, 28.45)], color=GOLD, print_down="+Y" if s > 0 else "-Y", connects=["neck_yoke"])

    # ------------------------------------------------------------ neck yoke
    zt = lambda x: D.belt_top(x) + 2.0
    XT = 80.2                                                                    # front of the feet: 2 behind the slope of the chest, on the bed when printed
    foot = [[43.2, 36.5], [47.6, 36.5], [47.6, zt(47.6)], [24.76 + (32.0 - D.belt_top(24.76)) / (D.belt_top(25.76) - D.belt_top(24.76)), 34.0], [67.5, 34.0], [71.0, 35.0], [XT, 35.0], [XT, 39.8, 4.5], [75.2, 45.8, 10], polar(D.CK_R, -14), [PX, PZ], [48.4, 52.0], [47.9, 50.0, 2]]
    Z0, Z1 = D.DECK_Z0, D.DECK_Z1
    BS = [(68.39, -16.98), (68.51, 16.79)]                                       # board screws
    CS = (77.0, 38.0)                                                            # screws into the chest wall, behind the lift arms
    beam = lambda s, x0: box(x0, 72.7, s * 23.65, s * 26.3, 35.0, 40.7)
    # in front a shoulder nestles against the rounded edge of the chest (seam 0.2), 1.2 behind its slope and parallel to it
    nest = [xz([[72.65, 35.0], [XT, 35.0], [XT, 38.39, 1.5], [77.2, Z1, 3], [72.65, Z1]], s * 22.3, s * 26.3) for s in (1, -1)]
    chest = rprism("XZ", ctx.inset(ctx.CHEST_PTS, -0.2), -ctx.TO - 0.2, ctx.TO + 0.2, ctx.CHEST_R + 0.2)
    # fillets between plate and cheeks: they follow the rounded edge of the barrel and close the corners beside the chin
    ring = rprism("XZ", [polar(21.15 / math.cos(30 * RAD), 60 * i + 30) + [21.15] for i in range(6)], -HW - 0.65, HW + 0.65, R_EDGE + 0.65)
    fillets = [box(54.7, 58.4, s * 20.0, s * 26.3, 40.5, 49.5) for s in (1, -1)]
    # the arc round the left bearing closes the slit to the chassis (the board would show); the rib from X 54.7 to 58.4 follows the barrel; with the bar at X 49 (over the crank) it closes the view under the head on cable and wires
    yoke = [xz(foot, s * D.CK0, s * D.CK1) for s in (1, -1)] + [hole(s, D.CK_R, D.CK0, D.CK1) for s in (1, -1)] + [ycyl(LX, LZ, s * D.CK0, s * D.CK1, 6.1) for s in (1, -1)] \
        + [box(57.0, ctx.CHR - 0.2, -26.3, 26.3, Z0, Z1), box(72.0, 77.9, 0.2 - ctx.TNG, ctx.TNG - 0.2, Z0, Z1), beam(1, 57.0), beam(-1, 65.6)] + [box(72.0, 72.8, s * 22.3, s * 26.3, Z0, Z1) for s in (1, -1)] \
        + [box(65.6, 71.2, -20.9, 20.9, 38.6, Z0 + 0.1), xz([[54.7, 41.0], [57.1, 40.5], [58.4, 40.5], [58.4, 42.35], [57.0, 42.5], [55.9, 42.67], [54.7, 42.88]], -26.3, 26.3),
           box(54.5, 57.1, 0, 21.3, Z0, 41.1), box(49.0, 54.6, 9.4, 16.4, Z0, Z1), box(49.0, 50.4, 9.4, 16.4, Z0, 44.15), box(49.0, 50.4, 16.3, 24.0, 42.9, 44.15),
           ctx.arc_band(LX, LZ, 5.2, 7.0, 178, 226, 24.8, 26.3)] \
        + [zcyl(a, b, 34.65, Z0 + 0.1, 2.45) for a, b in BS] + [zcyl(a, b, 37.4, Z0 + 0.1, 3.5) for a, b in BS]
    arm = lambda s, w, l, a, b: around(-l, l, s * a, s * b, -w, w, HORN_DEG)
    ysub = [hole(1, 6.15, 25, 30)] + [hole(s, 9.2, 28.05, 30) for s in (1, -1)] + [hole(-1, 3.9, 25, 30), arm(-1, 2.6, HORN_L + 0.3, 25, 30)] \
        + [ycyl(LX, LZ, 25, 30, CRANK_R + 0.15), ycyl(LX, LZ, -25, -30, PIN_R + 0.15), ycyl(LX, LZ, -25, -27.3, 4.75)] \
        + [zcyl(a, b, 30, 45, SCL) for a, b in BS] + [zcyl(a, b, 38.5, 45, 2.25) for a, b in BS] + [xy([[65.9, -20.0, 1.2], [71.1, -20.0, 1.2], [71.1, 20.0, 1.2], [65.9, 20.0, 1.2]], 40.2, 45)] \
        + [ycyl(*CS, s * 20, s * 30, SCL) for s in (1, -1)] + [ycyl(*CS, s * 27.2, s * 30, 2.1) for s in (1, -1)] \
        + [around(0, 20, -27.6, -25, -2.8, 2.8, 135.0), around(0, 9.2, -30, -25, -2.8, 2.8, 135.0)]      # way in for the spline: 1.3 of the cheek stay, open under the gold disc
    printed("neck_yoke", nest + fillets, [chest, ring], add_after=yoke, sub_after=ysub, color=BODY, print_down="+X")
    printed("deck_bar", [xy([[66.1, -19.8, 1], [70.9, -19.8, 1], [70.9, 19.8, 1], [66.1, 19.8, 1]], 40.2, 41.0)], color=BODY, print_down="+Z", connects=["neck_yoke"])
    screw("yoke_board_right", (*BS[0], 38.5), (0, 0, -1), 12, "M2", ["neck_yoke", "main_board", "chassis"], thread="chassis", bears="neck_yoke")
    screw("yoke_board_left", (*BS[1], 38.5), (0, 0, -1), 12, "M2", ["neck_yoke", "main_board", "chassis"], thread="chassis", bears="neck_yoke")
    for s, nm in ((1, "left"), (-1, "right")): screw("yoke_chest_" + nm, (CS[0], s * 27.2, CS[1]), (0, -s, 0), 8, "M2", ["neck_yoke", "chassis"], thread="chassis", bears="neck_yoke")

    # ------------------------------------------------------------ lift: fork, crank, right pin, horn
    L = dict(group="lift"); c = (LX, LZ)
    b0 = (LX + D.R_ARM * math.cos(LOW * RAD), LZ + D.R_ARM * math.sin(LOW * RAD))              # middle of the front plate, low pose
    bx, bz = b0
    side = hub_end((LX + 27, LZ + 6.0), (LX + 25, LZ + 0.2)) + [[LX + 27, LZ + 6.0, 12], [bx - 8.4, bz + 19.4, 12], [bx + 2.4, bz + 4.5, 3], [bx + 2.4, bz - 4.5, 2], [bx - 3.0, bz - 4.5, 2], [bx - 12.8, bz + 15.2, 12], [LX + 25, LZ + 0.2, 14]]
    front = [[bx - 2.6, bz - 4.5], [bx + 2.4, bz - 4.5, 1.5], [bx + 2.4, bz + 4.5, 2.6], [bx - 1.4, bz + 4.5, 1]]
    up = lambda pts: turn(pts, c, -LOW)                                                        # low pose -> modelling pose
    def square(s, h0, h1, y0, y1):
        """square of half width h0 at |Y| y0 and h1 at y1 about the lift axis"""
        a, b = s * y0, s * y1
        return isect(xy([[LX - h0, a], [LX + h0, a], [LX + h1, b], [LX - h1, b]], LZ - 9, LZ + 9), yz([[a, LZ - h0], [a, LZ + h0], [b, LZ + h1], [b, LZ - h1]], LX - 9, LX + 9))
    fork = []
    for s in (1, -1): fork += [rprism("XZ", up(side), min(s * D.AR0, s * D.AR1), max(s * D.AR0, s * D.AR1), 0.6), ycyl(LX, LZ, s * 29.4, s * 30.5, 4.8)]
    fork.append(rprism("XZ", up(front), -D.AR1, D.AR1, 0.6))
    SQ = {1: 2.85, -1: 2.5}
    fsub = []
    for s in (1, -1): fsub += [square(s, SQ[s] + 0.015, SQ[s] - 0.385, 29.0, 31.0), ycyl(LX, LZ, s * 28, s * 40, SCL)]
    zf = LZ - 4.5                                                                              # one flat for hubs and plate: the bed
    printed("lift_fork", fork, fsub + [box(0, 200, -40, 40, 0, zf)], color=SILVER, print_down="-Z", **L)
    a0 = CRANK_OFF * RAD; tip = (LX + D.R_CRANK * math.cos(a0), LZ + D.R_CRANK * math.sin(a0))
    def link(p, q, w, y0, y1):
        dx, dz = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dz); ox, oz = -dz / n * w / 2, dx / n * w / 2
        return xz([[p[0] + ox, p[1] + oz], [q[0] + ox, q[1] + oz], [q[0] - ox, q[1] - oz], [p[0] - ox, p[1] - oz]], y0, y1)
    printed("lift_crank", [link(c, tip, 4.0, 21.9, 23.9), ycyl(tip[0], tip[1], 21.9, 23.9, 2.0), ycyl(LX, LZ, 21.9, 29.0, CRANK_R), square(1, SQ[1], SQ[1] - 0.28, 29.0, 30.4)],
            [ycyl(tip[0], tip[1], 20, 25, 0.62), ycyl(LX, LZ, 23.1, 32, PIL)], color=DARK, print_down="-Y", **L)
    printed("lift_pin", [ycyl(LX, LZ, -26.5, -27.2, 4.6), ycyl(LX, LZ, -27.1, -29.0, PIN_R), square(-1, SQ[-1], SQ[-1] - 0.28, 29.0, 30.4)], [ycyl(LX, LZ, -26, -32, PIL)], color=DARK, print_down="+Y", **L)
    screw("arm_left", (LX, D.AR1, LZ), (0, -1, 0), 8, "M2", ["lift_fork", "lift_crank"], thread="lift_crank", bears="lift_fork", group="lift")
    screw("arm_right", (LX, -D.AR1, LZ), (0, 1, 0), 5, "M2", ["lift_fork", "lift_pin"], thread="lift_pin", bears="lift_fork", group="lift")
    for q in ctx.S[-2:]: q["color"] = GOLD                                                         # yellow zinc: the gold dot at the hub
    lk = dict(type="four-bar, 1.0 mm steel wire Z-bent", horn_pivot=list(D.HORN), crank_pivot=[LX, LZ], horn_length=D.R_HORN, crank_length=D.R_CRANK,
              crank_angle_minus_arm_angle_deg=CRANK_OFF, horn_angle_at_mid_deg=D.HORN_AT_MID, mid_arm_deg=D.LIFT["mid"], rod_plane_y=ROD_Y, rod_dia=1.0, rod_end_axis="Y", rod_end_horn=3.3, rod_end_crank=2.4)      # bent ends, from the axis of the rod
    pin = lambda p, r, deg: (p[0] + r * math.cos(deg * RAD), p[1] + r * math.sin(deg * RAD))
    lk["rod_length"] = round(math.dist(pin(D.HORN, D.R_HORN, D.HORN_AT_MID), pin(c, D.R_CRANK, D.CRANK_AT_MID)), 3)
    h0 = ctx.G.horn_angle(lk, 0.0) * RAD; ht = (D.HORN[0] + D.R_HORN * math.cos(h0), D.HORN[1] + D.R_HORN * math.sin(h0))
    bought("lift_horn", [ycyl(*D.HORN, 16.6, 20.6, 3.5), link(D.HORN, ht, 4.0, 18.9, 20.6), ycyl(*ht, 18.9, 20.6, 2.0)], 0.5, sub=[ycyl(*D.HORN, 10, 19.7, 2.4), ycyl(*D.HORN, 19, 21, 1.05), ycyl(*D.HORN, 20.2, 21, 2.2), ycyl(*ht, 18, 21, 0.55)], group="pushrod", color=(240, 240, 240), holds=["lift_servo"], connects=["lift_servo", "pushrod"])
    screw("lift_horn", (D.HORN[0], 20.2, D.HORN[1]), (0, -1, 0), 5, "M2", ["lift_horn", "lift_servo"], thread="lift_servo", bears="lift_horn")
    joints = dict(head=dict(axis_point=[PX, 0, PZ], axis="Y", limits_deg=[-22, 45], positive="face up", drive="SG90 in the head, horn fixed in the right cheek; journal on the left; 67 of 180 deg used"),
                  lift=dict(axis_point=[LX, 0, LZ], axis="Y", arm_angle_deg=dict(D.LIFT), arm_radius=D.R_ARM, linkage=lk))

    # ------------------------------------------------------------ camera cable and looms
    jobs = [camera_cable(), loom("lcd", (46.6, 41.4), 95.0, 44.0), loom("sensors", (43.0, 41.8), 95.0, 42.0), loom("servo", (40.4, 41.0), 90.0, 43.0)]
    sol = flex.solve(jobs); cc = camera_result(sol[0], jobs[0][1])
    part("camera_cable", "ribbon", "flex", [dict(ribbon=dict(width=cc["width"], t=cc["t"], fold=cc["fold"], pts=cc["pts"][cc["head_deg"].index(0.0)]))], mass=0.8, color=(230, 140, 30),
         length_limit=75.0, insertion=3.5, unmeasured=True, connects=["camera", "main_board"], poses=dict(head_deg=cc["head_deg"], pts=cc["pts"]),
         taut_length=cc["taut_length"], heading_deg=cc["heading_deg"], solver=dict(rmin=min(cc["rmin"]), end_error=max(cc["end_error"]), intrusion=max(cc["intrusion"])))
    WIRE = (26, 26, 28)
    def flexwire(q, key, lead, y0, connects, mass):
        r, y1, y2, a, b = LOOM[key]; n = len(q["pts"][0]) - 1; f = lambda i: y0 + (y1 - y0) * min(1.0, i / n / 0.2) + (y2 - y1) * max(0.0, min(1.0, (i - n + a) / b))      # to the left behind the servo
        pts = [[list(p) for p in lead] + [[a[0], round(f(i), 3), a[1]] for i, a in enumerate(p)] for p in q["pts"]]; k = q["head_deg"].index(0.0)
        part(dict(servo="w_servo_head").get(key, "w_" + key), "wire", "flex", [path(pts[k], r)], mass=mass, color=WIRE, connects=connects, poses=dict(head_deg=q["head_deg"], pts=pts, r=r),
             solver=dict(rmin=min(q["rmin"]), end_error=max(q["end_error"]), intrusion=max(q["intrusion"])))
    flexwire(sol[1], "lcd", [], 8.0, ["plug_J8_lcd", "w_lcd_head", "aht_lid"], 0.7)
    flexwire(sol[2], "sensors", [(60, -23.4, 36.3), (59.8, -23.4, 38.3), (58.0, -21.4, 38.7), (56.0, -17.0, 38.7), (56.0, -9.8, 39.2), (50, -2, 40.0), (45.0, 2.0, 40.6), (43.3, 5.0, 41.0)], 6.8,
             ["plug_J5_head", "w_aht_head", "w_ir_led_head", "w_ir_rx_head", "aht_lid"], 0.6)
    flexwire(sol[3], "servo", [(36.7, 7.19, 34.4), (36.7, 6.6, 36.4), (39.0, 3.6, 38.6)], 2.7, ["main_board", "w_servo_tail", "aht_lid"], 0.9)
    an = {k: (*_swap(anchor(k)[0], LOOM[k][2]),) for k in LOOM}
    lid = lambda u, v, yy: (*_swap(turn([[PX + v, PZ + u]], (PX, PZ), AHT_DEG)[0], yy),)
    wire("w_lcd_head", [path([an["lcd"], lid(-5.0, 9.65, 7.5), (60.4, 7.4, 75.4), (63.2, 7.4, 75.9)], 1.3)], mass=0.2, connects=["w_lcd", "lcd_plug", "aht_lid"], **H)
    wire("w_servo_tail", [path([an["servo"], lid(-3.5, 9.9, 5.4), (58.0, 5.4, 71.4), (61.0, 5.4, 64.0), (61.9, 4.6, 57.0), (60.9, 1.8, 56.9)], 0.9)], mass=0.2, connects=["w_servo_head", "head_servo", "aht_lid"], **H)
    wire("w_aht_head", [path([an["sensors"], lid(-7.4, 9.9, 9.9), lid(-8.8, 11.0, 10.2), lid(-5.4, 14.0, 10.6)], 0.6)], mass=0.2, connects=["w_sensors", "aht20", "aht_lid", "w_ir_led_head", "w_ir_rx_head"], **H)
    wire("w_ir_led_head", [path([an["sensors"], (56.4, 9.6, 71.0), (60.5, 14.5, 69.6), (64.6, 18.0, 68.6), (66.7, LEDY, LEDZ)], 0.6)], mass=0.2, connects=["w_sensors", "ir_led", "w_aht_head", "w_ir_rx_head"], **H)
    wire("w_ir_rx_head", [path([an["sensors"], (57.0, 7.4, 69.6), (62.4, 6.0, 67.4), (66.4, 4.6, 63.0), (66.7, 3.0, 56.0), (66.7, 2.0, 51.2), (68.6, -2.0, 50.0), (69.7, -9.6, 50.6)], 0.55)], mass=0.2, connects=["w_sensors", "ir_rx", "w_ir_led_head", "w_aht_head"], **H)

    # ------------------------------------------------------------ views that must stay open
    ctx.keep("camera_view", dict(cone=[[FX + 0.2, CY, CZ], [FX + 80.2, CY, CZ], 0.3, 61.7]), "75 deg full, arm low, head 0 and up", ignore=["camera"], poses="low_head_frame", heads=[0.0, 45.0])
    ctx.keep("ir_emit_view", dict(cone=[[FX - 0.15, LEDY, LEDZ], [FX + 80.0, LEDY, LEDZ], 2.5, 39.9]), "50 deg full, arm low, head 0 and up", ignore=["ir_led"], poses="low_head_frame", heads=[0.0, 45.0])
    ctx.keep("ir_rx_view", dict(cone=[[FX - 0.75, -CY, RXZ], [FX + 60.0, -CY, RXZ], 1.5, 62.25]), "90 deg full, arm low, head 0 and up", ignore=["ir_rx"], poses="low_head_frame", heads=[0.0, 45.0])

    # ------------------------------------------------------------ assembly
    HEADSET = "head_rear ear_spacer head_front face_plate head_servo aht20 aht_lid lcd lcd_plug camera ir_led ir_rx"
    s1 = mkstep("Bench: lift pin into the right cheek of the yoke, crank into the left one, both from inside",
                mv("lift_pin", (0, 12, 0), into="neck_yoke"), mv("lift_crank", (0, -5.2, -25), (0, -5.2, 0), into="neck_yoke lift_pin"))
    s1b = mkstep("Lay the finished head on the rear of the chassis, face to the rear, and plug J5: later the neck plate covers it. 80 of loom between the plug and the slot of the head; the spare 30 is folded on the board under the battery bay at the end",
                 mv("plug_J5_head", (0, -14, 0)))
    s2 = mkstep("Yoke straight down over the board, the loom of J5 leaves behind the rear edge of its plate; the pushrod leans on the edge of the board. 2 long screws through the board, 2 side screws into the chest",
                mv("neck_yoke lift_pin lift_crank", (0, 0, 40)), screws=["yoke_board_left", "yoke_board_right", "yoke_chest_left", "yoke_chest_right"])
    s3 = mkstep("Crank: lever level with its hole above the board, push it 0.9 outwards, tip the upper end of the pushrod (bent end 2.4 long from the axis of the rod) towards the board and let it snap into the hole; afterwards the rod cannot leave the gap between horn and lever. Press the bar over the board screws", mv("deck_bar", (0, 0, 12)))
    s4 = mkstep("Bench, rear half of the head: head servo turned 60 deg forward and 4.9 to the left, spline into its hole, turn the servo back, push it home. Spacer under the ear: its thickness is right when the horn, held on for a trial, ends 2.5 outside the side of the head (|Y| 28.0); ear screw through the hole in the left wall (long driver). Set the servo to its middle first",
                mv("head_servo", (40, 4.9, 0.8, -60), (2, 4.9, 0.8, -60), (0, 4.9, 0, -60), (0, 2.3, 0, -60), (0, 2.3, 0, 0), into="head_rear", tilt_about=[PX, PZ]), mv("ear_spacer", (9, 0, 2.2), into="head_rear head_servo"), screws=["head_servo_ear"])
    s4["bench_screws"] = {"head_servo_ear": ["head_rear", "head_servo", "ear_spacer"]}
    p1 = [(52, -25, -90), (19.5, -23, -90), (9.5, -13, -50), (9, -13, -48), (6, -10, -36), (4, -10, -28), (3, -9, -24), (5, -7, -16), (5, -6.5, -14), (5.5, -6, -12), (5.5, -5.5, -12), (3, -3, -12)]
    p2 = [(52, -25, -90), (23.5, -25, -90), (16.5, -18, -90), (8, -9.5, -56), (7.5, -9.5, -54), (7, -9, -52), (6.5, -9, -50), (5, -7.5, -44), (4, -7.5, -40), (3.5, -7, -38), (0.5, -7, -26), (0, -7.5, -26),
          (-2.5, -7.5, -16), (-3, -7, -14), (0, -4, -2), (0.5, -3.5, -2), (1, -3, 0), (2, -2, 0)]
    way = lambda p: [(dx, 0, dz, a) for dx, dz, a in p]
    s5 = mkstep("AHT20 with its wires into its pocket at the top (enter low, turn it up), then aht_lid the same way, wires through its hole; the four posts hold the sensor, glue the rim of the lid",
                mv("aht20", *way(p1), into="head_rear head_servo", tilt_about=[PX, PZ]), mv("aht_lid", *way(p2), into="head_rear head_servo aht20", tilt_about=[PX, PZ]))
    s6 = mkstep("Bench, front half: camera and IR receiver, then LCD (its board on the rests, glue), IR emitter",
                mv("camera ir_rx", (-24, 0, 0), into="head_front"), mv("lcd lcd_plug", (-26, 0, 0), into="head_front camera ir_rx"), mv("ir_led", (-22, 0, 0), into="head_front camera ir_rx lcd lcd_plug"))
    s7 = mkstep("Camera cable, LCD, sensor and servo leads out through the slot, looms glued side by side under aht_lid. Close the halves, 4 screws from the front, face plate over them (double-sided tape, so that it can come off again)",
                mv("head_front lcd lcd_plug camera ir_led ir_rx", (30, 0, 0), into="head_rear head_servo aht20 aht_lid"), mv("face_plate", (12, 0, 0), into="head_front head_rear lcd camera ir_led ir_rx"),
                screws=["head_join_%d" % (i + 1) for i in range(len(JOIN))])
    s7["bench_screws"] = {"head_join_%d" % (i + 1): ["head_front", "head_rear", "lcd", "camera", "ir_led", "ir_rx"] for i in range(len(JOIN))}
    s8 = mkstep("Head between the cheeks from behind and above, the spline runs in the shallow groove of the right cheek; cable and wires hang down behind",
                mv(HEADSET, (-30, 0, 30)))
    s9 = mkstep("From outside: horn on the spline through its slot in the right cheek (servo in the middle: head at +11) with a drop of glue in the slot, no screw: the cheeks hold the head sideways, so it cannot come off; journal into the head on the left, its screw.",
                mv("head_horn", (0, -12, 0)), mv("head_journal", (0, 12, 0)), screws=["head_pivot_left"])
    s9b = mkstep("The two gold discs into the cheeks, a drop of glue on the ring", mv("disc_left", (0, 8, 0)), mv("disc_right", (0, -8, 0)))
    s10 = mkstep("From behind: J8 plug under the head and down into its socket, camera cable into J21 (3.5 deep, contacts to the board), solder the head servo lead. Tilt test with the cover off",
                 mv("plug_J8_lcd", (-22, 0, 3.6), (0, 0, 3.6)))
    s11 = mkstep("Lift fork: spread the arms over crank and pin, squares into the hubs, 2 screws tight", mv("lift_fork", flexible=True), screws=["arm_left", "arm_right"])
    ex = lambda check, part, why, **k: dict(check=check, part=part, why=why, **k)
    EXC = [ex("fit", "lcd|head_front", "0.3 above the LCD board: the forehead wall there keeps 1.1", min=0.3),
           ex("fit", "lcd|head_rear", "0.3 above the LCD board, as in the front half", min=0.3),
           ex("fit", "head_horn|neck_yoke", "the slot turns the head, so it must be snug: measure the horn first, drop of glue", min=0.25),
           ex("fit", "lift_fork|lift_crank", "square with a slope of 11 deg, the screw draws it tight: no free play", min=0.01),
           ex("fit", "lift_fork|lift_pin", "square with a slope of 11 deg, the screw draws it tight: no free play", min=0.01),
           ex("wall", "disc_left", "cover only, glued into the cheek", box=[40, 80, 20, 35, 45, 85], min=0.5), ex("wall", "disc_right", "cover only, glued into the cheek", box=[40, 80, -35, -20, 45, 85], min=0.5),
           ex("wall", "face_plate", "beside the IR emitter, round the camera and the receiver: glued plate, no load", box=[72, 76, -24, 24, 45, 80], min=0.7),
           ex("wall", "head_front", "forehead over the LCD board, 0.3 free above the board", box=[67, 71, -17, 17, 79, 83], min=0.95),
           ex("wall", "head_front", "stop in front of the camera, the glued face plate lies on it", box=[72, 74, 6, 19, 46, 57.5], min=0.85),
           ex("wall", "head_front", "between the receiver window and the screw behind the face plate", box=[71, 74, -18, -16, 48, 54], min=0.95),
           ex("visible", "camera_cable", "deep in the 0.6 gap beside the head once the cheeks are rounded: black tape on the cable", max=2.0), ex("visible", "aht20", "seen through its vents", max=12), ex("visible", "w_aht_head", "seen through the vents", max=3), ex("visible", "head_horn", "blackened, 1 mm2 in the 0.6 gap beside the head", max=1.5),
           ex("wall", "deck_bar", "cover strip, glued in", box=[60, 75, -25, 25, 38, 43], min=0.75), ex("wall", "lift_pin", "flange only keeps the pin in", box=[44, 56, -28, -26, 32, 44], min=0.65),
           ex("wall", "neck_yoke", "rim under the heads of the side screws", box=[74, 80.3, -30, 30, 34, 42], min=0.8),
           ex("fit", "camera|face_plate", "0.3 round the lens: a larger hole would cut the edge of the plate", min=0.25), ex("fit", "camera|head_front", "0.3 round the lens, 0.4 round the block", min=0.25),
           ex("fit", "ir_led|head_front", "size from the data sheet", min=0.2), ex("fit", "ir_led|face_plate", "size from the data sheet", min=0.2), ex("fit", "ir_rx|head_front", "size from the shop drawing", min=0.25)]
    return dict(joints=joints, exceptions=EXC, steps_early=[s4, s5, s6, s7, s1, s1b, s2, s3], steps_neck=[s8, s9, s9b, s10], steps_final=[s11],
                interfaces=dict(head=dict(split_x=HS, outline=[[round(v, 3) for v in p] for p in outline()], edge_radius=R_EDGE, wall=WALL,
                                          visible_edges="face rim and slot of the screen 0.4; gold discs 0.4; deck bar 0.2")))
