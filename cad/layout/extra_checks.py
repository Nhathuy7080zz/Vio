"""Checks added after the attack review: thread engagement, assembly sweeps and driver access, wall
thickness by ray casting, wire ends on the board holes, camera cable geometry, what shows at the neck."""
import math
import numpy as np
from build123d import Vector, Location, Compound
import layout as G

def vol(a, b):
    try:
        c = a.intersect(b)
    except ValueError:      # OCC returns a null shape for some exactly coinciding faces: measure again 0.002 aside; a second failure still stops the check
        c = a.moved(Location((0.0011, 0.0013, 0.0009))).intersect(b)
    if c is None: return 0.0
    if isinstance(c, list) or isinstance(c, tuple): return sum(s.volume for k in c for s in k.solids())
    return sum(s.volume for s in c.solids())

def bb(s):
    b = s.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)

def near(a, b):
    return all(a[i] <= b[i + 3] and b[i] <= a[i + 3] for i in range(3))

def overlap(moving, obstacles):
    """[(solid, bbox)] against [(name, solid, bbox)] -> {name: mm3}"""
    out = {}
    for s, bs in moving:
        for n, o, bo in obstacles:
            if near(bs, bo):
                v = vol(s, o)
                if v > 0.01: out[n] = out.get(n, 0.0) + v
    return out

def solids_bb(shape):
    return [(s, bb(s)) for s in shape.solids()]

FLEX = ("wire", "ribbon", "volume")

# ---------------------------------------------------------------- thread engagement
def threads(L, base):
    """mm of full thread in the part that holds it, measured as the ring between pilot and shank"""
    fails, lines = [], []
    parts = {p["name"]: p for p in L["parts"]}
    for s in L["screws"]:
        d = L["screw_dims"][s["size"]]
        o, u = G.V(s["seat"]), G.V(s["dir"]).normalized()
        ri = 0.66 if s["size"] == "M1.6" else (1.27 if s["size"] == "M3" else 0.87)
        ring = G.as_shape(G.cylinder(o, o + u * s["length"], d["shank_r"]).cut(G.cylinder(o, o + u * s["length"], ri)))
        t = s["thread"]
        got = vol(ring, base[t]) / (math.pi * (d["shank_r"] ** 2 - ri ** 2))
        # metal thread: N20 face plate; horn: its own thickness
        if t.startswith("motor_"): need, why = 1.5, "metal thread, N20 face plate"
        elif t == "head_horn": need, why = 1.75, "full thickness of the servo horn (EXCEPTION to 3 mm)"
        else: need, why = 3.0, "plastic"
        ok = got >= need - 0.05
        lines.append(f"  {'ok' if ok else 'FAIL':4s} {s['name']:18s} {s['size']}x{s['length']:<3d} into {t:16s} {got:5.2f} mm (need {need}, {why})")
        if not ok: fails.append(f"screw {s['name']} engages {got:.2f} mm in {t}")
    # dock screws are bought parts with an M3 thread cut into the floor
    for n in ("dock_screw_left", "dock_screw_right"):
        q = parts[n]["add"][-1]["cyl"]
        x, y = q[0][0], q[0][1]
        ring = G.as_shape(G.cylinder((x, y, q[0][2]), (x, y, q[1][2]), 1.5).cut(G.cylinder((x, y, q[0][2]), (x, y, q[1][2]), 1.27)))
        got = vol(ring, base["chassis"]) / (math.pi * (1.5 ** 2 - 1.27 ** 2))
        ok = got >= 2.95
        lines.append(f"  {'ok' if ok else 'FAIL':4s} {n:18s} M3x4   into chassis          {got:5.2f} mm (need 3.0, plastic)")
        if not ok: fails.append(f"{n} engages {got:.2f} mm")
    return lines, fails

# ---------------------------------------------------------------- assembly: insertion sweeps and driver access
def installed_before(L, k):
    have, screws = [], []
    for st in L["assembly"][:k]:
        for m in st["moves"]:
            if not m["into"]: have += m["parts"]
        screws += st["screws"]
    return have, screws

def sweep_job(args):
    L, base, k, j = args
    st = L["assembly"][k]; m = st["moves"][j]
    parts = {p["name"]: p for p in L["parts"]}
    if m["flexible"]: return (k, j, None)
    if m["into"]:                  # on the bench: what went into the same part before is in the way
        obstacles = list(m["into"]) + [p for q in st["moves"][:j] if q["into"] and q["into"][0] == m["into"][0] for p in q["parts"]]
    else:
        obstacles, screws = installed_before(L, k)
        for q in st["moves"][:j]:
            if not q["into"]: obstacles += q["parts"]
        obstacles += ["screw_" + s for s in screws]
    obs = [(n, s, b) for n in obstacles if n not in m["parts"] and (n not in parts or parts[n]["kind"] not in FLEX)
           for s, b in solids_bb(base[n])]
    movers = [(n, s) for n in m["parts"] if parts[n]["kind"] not in FLEX for s in base[n].solids()]
    # contact that already exists in the seated position is not an insertion problem up to that amount
    seated = {}
    spline = {("head_horn", "head_servo"), ("lift_horn", "lift_servo")}        # pressed on by design
    obs = [o for o in obs if not any((m_, o[0]) in spline for m_ in m["parts"])]
    for n, s in movers:
        for o, v in overlap([(s, bb(s))], obs).items(): seated[(n, o)] = seated.get((n, o), 0) + v
    worst = {}
    path = [np.array(p, float) for p in m["path"]]
    def place(sh, off):
        if abs(off[3]) > 1e-6: sh = G.rot_y(sh, tuple(m["tilt_about"]), float(off[3]))
        return sh.moved(Location(tuple(float(v) for v in off[:3])))
    for a, b in zip(path, path[1:]):
        steps = max(1, int(math.ceil(max(np.linalg.norm(b[:3] - a[:3]) / 1.0, abs(b[3] - a[3]) / 1.0))))
        for i in range(steps):
            off = a + (b - a) * i / steps
            here = {}
            for n, s in movers:
                t = place(s, off)
                for o, v in overlap([(t, bb(t))], obs).items(): here[(n, o)] = here.get((n, o), 0) + v
            for key, v in here.items():
                if v > max(0.5, seated.get(key, 0) + 0.5) and v > worst.get(key, (0,))[0]:
                    worst[key] = (v, [round(float(q), 1) for q in off])
    for key, v in seated.items():
        if v > 0.5 and not key[1].startswith("screw_"): worst[(key[0], key[1] + " (seated)")] = (v, [0, 0, 0])
    return (k, j, {f"{a} -> {b}": (round(v, 1), o) for (a, b), (v, o) in worst.items()})

def driver_job(args):
    L, base, k, name = args
    st = L["assembly"][k]
    parts = {p["name"]: p for p in L["parts"]}
    sc = next(s for s in L["screws"] if s["name"] == name)
    bench = st.get("bench_screws", {}).get(name)
    if bench:
        obstacles = list(bench)
    else:
        obstacles, screws = installed_before(L, k)
        for m in st["moves"]:
            if not m["into"]: obstacles += m["parts"]
        obstacles += ["screw_" + s for s in screws + st["screws"] if s != name]
    d = L["screw_dims"][sc["size"]]
    u = G.V(sc["dir"]).normalized()
    o = G.V(sc["seat"]) - u * (d["head_h"] + 0.05)
    drv = G.cylinder(o, o - u * 40, 1.4 if sc["size"] == "M1.6" else 1.6)
    obs = [(n, s, b) for n in obstacles if n not in parts or parts[n]["kind"] not in FLEX for s, b in solids_bb(base[n])]
    hit = {n: round(v, 1) for n, v in overlap(solids_bb(drv), obs).items() if v > 0.5}
    return (k, name, hit)

def assembly_coverage(L):
    fails = []
    moved = [n for st in L["assembly"] for m in st["moves"] for n in m["parts"]]
    skip = FLEX
    for p in L["parts"]:
        if p["kind"] not in skip and p["name"] not in moved: fails.append(f"{p['name']} is in no assembly step")
    done = [s for st in L["assembly"] for s in st["screws"]]
    for s in L["screws"]:
        if done.count(s["name"]) != 1: fails.append(f"screw {s['name']} is not turned in exactly one assembly step")
    return fails

# ---------------------------------------------------------------- wall thickness by ray casting
def mesh(shape):
    V, T = [], []
    n = 0
    for s in shape.solids():
        v, t = s.tessellate(0.03, 0.2)
        V += [(p.X, p.Y, p.Z) for p in v]
        T += [(a + n, b + n, c + n) for a, b, c in t]
        n += len(v)
    V = np.array(V); tri = V[np.array(T)]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(nrm, axis=1) / 2
    keep = area > 1e-7
    return tri[keep], nrm[keep] / (2 * area[keep, None]), area[keep]

def cast(o, d, tri, nrm):
    """first hit of each ray: distance and dot(hit normal, ray direction)"""
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    best = np.full(len(o), np.inf); face = np.zeros(len(o))
    for i in range(0, len(o), 50):          # 50 rays at a time: more needs over 1 GB per worker on finely meshed parts
        oo, dd = o[i:i + 50], d[i:i + 50]
        p = np.cross(dd[:, None, :], e2[None, :, :])
        det = np.einsum("rtk,tk->rt", p, e1)
        ok = np.abs(det) > 1e-10
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        s = oo[:, None, :] - tri[None, :, 0, :]
        u = np.einsum("rtk,rtk->rt", s, p) * inv
        q = np.cross(s, e1[None, :, :])
        v = np.einsum("rk,rtk->rt", dd, q) * inv
        t = np.einsum("tk,rtk->rt", e2, q) * inv
        hit = ok & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-4)
        t = np.where(hit, t, np.inf)
        j = t.argmin(axis=1)
        best[i:i + 50] = t[np.arange(len(oo)), j]
        face[i:i + 50] = np.einsum("rk,rk->r", nrm[j], dd)
    return best, face

# (part, (x0,x1,y0,y1,z0,z1) of the reported cluster centre, reason)
EXCEPTIONS = [
    ("chassis", (0, 2, -18, 18, 9, 18), "0.7 skin in front of the two magnets, on purpose"),
    ("chassis", (46, 65, -26, -21, 28, 33), "0.95 behind the J2 plug and its wires: battery-face plugs between board and track"),
    ("chassis", (68, 78, 20, 25, 12, 17), "0.5 web between axle hole and M1.6 counterbore: N20 hole pattern"),
    ("chassis", (18, 31, -25, -20, 12, 17), "0.5 web between axle hole and M1.6 counterbore: N20 hole pattern"),
    ("chassis", (12, 15, -19, 19, 32, 37), "1.0 sliver at the board tongue ledge"),
    ("neck_deck", (82, 85, -24, 24, 35, 40), "1.0 where the round front corner of the chin pocket runs out"),
    ("neck_deck", (75, 79, 18, 23, 37, 39), "0.87 rim of the deck screw seat"),
    ("face_plate", (83, 86, 4, 20, 48, 53), "0.55 cosmetic rim of the face plate under the camera hole"),
    ("neck_deck", (78, 81, -22, 22, 38.6, 41), "0.3 feather edge where the static neck collar leaves the deck edge"),
    ("head_front", (80, 85, 18, 24, 44, 50), "1.1 at the root of a chin shroud arm"),
    ("head_rear", (57, 61, 18, 24, 56, 62), "1.0 at the rear corner relieved for the lift crank"),
    ("head_front", (80, 85, -18, 18, 49, 79), "0.25..0.7 webs between the face openings, backed by the face plate"),
    ("face_plate", (83, 86, -25, 25, 68, 80), "0.8 rim outside the IR receiver window"),
    ("ear_cap_left", (58, 78, 24, 28, 50, 68), "0.95 cosmetic glued disc, held by the gap to the neck wall"),
    ("ear_cap_right", (58, 78, -28, -24, 50, 68), "0.95 cosmetic glued disc, held by the gap to the neck wall"),
]
def excepted(name, c):
    for p, b, why in EXCEPTIONS:
        if p == name and b[0] <= c[2][0] <= b[1] and b[2] <= c[2][1] <= b[3] and b[4] <= c[2][2] <= b[5]: return why

SKIN = ("chassis", "rear_cover", "head_rear", "head_front")
def wall_job(args):
    name, shape, spacing = args
    tri, nrm, area = mesh(shape)
    rng = np.random.default_rng(1)
    n = int(min(12000, area.sum() / spacing ** 2))
    idx = rng.choice(len(tri), n, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
    pts = (1 - r1)[:, None] * tri[idx, 0] + (r1 * (1 - r2))[:, None] * tri[idx, 1] + (r1 * r2)[:, None] * tri[idx, 2]
    nn = nrm[idx]
    t, face = cast(pts - nn * 0.002, -nn, tri, nrm)
    t = t + 0.002
    wall = face > 0.9                      # the ray leaves through a face parallel to the one it started on
    def cluster(mask, limit):
        groups = {}
        for p, th in zip(pts[mask], t[mask]):
            key = tuple(int(v // 6) for v in p)
            groups.setdefault(key, []).append((th, p))
        out = []
        per = area.sum() / n
        for g in groups.values():
            th = min(q[0] for q in g)
            c = np.mean([q[1] for q in g], axis=0)
            out.append((round(float(len(g) * per), 1), round(float(th), 2), [round(float(v)) for v in c]))
        return sorted(out, reverse=True)
    thin = cluster(wall & (t < 1.17), 1.2)
    skin = []
    if name in SKIN:
        out_t, _ = cast(pts + nn * 0.002, nn, tri, nrm)
        skin = cluster(wall & np.isinf(out_t) & (t >= 1.17) & (t < 1.95), 2.0)
    return name, thin, skin

# ---------------------------------------------------------------- soldered wire ends on the handoff holes (board frame)
HOLES = {"w_motor_left": ((22.7, 37.85), (32.7, 37.85)), "w_motor_right": ((26.0, 11.20), (36.0, 11.20)),
         "w_servo_head": ((21.7, 26.69), (25.7, 26.69)), "w_servo_lift": ((31.25, 17.3), (31.25, 21.3)),
         "w_switch": ((53.98, 6.7), (53.98, 9.7)), "w_audio": ((56.82, 12.4), (56.82, 32.4)),
         "w_dock_left": ((23.7, 32.82), (26.3, 32.82)), "w_dock_right": ((23.7, 32.82), (26.3, 32.82)),
         "w_thermistor": ((23.9, 16.10), (26.4, 16.10))}

def seg_dist(p, a, b):
    p, a, b = (np.array(v, float) for v in (p, a, b))
    d = b - a
    t = 0.0 if d.dot(d) == 0 else max(0.0, min(1.0, (p - a).dot(d) / d.dot(d)))
    return float(np.linalg.norm(p - a - d * t))

def drivetrain(L, base):
    """the track is guided sideways by a rib in the wheel grooves; driven wheels have a flat in the bore"""
    lines, fails = [], []
    tr = L["interfaces"]["track"]["tread"]
    side = (tr["groove_width"] - tr["rib_width"]) / 2
    ok = 0 < side < 1 and tr["groove_depth"] > tr["rib_height"]
    lines.append(f"  {'ok' if ok else 'FAIL':4s} rib {tr['rib_width']} x {tr['rib_height']} in groove {tr['groove_width']} x {tr['groove_depth']}: {side:.2f} per side")
    if not ok: fails.append("track rib does not fit the wheel groove")
    y = sum(L["joints"]["wheels"]["track_y_abs"]) / 2
    for n, s in (("track_left", 1), ("track_right", -1)):
        p = G.cylinder((49, s * y, 3.0), (49, s * y, 3.4), 0.2)      # inside the rib on the lower run
        got = vol(p, base[n]) > 0.01
        if not got: fails.append(f"{n} has no centre rib")
        lines.append(f"  {'ok' if got else 'FAIL':4s} {n} rib present")
    for n, s, ax in (("wheel_front_left", 1, L["joints"]["wheels"]["front_axle"]), ("wheel_rear_right", -1, L["joints"]["wheels"]["rear_axle"])):
        p = G.cylinder((ax[0], s * 25.0, ax[1] + 1.25), (ax[0], s * 27.0, ax[1] + 1.25), 0.1)
        got = vol(p, base[n]) > 0.01
        if not got: fails.append(f"{n} bore has no flat")
        lines.append(f"  {'ok' if got else 'FAIL':4s} {n} D flat present")
    return lines, fails

def wire_holes(L):
    lines, fails = [], []
    parts = {p["name"]: p for p in L["parts"]}
    for n, (h0, h1) in HOLES.items():
        a, b = [(h[0] + 13, h[1] - 19.5) for h in (h0, h1)]           # robot = board x + 13, y - 19.5
        prim = parts[n]["add"][0]
        if "path" in prim:
            pts = prim["path"][0]
            d, end = min((seg_dist(p[:2], a, b) + max(0, abs(p[2] - 34.6) - 1.0), p) for p in (pts[0], pts[-1]))
        else:                                                        # a flat bundle modelled as a box over the row
            x0, x1, y0, y1, z0, z1 = prim["box"]
            d = max(max(x0 - a[0], a[0] - x1, 0), max(y0 - a[1], 0), max(b[1] - y1, 0))
            end = [x0, (y0 + y1) / 2, z0]
        ok = d <= 1.0
        lines.append(f"  {'ok' if ok else 'FAIL':4s} {n:16s} holes X {a[0]:.1f}..{b[0]:.1f} Y {a[1]:.1f}..{b[1]:.1f}  end {end[0]:.1f},{end[1]:.1f}  off {d:.1f}")
        if not ok: fails.append(f"{n} ends {d:.1f} mm from its holes")
    return lines, fails

# ---------------------------------------------------------------- camera flat cable
def cable(L):
    """length on the drawn centreline, the side the lens side ends on, turning that a flat cable cannot do"""
    lines, fails = [], []
    part = next(p for p in L["parts"] if p["name"] == "camera_cable")
    for h in L["poses"]["head_deg"]:
        pts, width, _, fold = G.cable_points(L, h)
        d = [G.V(pts[i + 1]) - G.V(pts[i]) for i in range(len(pts) - 1)]
        ln = sum(v.length for v in d)
        d = [v.normalized() for v in d]
        w = G.ribbon_widths(pts, fold)
        # lens side = sign * (direction x width). In J21 the contacts face the board, so the lens side is +Z;
        # one flat crease turns it over, every other joint is a bend about an axis in the cable and keeps it
        sign = 1.0 if d[0].cross(w[0]).Z > 0 else -1.0
        normal = [d[i].cross(w[i]).normalized() * sign for i in range(len(d))]
        creases, planar = 0, 0.0
        for i in range(1, len(d)):
            if i == fold:
                flat = Vector(d[i].X, d[i].Y, 0).normalized()
                after = flat.cross(w[i]).normalized() * sign
                if abs(after.Z + 1) < 0.05: creases += 1          # +Z before, -Z after: one fold-over
                else: fails.append(f"crease does not turn the cable over ({after.Z:.2f})")
            else:
                planar += math.degrees(math.asin(min(1, abs(w[i - 1].dot(d[i])))))
        a = math.radians(h)
        lens = Vector(math.cos(a), 0, math.sin(a))                  # the camera looks along the head X axis
        err = math.degrees(math.acos(max(-1, min(1, normal[-1].dot(lens)))))
        yaw = math.degrees(math.acos(min(1, abs(w[-1].Y))))
        widths = [s_ for s_ in G.ribbon_segments(pts, width, part["add"][0]["ribbon"]["t"], fold)]
        tot = ln + part["insertion"]; slack = part["length_limit"] - tot
        lines.append(f"  head{h:+4.0f}: path {ln:5.1f} total {tot:5.1f} slack {slack:4.1f} | creases {creases} | lens side off the lens axis {err:4.1f} deg | run-out in its plane {planar:4.1f} deg over {sum((G.V(pts[i + 1]) - G.V(pts[i])).length for i in range(fold, len(d))):.0f} mm | yaw at camera {yaw:3.1f} deg")
        if slack < 3.0: fails.append(f"cable slack {slack:.1f} < 3 at head {h}")
        if err > 5.0: fails.append(f"lens side ends {err:.0f} deg from forward at head {h}")
        if creases != 1: fails.append("crease count changed")
        if planar > 20: fails.append(f"cable turns {planar:.0f} deg in its own plane")
    return lines, fails

def cable_vs_head(L, base, h):
    """the stretch of flat cable that does not turn with the head, against every part that does"""
    out = {}
    heads = [p["name"] for p in L["parts"] if p["group"] == "head" and p["kind"] not in FLEX]
    heads += ["screw_" + s["name"] for s in L["screws"] if s["group"] == "head"]
    flags = [p[3] for p in next(p for p in L["parts"] if p["name"] == "camera_cable")["add"][0]["ribbon"]["pts"]]
    hp = (L["joints"]["head"]["axis_point"][0], L["joints"]["head"]["axis_point"][2])
    if True:
        pts, w, t, fold = G.cable_points(L, h)
        segs = G.ribbon_segments(pts, w, t, fold)
        fixed = [(x, bb(x)) for i, x in enumerate(segs[:len(flags) - 1]) if not flags[i] and not flags[i + 1]] + [(segs[-1], bb(segs[-1]))]
        for n in heads:
            posed = [(x, bb(x)) for x in G.rot_y(base[n], hp, h).solids()]
            d = 9.0
            for a, ba in fixed:
                for b, bb_ in posed:
                    if all(ba[i] <= bb_[i + 3] + 1 and bb_[i] <= ba[i + 3] + 1 for i in range(3)): d = min(d, a.distance_to(b))
            k = ("camera_cable(fixed)", n)
            if d < 1.0 and d < out.get(k, (9,))[0]: out[k] = (d, f"head{h:+.0f}")
    return out

# ---------------------------------------------------------------- what shows at the neck (head 0)
def ids(items, view, scale=8):
    """orthographic id buffer: items = [(tri, id)], view = direction of sight"""
    d = np.array(view, float); d /= np.linalg.norm(d)
    u = np.array((0.0, 0, 1) if abs(d[2]) < 0.99 else (0.0, 1, 0)); u -= d * u.dot(d); u /= np.linalg.norm(u); r = np.cross(d, u)
    allp = np.concatenate([t.reshape(-1, 3) for t, _ in items])
    x0, y1 = (allp @ r).min(), (allp @ u).max()
    W, H = int(((allp @ r).max() - x0) * scale) + 2, int((y1 - (allp @ u).min()) * scale) + 2
    img = np.zeros((H, W), np.int32); zb = np.full((H, W), 1e9)
    for tris, k in items:
        for tri in tris:
            px = (tri @ r - x0) * scale; py = (y1 - tri @ u) * scale; z = tri @ d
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
            zb[ay:by, ax:bx][m] = zz[m]; img[ay:by, ax:bx][m] = k
    return img, y1, scale

HIDE = ("main_board", "head_servo", "camera_cable")
# closure at head 0, arm low: (direction of sight, {part: mm2 allowed and why})
CLOSED = dict(
    top=((0, 0, -1), dict(main_board=6.0, speaker=140, camera_cable=12, head_servo=6, head_horn=0.5)),      # BOOT and RESET holes, grille, cable beside the hood, 0.2 seam of the hood
    behind=((1, 0, 0), dict(aht20=9, head_servo=8, head_horn=6, lcd=6, motor_rear_right=2)),                                      # its vent, slit over the hood where the servo ear passes, motor shaft
    rear_iso=((0.72, -0.6, -0.45), dict(main_board=5, aht20=9, speaker=99, camera_cable=30, head_servo=12, head_horn=30)),
    front_iso=((-0.75, -0.6, -0.45), dict(main_board=1, camera_cable=12, head_servo=3, tof=99, camera=99, ir_led=99, ir_rx=99, lcd=600, mic_gasket=30, audio=3)))
SHOWN = ("track_", "battery_swell", "dock_screw", "cliff_", "slide_switch", "magnet")      # outside on purpose

def tessellated(posed):
    names = [n for n, (m, s) in posed.items() if m["kind"] != "volume"]
    items = []
    for k, n in enumerate(names, 1):
        tri = []
        for s in posed[n][1].solids():
            v, t = s.tessellate(0.1, 0.4)
            P = np.array([(p.X, p.Y, p.Z) for p in v])
            if len(t): tri.append(P[np.array(t)])
        if tri: items.append((np.concatenate(tri), k))
    return names, items

def closure(posed):
    """what of the inside shows from above, from behind and in the two iso views; wires are reported, not judged"""
    names, items = tessellated(posed)
    lines, fails = [], []
    for label, (view, allow) in CLOSED.items():
        img, _, scale = ids(items, view)
        area = {}
        for k, n in enumerate(names, 1):
            kind = posed[n][0]["kind"]
            if kind in ("printed", "screw", "volume") or n.startswith(SHOWN): continue
            a = float((img == k).sum()) / scale ** 2
            if a > 0.1: area["wires" if kind == "wire" else n] = area.get("wires" if kind == "wire" else n, 0) + a
        bad = {n: round(a, 1) for n, a in area.items() if n != "wires" and a > allow.get(n, 0.5)}
        lines.append(f"  {'ok' if not bad else 'FAIL':4s} {label:10s} " + (", ".join(f"{n} {a:.1f}" for n, a in sorted(area.items(), key=lambda q: -q[1])) or "nothing") + (f"   too much: {bad}" if bad else ""))
        if bad: fails.append(f"open from {label}: {bad}")
    return lines, fails

def visibility(posed):
    """posed: {name: (meta, shape)} at head 0, arm low. Pixels of board, servo or cable seen above Z 38"""
    names, items = tessellated(posed)
    lines, fails = [], []
    for label, view in (("front", (-1, 0, 0)), ("left side", (0, -1, 0)), ("right side", (0, 1, 0))):
        img, y1, scale = ids(items, view)
        rows = int((y1 - 40.7) * scale)        # above the chassis top: the USB and J12 openings are not the neck
        seen, where = {}, []
        for k, n in enumerate(names, 1):
            if n.split('#')[0] in HIDE:
                c = int((img[:rows] == k).sum())
                if c:
                    seen[n.split('#')[0]] = seen.get(n.split('#')[0], 0) + c / scale ** 2
                    yy, xx = np.nonzero(img[:rows] == k)
                    where.append(f"{n.split('#')[0]} Z {(y1 - yy.max() / scale):.1f}..{(y1 - yy.min() / scale):.1f} cols {xx.min() / scale:.0f}..{xx.max() / scale:.0f}")
        lines.append(f"  {label:10s} " + (", ".join(f"{n} {a:.1f} mm2" for n, a in seen.items()) if seen else "nothing of board, servo or cable"))
        lines.extend("             " + w for w in where)
        if sum(seen.values()) > 3.0:      # slivers along the lift bearing notch fails.append(f"neck not closed from the {label}: {seen}")
            fails.append(f"neck not closed from the {label}: {seen}")
    return lines, fails

# ---------------------------------------------------------------- face plate inside the rim, tongues inside the hull
def face_rim(L, base):
    """the plate must leave LAND of flat face after the rim fillet; nothing may stick out of the head outline"""
    lines, fails = [], []
    h = L["interfaces"]["hull"]; rim = h["face_rim"]
    side, sec, plate = h["head_side_XZ_r"], h["head_section_YZ_r"], G.round_poly(h["face_plate_YZ_r"], 24)
    x = max(p[0] for p in side)
    flat = [p[1] for p in side if abs(p[0] - x) < 1e-6]
    tang = lambda p, q: rim["fillet"] * math.tan(math.radians((90 - math.degrees(math.atan2(abs(q[1] - p[1]), abs(q[0] - p[0])))) / 2))
    i = [k for k, p in enumerate(side) if abs(p[0] - x) < 1e-6]
    lo, hi = sorted(i, key=lambda k: side[k][1])
    n = len(side)
    other = lambda k: side[(k + 1) % n] if (k + 1) % n not in i else side[k - 1]
    zlo = side[lo][1] + rim["fillet"] * math.tan(math.radians((90 + math.degrees(math.atan2(other(lo)[1] - side[lo][1], x - other(lo)[0]))) / 2))
    zhi = side[hi][1] - tang(side[hi], other(hi))
    from_edge = []
    outline = G.round_poly(sec, 48)
    for y, z in plate:
        d = min(seg_dist((y, z, 0), (*outline[k - 1], 0), (*outline[k], 0)) for k in range(len(outline))) - rim["fillet"]
        from_edge.append(min(d, z - zlo, zhi - z))
    land = min(from_edge)
    ok = land >= 0.795
    lines.append(f"  {'ok' if ok else 'FAIL':4s} flat land round the face plate after a {rim['fillet']} rim fillet: {land:.2f} mm (need 0.80)")
    if not ok: fails.append(f"face plate {land:.2f} from the rim")
    # every surface point above Z 50 against the exact side and front outlines (both convex); works for true arcs and for chords
    def beyond(p, outline):
        q = np.array(outline); d = np.roll(q, -1, 0) - q; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
        n = np.stack([d[:, 1], -d[:, 0]], 1) * np.sign(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))
        return (p @ n.T - np.sum(q * n, 1)).max(1)
    p = np.concatenate([np.array([(v.X, v.Y, v.Z) for v in s.tessellate(0.02, 0.1)[0]]) for s in base["head_front"].solids()])
    p = p[(p[:, 2] > 50) & (p[:, 0] > 75.1)]
    over = np.maximum(beyond(p[:, [0, 2]], G.round_poly(side, 64)), beyond(p[:, 1:], G.round_poly(sec, 64)))
    k = int(over.argmax())
    big = over[k] > 0.05
    lines.append(f"  {'ok' if not big else 'FAIL':4s} head_front beyond its hull above Z 50: {max(over[k], 0):.2f} mm (limit 0.05)" + (f" at {[round(float(v), 1) for v in p[k]]}" if big else ""))
    if big: fails.append(f"head_front sticks out of the hull by {over[k]:.2f}")
    return lines, fails
