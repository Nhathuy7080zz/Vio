"""Measurements behind check_layout.py: screws, assembly, walls and wedges, static fits, wires, cable, drive, look.
Every function gets the context C of check_layout.py and returns (lines, fails)."""
import math
import numpy as np
from scipy.spatial import ConvexHull
from build123d import Vector
import layout as G
import datums as D
import fastgeo as F

FLEX = ("wire", "ribbon", "volume")
AX = "xyz"

def cyl(p0, p1, r): return G.cylinder(p0, p1, r).wrapped

def tube(o, u, a, b, r0, r1):
    """ring from a to b along the unit vector u"""
    return G.as_shape(G.cylinder(o + u * a, o + u * b, r1).cut(G.cylinder(o + u * a, o + u * b, r0))).wrapped

# ---------------------------------------------------------------- outlines
def outlines(L):
    """every drawn outline must be simple: no crossing of its own lines, no sides under 0.02 (CAD kernels disagree about them)"""
    fails = []; n = 0
    def walk(q):
        if isinstance(q, dict):
            for k, v in q.items():
                if k in ("prism", "rprism"): yield v
                else: yield from walk(v)
        elif isinstance(q, list):
            for v in q: yield from walk(v)
    for p in L["parts"]:
        seen = set()
        for q in walk([p.get(k) or [] for k in ("add", "sub", "add_after", "sub_after")]):
            n += 1; P = np.array(G.round_poly(q["pts"], 6)); A, B = P, np.roll(P, -1, 0); m = len(P); why = ""
            d = B - A; ln = np.hypot(*d.T)
            c = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
            i, j = np.triu_indices(m, 1); ok = (j - i > 1) & (j - i < m - 1); i, j = i[ok], j[ok]
            s1, s2 = c(d[i], A[j] - A[i]), c(d[i], B[j] - A[i]); s3, s4 = c(d[j], A[i] - A[j]), c(d[j], B[i] - A[j])
            x = (s1 * s2 < -1e-9) & (s3 * s4 < -1e-9)
            if x.any(): k = np.argmax(x); why = f"crosses itself near {np.round((A[i[k]] + B[i[k]] + A[j[k]] + B[j[k]]) / 4, 1).tolist()}"
            elif ln.min() < 0.02: why = f"has a side of {ln.min():.3f} at {np.round(A[ln.argmin()], 1).tolist()}"
            key = (q["plane"], why)
            if why and key not in seen: seen.add(key); fails.append(f"{p['name']}: outline in {q['plane']}, {min(q['frm'], q['to']):.1f}..{max(q['frm'], q['to']):.1f}, {why}")
    return [f"  {n} outlines looked at"] + ["  FAIL " + f for f in fails], fails

# ---------------------------------------------------------------- screws
def bears_on(s):
    """the part under the head"""
    if s.get("bears"): return s["bears"], ""
    rest = [n for n in s["into"] if n != s["thread"]]
    return (rest[0], " (no 'bears' in the layout, taken from 'into')") if rest else (None, "")

def screws(C):
    """thread engagement as the ring between pilot and shank; bearing as the ring under the head"""
    L, lines, fails = C.L, [], []
    for s in L["screws"]:
        d = L["screw_dims"][s["size"]]
        o, u = G.V(s["seat"]), G.V(s["dir"]).normalized()
        ri = {"M1.6": 0.66, "M2": 0.87, "M3": 1.27}[s["size"]]
        t = s["thread"]
        if t not in C.B: fails.append(f"screw {s['name']}: thread part {t} does not exist"); continue
        got = F.common_volume(tube(o, u, 0, s["length"], ri, d["shank_r"]), C.B[t].raw) / (math.pi * (d["shank_r"] ** 2 - ri ** 2))
        if t.startswith("motor_"): need, why = 1.5, "metal thread, N20 face plate"
        elif t in ("head_horn", "lift_horn"): need, why = 1.75, "full thickness of the servo horn"
        else: need, why = 3.0, "plastic"
        ok = got >= need - 0.05
        b, note = bears_on(s)
        if b is None or b not in C.B:
            fails.append(f"screw {s['name']}: nothing named under its head ({b})"); area, others = 0.0, {}
        else:
            r0 = d.get("clearance_d", 2 * d["shank_r"]) / 2
            ring = tube(o, u, 0.0, 0.1, r0, d["head_r"]); full = math.pi * (d["head_r"] ** 2 - r0 ** 2) * 0.1
            area = F.common_volume(ring, C.B[b].raw) / full
            others = {n: round(F.common_volume(ring, C.B[n].raw) / full, 2) for n in s["into"] if n != b and n in C.B}
            others = {n: v for n, v in others.items() if v > 0.05}
            if area < 0.5 and not C.excused("bears", s["name"], None): fails.append(f"screw {s['name']}: {100 * area:.0f} % of its head bears on {b}")
            if b == t: fails.append(f"screw {s['name']} holds {b} to itself")
        lines.append(f"  {'ok' if ok and area >= 0.5 else 'FAIL':4s} {s['name']:18s} {s['size']}x{s['length']:<4g} thread in {t:16s} {got:5.2f} mm (need {need}, {why}); head on {b} {100 * area:3.0f} %{note}" + (f", also on {others}" if others else ""))
        if not ok: fails.append(f"screw {s['name']} engages {got:.2f} mm in {t}")
    for n in ("dock_screw_left", "dock_screw_right"):         # bought parts with an M3 thread cut into the floor
        q = next(p for p in L["parts"] if p["name"] == n)["add"][-1]["cyl"]
        x, y = q[0][0], q[0][1]
        got = F.common_volume(tube(G.V((x, y, q[0][2])), G.V((0, 0, 1)), 0, q[1][2] - q[0][2], 1.27, 1.5), C.B["chassis"].raw) / (math.pi * (1.5 ** 2 - 1.27 ** 2))
        ok = got >= 2.95
        lines.append(f"  {'ok' if ok else 'FAIL':4s} {n:18s} M3     thread in chassis          {got:5.2f} mm (need 3.0, plastic)")
        if not ok: fails.append(f"{n} engages {got:.2f} mm")
    return lines, fails

# ---------------------------------------------------------------- assembly
def installed_before(L, k, also=()):
    """parts and screws on the robot before step k. A screw of a sub-assembly on the bench counts only when its parts are there, or travel now (also)"""
    have, scr = [], []
    for st in L["assembly"][:k]:
        for m in st["moves"]:
            if not m["into"]: have += m["parts"]
        scr += st["screws"]
    into = {s["name"]: set(s["into"]) for s in L["screws"]}
    return have, [s for s in scr if into[s] <= set(have) | set(also)]

def rigid(C, names):
    """[(name, raw, box)] of the solids that can be in the way"""
    return [(n, s, F.box_of(s)) for n in names if n in C.B and C.metas[n]["kind"] not in FLEX for s in F.solids(C.B[n].raw)]

SPLINE = {("head_horn", "head_servo"), ("lift_horn", "lift_servo"), ("head_servo", "head_horn"), ("lift_servo", "lift_horn")}      # pressed on by design

def sweep(movers, obs, path, about, seated_ok=0.5):
    """1 mm / 1 deg steps. movers, obs: [(name, raw, box)] -> {pair: (mm3, offset)}. Up to 0.017 aside is no collision"""
    seated, worst = {}, {}
    def at(off):
        m = F.turn_y(about, off[3]) if abs(off[3]) > 1e-6 else np.eye(4)
        return F.shift(*off[:3]) @ m
    def clash(off):
        here, m = {}, at(off)
        for n, s, _ in movers:
            t = F.place(s, m); bt = F.box_of(t)
            for o, q, bq in obs:
                if (n, o) in SPLINE or F.gap(bt, bq) > 0: continue
                if F.slides(t, q): continue
                v = F.common_volume(t, q)
                if v > 0.01: here[(n, o)] = here.get((n, o), 0) + v
        return here
    path = [np.array(p, float) for p in path]
    seated = clash(path[-1])
    for a, b in zip(path, path[1:]):
        steps = max(1, int(math.ceil(max(np.linalg.norm(b[:3] - a[:3]) / 1.0, abs(b[3] - a[3]) / 1.0))))
        for i in range(steps):
            off = a + (b - a) * i / steps
            for key, v in clash(off).items():
                if v > max(0.5, seated.get(key, 0) + 0.5) and v > worst.get(key, (0,))[0]: worst[key] = (v, [round(float(q), 1) for q in off])
    for key, v in seated.items():
        if v > seated_ok: worst[(key[0], key[1] + " (seated)")] = (v, [0, 0, 0])
    return {f"{a} -> {b}": (round(v, 1), o) for (a, b), (v, o) in worst.items()}

def sweep_move(C, k, j):
    st = C.L["assembly"][k]; m = st["moves"][j]
    if m["flexible"]: return None
    if m["into"]:                  # on the bench: what went into the same part before is in the way
        names = list(m["into"]) + [p for q in st["moves"][:j] if q["into"] and q["into"][0] == m["into"][0] for p in q["parts"]]
    else:
        names, scr = installed_before(C.L, k, m["parts"])
        for q in st["moves"][:j]:
            if not q["into"]: names += q["parts"]
        names += ["screw_" + s for s in scr]
    along = [n for n in names if n.startswith("screw_") and set(C.metas[n]["holds"]) <= set(m["parts"])]        # already turned into the parts that move
    return sweep(rigid(C, m["parts"] + along), rigid(C, [n for n in names if n not in m["parts"] + along]), m["path"], m["tilt_about"])

def fat_board(C):
    """58 x 39 x 1.76 board along the stated path. It may sit up to 0.15 higher or lower and 0.5 deg off: the hand does that"""
    lines, fails = [], []
    for k, st in enumerate(C.L["assembly"]):
        for j, m in enumerate(st["moves"]):
            if "main_board" not in m["parts"]: continue
            z = C.L["board"]["z_battery_face"]; x = C.L["board"]["x_offset"]
            slab = G.prim(dict(box=[x, x + 58, -19.5, 19.5, z, z + 1.76])).wrapped
            names, scr = installed_before(C.L, k)
            for q in st["moves"][:j]:
                if not q["into"]: names += q["parts"]
            obs = [o for o in rigid(C, names + ["screw_" + s for s in scr]) if o[0] not in m["parts"]]
            used, bad = 0.0, []
            path = [np.array(p, float) for p in m["path"]]
            tries = sorted([(abs(dz) + abs(da) * 0.1, dz, da) for dz in np.arange(-0.15, 0.151, 0.05) for da in (0, 0.25, -0.25, 0.5, -0.5)])
            for a, b in zip(path, path[1:]):
                steps = max(1, int(math.ceil(max(np.linalg.norm(b[:3] - a[:3]) / 0.5, abs(b[3] - a[3]) / 0.5))))
                for i in range(steps + 1):
                    if len(bad) > 3: break                       # proven stuck
                    off = a + (b - a) * i / steps
                    for c, dz, da in tries:
                        pose = F.place(slab, F.shift(off[0], off[1], off[2] + dz) @ F.turn_y(m["tilt_about"] or (x, z), off[3] + da)); bp = F.box_of(pose)
                        if all(F.gap(bp, bo) > 0.1 or F.slides(pose, o) for _, o, bo in obs): used = max(used, c); break
                    else: bad.append([round(float(v), 2) for v in off])
            lines.append(f"  {'ok' if not bad else 'FAIL':4s} 58 x 39 x 1.76 board along the path of step {k + 1}: " + (f"free, at most {used:.2f} beside the drawn path" if not bad else f"stuck at {bad[:4]}"))
            if bad: fails.append(f"a 1.76 board does not go in: {bad[:2]}")
    if not lines: fails.append("no assembly step brings the board in")
    return lines, fails

def battery_out(C):
    """the finished robot without battery_lid: the cell comes out upwards"""
    keep = [n for n, m in C.metas.items() if n not in ("battery", "thermistor", "battery_lid", "battery_strip", "battery_swell") and m["kind"] not in FLEX and not (m["kind"] == "screw" and "battery_lid" in m["holds"])]
    hit = sweep(rigid(C, ["battery"]), [o for o in rigid(C, keep) if o[2][5] > 38 and o[2][0] < 60], [[0, 0, 45, 0], [0, 0, 0, 0]], None)
    return [f"  {'ok' if not hit else 'FAIL':4s} battery straight up out of the finished robot, battery_lid off: {hit or 'free'}"], [f"battery does not come out: {hit}"] if hit else []

def driver(C, k, name):
    L = C.L; st = L["assembly"][k]
    sc = next(s for s in L["screws"] if s["name"] == name)
    bench = st.get("bench_screws", {}).get(name)
    if bench: names = list(bench)
    else:
        names, scr = installed_before(L, k, [n for m in st["moves"] if not m["into"] for n in m["parts"]])
        for m in st["moves"]:
            if not m["into"]: names += m["parts"]
        names += ["screw_" + s for s in scr + st["screws"] if s != name]
    d = L["screw_dims"][sc["size"]]
    u = G.V(sc["dir"]).normalized(); o = G.V(sc["seat"]) - u * (d["head_h"] + 0.05)
    drv = cyl(o, o - u * sc.get("driver_length", 40), 1.4 if sc["size"] == "M1.6" else 1.6); bd = F.box_of(drv)
    hit = {}
    for n, s, b in rigid(C, names):
        if F.gap(bd, b) > 0 or F.free(drv, s): continue
        v = F.common_volume(drv, s)
        if v > 0.5: hit[n] = round(hit.get(n, 0) + v, 1)
    return hit

def assembly_coverage(L):
    fails = []
    moved = [n for st in L["assembly"] for m in st["moves"] for n in m["parts"]]
    for p in L["parts"]:
        if p["kind"] not in FLEX and p["name"] not in moved: fails.append(f"{p['name']} is in no assembly step")
    done = [s for st in L["assembly"] for s in st["screws"]]
    for s in L["screws"]:
        if done.count(s["name"]) != 1: fails.append(f"screw {s['name']} is not turned in exactly one assembly step")
    return fails

# ---------------------------------------------------------------- walls, wedges, printing
def clusters(pts, t, per, size=6.0):
    out, groups = [], {}
    for p, th in zip(pts, t): groups.setdefault(tuple((p // size).astype(int)), []).append((th, p))
    for g in groups.values():
        c = np.mean([q[1] for q in g], axis=0)
        out.append((round(len(g) * per, 1), round(float(min(q[0] for q in g)), 2), [round(float(v), 1) for v in c]))
    return sorted(out, reverse=True)

SKIN = ("chassis", "rear_cover", "head_rear", "head_front")
def walls(C, name):
    """rays into the material from every 0.35 mm of surface. Wall: the ray leaves through a face within 26 deg of parallel, need 1.2.
    Wedge: 26 to 45 deg and under 0.4 thick: an edge that the nozzle cannot fill"""
    R = F.Rays(C.B[name].tri)
    pts, nn, per = R.sample(0.35)
    t, face = R.first(pts - nn * 0.002, -nn, 2.5)
    t = t + 0.002; cos = -np.einsum("ij,ij->i", face, nn)
    wall, wedge = cos > 0.9, (cos > 0.7) & (cos <= 0.9)
    m = wall & (t < 1.17); thin = clusters(pts[m], t[m], per)
    m = (wedge | wall) & (t < 0.4); sharp = clusters(pts[m], t[m], per)
    skin = []
    if name in SKIN:
        m = np.nonzero(wall & (t >= 1.17) & (t < 1.95))[0]
        out, _ = R.first(pts[m] + nn[m] * 0.002, nn[m])
        m = m[np.isinf(out)]; skin = clusters(pts[m], t[m], per)
    lines, fails = [], []
    size = [c for c in thin if c[0] >= 1.5]; sp = [c for c in sharp if c[0] >= 1.0]
    bad = [c for c in size if not C.excused("wall", name, c)]; badw = [c for c in sp if not C.excused("wedge", name, c) and not C.excused("wall", name, c)]
    lines.append(f"  {name:14s} under 1.2: {len(bad)} unexplained, {len(size) - len(bad)} listed; wedges under 0.4: {len(badw)} unexplained, {len(sp) - len(badw)} listed; {sum(c[0] for c in thin if c[0] < 1.5):.0f} mm2 of edge specks")
    for c in bad[:25]: lines.append(f"      FAIL wall  {c[0]:6.1f} mm2, thinnest {c[1]:.2f} at {c[2]}")
    for c in size:
        if c not in bad: lines.append(f"      exc  wall  {c[0]:6.1f} mm2, thinnest {c[1]:.2f} at {c[2]}  {C.excused('wall', name, c)}")
    for c in badw[:15]: lines.append(f"      FAIL wedge {c[0]:6.1f} mm2 thinner than 0.4 at {c[2]}")
    big = [c for c in skin if c[0] >= 4]
    if big: lines.append(f"      outer skin 1.2..2.0: {sum(c[0] for c in big):.0f} mm2 at " + ", ".join(f"{c[2]} {c[1]}" for c in big[:6]))
    if bad: fails.append(f"{name}: {len(bad)} thin walls")
    if badw: fails.append(f"{name}: {len(badw)} wedge edges under 0.4")
    return lines, fails

DOWN = {"-Z": (0, 0, -1), "+Z": (0, 0, 1), "-X": (-1, 0, 0), "+X": (1, 0, 0), "-Y": (0, -1, 0), "+Y": (0, 1, 0)}
def printing(C, name):
    """face on the bed, area that needs support, and how much of that nobody can reach from outside"""
    down = C.metas[name].get("print_down") or {"track_left": "-Y", "track_right": "+Y"}.get(name)
    if not down: return [f"  FAIL {name:16s} no print_down in the layout"], [f"{name} has no stated print face"]
    d = np.array(DOWN[down] if isinstance(down, str) else down, float); d /= np.linalg.norm(d); R = F.Rays(C.B[name].tri)
    if not isinstance(down, str): down = "tilted"
    pts, nn, per = R.sample(0.8)
    h = pts @ -d; low = (R.tri @ -d).min(); c = nn @ d
    bed = float((c > 0.999)[h < low + 0.05].sum() * per)
    over = np.nonzero((c > 0.7072) & (h > low + 0.15))[0]
    room, _ = R.first(pts[over] + d * 0.01, np.tile(d, (len(over), 1)))       # what is under it: the bed or the part itself
    base = np.eye(3)[np.argmin(np.abs(d))]; u = np.cross(d, base); u /= np.linalg.norm(u); v = np.cross(d, u)
    p = pts[over] + d * np.minimum(np.where(np.isinf(room), h[over] - low, room), 3.0)[:, None] * 0.5
    seen = np.zeros(len(over), bool)
    for a in np.arange(0, 360, 22.5):
        r = math.cos(math.radians(a)) * u + math.sin(math.radians(a)) * v
        for tilt in (0.0, 0.5, -0.5):
            q = r + tilt * d; q /= np.linalg.norm(q)
            t, _ = R.first(p, np.tile(q, (len(p), 1))); seen |= np.isinf(t)
    hidden = clusters(pts[over][~seen], h[over][~seen] - low, per); hid = sum(c[0] for c in hidden)
    ok = bed >= 12 and hid < 8
    lines = [f"  {'ok' if ok else 'look':4s} {name:16s} {down} down: {bed:6.0f} mm2 on the bed, {len(over) * per:6.0f} mm2 steeper than 45 deg above it, {hid:4.0f} mm2 of that out of reach" + (f" at {[c[2] for c in hidden[:3]]}" if hid >= 8 else "")]
    return lines, [] if bed >= 12 else [f"{name} stands on {bed:.0f} mm2 only"]

# ---------------------------------------------------------------- static fits: how far can one part travel in the other
def travel(Ra, Rb, box, reach=2.0):
    """play of mesh a in b along -x +x -y +y -z +z (reach = more than that); a is taken 0.02 smaller"""
    out = []
    def near(R):
        p, n, _ = R.sample(0.4, 60000)
        p = np.concatenate([p, R.tri.reshape(-1, 3) * 0.98 + R.tri.mean(1).repeat(3, 0) * 0.02]); n = np.concatenate([n, R.nrm.repeat(3, 0)])
        m = np.all((p > np.array(box[:3]) - reach) & (p < np.array(box[3:]) + reach), axis=1)
        return p[m], n[m]
    pa, na = near(Ra); pb, nb = near(Rb)
    for k in range(3):
        for s in (-1, 1):
            d = np.zeros(3); d[k] = s; best = reach
            for R, p, n, e in ((Rb, pa, na, d), (Ra, pb, nb, -d)):
                m = n @ e > 0.2                                              # only faces that look where the part goes
                if not m.any(): continue
                t, f = R.first(p[m] - n[m] * 0.02 - e * 0.0, np.tile(e, (int(m.sum()), 1)), reach + 0.05)
                hit = np.einsum("ij,j->i", f, e) < -0.2
                if hit.any(): best = min(best, max(0.0, float(np.quantile(t[hit], 0.0)) - 0.02))
            out.append(best)
    return out

def fits(C, pairs):
    """pairs: static neighbours nearer than 1 mm. An axis is a fit when the part is caught on both sides"""
    lines, fails, rays = [], [], {}
    lines.append("  gap per side (half of the play) where a part is caught on both sides; need 0.2 printed on printed, 0.4 round an unmeasured bought part")
    ray = lambda n: rays.setdefault(n, F.Rays(C.B[n].tri))
    clamp = lambda a, b, k: any(a in s["into"] and b in s["into"] and abs(s["dir"][k]) > 0.9 * math.hypot(*s["dir"]) for s in C.L["screws"])
    for a, b in pairs:
        ka, kb = C.metas[a], C.metas[b]
        ba, bb = F.tri_box(C.B[a].tri), F.tri_box(C.B[b].tri)
        box = [max(ba[i], bb[i]) for i in range(3)] + [min(ba[i + 3], bb[i + 3]) for i in range(3)]
        t = travel(ray(a), ray(b), box)
        need = 0.4 if any(m["kind"] == "bought" and m.get("unmeasured") for m in (ka, kb)) else 0.2
        cells = []
        for k in range(3):
            lo, hi = t[2 * k], t[2 * k + 1]
            if lo >= 2.0 or hi >= 2.0: continue
            side = (lo + hi) / 2; tag = ""
            if side < need - 0.021:
                e = C.excused("fit", f"{a}|{b}", None, side, AX[k]) or C.excused("fit", f"{b}|{a}", None, side, AX[k])
                if e: tag = f" listed: {e}"
                elif side < 0.03 and clamp(a, b, k): tag = " clamped by a screw"
                else: tag = " TIGHT"; fails.append(f"fit {a}|{b} {AX[k]} {side:.2f} per side, need {need} or a reason in `exceptions`")
            cells.append(f"{AX[k]} {side:.2f}{tag}")
        if cells: lines.append(f"  {a:18s} {b:18s} " + "; ".join(cells))
    return lines, fails

# ---------------------------------------------------------------- soldered wire ends on the handoff holes (board frame)
HOLES = {"w_motor_left": ((22.7, 37.85), (32.7, 37.85)), "w_motor_right": ((26.0, 11.20), (36.0, 11.20)),
         "w_servo_head": ((21.7, 26.69), (25.7, 26.69)), "w_servo_lift": ((31.25, 17.3), (31.25, 21.3)),
         "w_switch": ((53.98, 6.7), (53.98, 9.7)), "w_audio": ((56.82, 12.4), (56.82, 32.4)),
         "w_dock_left": ((23.7, 32.82), (26.3, 32.82)), "w_dock_right": ((23.7, 32.82), (26.3, 32.82)),
         "w_thermistor": ((23.9, 16.10), (26.4, 16.10))}

def seg_dist(p, a, b):
    p, a, b = (np.array(v, float) for v in (p, a, b)); d = b - a
    t = 0.0 if d.dot(d) == 0 else max(0.0, min(1.0, (p - a).dot(d) / d.dot(d)))
    return float(np.linalg.norm(p - a - d * t))

def wire_holes(L):
    lines, fails = [], []
    parts = {p["name"]: p for p in L["parts"]}
    for n, (h0, h1) in HOLES.items():
        if n not in parts: fails.append(f"no wire {n}"); continue
        a, b = [(h[0] + 13, h[1] - 19.5) for h in (h0, h1)]           # robot = board x + 13, y - 19.5
        best = (9e9, None)
        for prim in parts[n]["add"]:
            if "path" in prim:
                for p in (prim["path"][0][0], prim["path"][0][-1]):
                    best = min(best, (seg_dist(p[:2], a, b) + max(0, min(abs(p[2] - 34.6), abs(p[2] - 33.0)) - 1.0), [round(v, 1) for v in p]))
            elif "box" in prim:                                       # a flat bundle modelled as a box over the row
                x0, x1, y0, y1, z0, z1 = prim["box"]
                best = min(best, (max(max(x0 - a[0], a[0] - x1, 0), max(y0 - a[1], 0), max(b[1] - y1, 0)), [round(v, 1) for v in (x0, (y0 + y1) / 2, z0)]))
        d, end = best; ok = d <= 1.0
        lines.append(f"  {'ok' if ok else 'FAIL':4s} {n:16s} holes X {a[0]:.1f}..{b[0]:.1f} Y {a[1]:.1f}..{b[1]:.1f}  end {end}  off {d:.1f}")
        if not ok: fails.append(f"{n} ends {d:.1f} mm from its holes")
    return lines, fails

# ---------------------------------------------------------------- drive
def drivetrain(C):
    """rib in groove, D flats, axles where datums.py says, belt length, pitch radii and their ratio"""
    L, lines, fails = C.L, [], []
    w = L["joints"]["wheels"]; tr = L["interfaces"]["track"]["tread"]
    side = (tr["groove_width"] - tr["rib_width"]) / 2
    ok = 0 < side < 1 and tr["groove_depth"] > tr["rib_height"]
    lines.append(f"  {'ok' if ok else 'FAIL':4s} rib {tr['rib_width']} x {tr['rib_height']} in groove {tr['groove_width']} x {tr['groove_depth']}: {side:.2f} per side")
    if not ok: fails.append("track rib does not fit the wheel groove")
    y = sum(w["track_y_abs"]) / 2
    for n, s in (("track_left", 1), ("track_right", -1)):
        got = F.common_volume(cyl((49, s * y, D.TT + 0.4), (49, s * y, D.TT + 0.7), 0.2), C.B[n].raw) > 0.01
        if not got: fails.append(f"{n} has no centre rib")
        lines.append(f"  {'ok' if got else 'FAIL':4s} {n} rib present")
        lo = F.tri_box(C.B[n].tri)[2]
        if abs(lo) > 0.06: fails.append(f"{n} stands at Z {lo:.2f}, not on the floor")
    for n in ("wheel_front_left", "wheel_rear_right"):
        s = 1 if n.endswith("left") else -1; ax = w["front_axle"] if "front" in n else w["rear_axle"]
        R = F.Rays(C.B[n].tri)                                      # bore profile at |Y| 27: a D has one flat nearer to the axis
        a = np.radians(np.arange(0, 360, 5)); o = np.tile((ax[0], s * 27.0, ax[1]), (len(a), 1))
        t, _ = R.first(o, np.stack([np.cos(a), 0 * a, np.sin(a)], 1), 6.0)
        got = np.isfinite(t).all() and t.min() < t.max() - 0.3
        if not got: fails.append(f"{n} bore has no flat")
        lines.append(f"  {'ok' if got else 'FAIL':4s} {n} D bore: flat {t.min():.2f}, round {np.median(t):.2f} from the axis")
    for k, want in (("front_axle", D.FRONT), ("rear_axle", D.REAR)):
        if math.dist(w[k], want) > 0.61: fails.append(f"{k} is {w[k]}, datums say {want}")
    p = w.get("pitch_radius") or {}
    if not {"front", "rear"} <= set(p): fails.append("joints.wheels.pitch_radius {front, rear} is missing")
    else:
        ratio = p["front"] / p["rear"]; rpm = 300
        v = {k: 2 * math.pi * p[k] * rpm / 60 for k in ("front", "rear")}
        lines.append(f"  pitch radii front {p['front']:.2f} (drives the left track), rear {p['rear']:.2f} (right track), ratio {ratio:.4f}; no-load speed at {rpm} rpm {v['front']:.0f} / {v['rear']:.0f} mm/s")
        for k, ax in (("front", w["front_axle"]), ("rear", w["rear_axle"])):
            if not ax[1] - D.TT - 0.6 <= p[k] <= ax[1]: fails.append(f"pitch radius {k} {p[k]} does not fit an outer radius of {ax[1]}")
        if v["rear"] < 150 * 1.25: fails.append("the slower side does not reach 150 mm/s with 25 % in hand")
    pts = [D.belt(g, 200) for g in (-D.TT, -D.TT / 2)]
    ln = [sum(math.dist(q[i - 1], q[i]) for i in range(len(q))) for q in pts]
    lines.append(f"  track round both wheels: inner face {ln[0]:.1f}, middle {ln[1]:.1f} mm; layout says {L['interfaces']['track'].get('path_length')}, printed {L['interfaces']['track'].get('print_length')}")
    return lines, fails

def linkage(C):
    L, lines, fails = C.L, [], []
    k = L["joints"]["lift"]["linkage"]; lens = []
    arms = np.linspace(L["poses"]["lift"]["low"], L["poses"]["lift"]["high"], 24)
    named = {round(v, 3): n for n, v in L["poses"]["lift"].items()}
    worst = 180
    for arm in sorted(set(arms.round(3)) | set(named)):
        _, p, q = G.rod_shape(L, float(arm))
        rod = np.array(q) - np.array(p); ln = float(np.linalg.norm(rod)); lens.append(ln)
        ang = lambda c, e: math.degrees(math.acos(max(-1, min(1, float(np.dot([e[0] - c[0], e[2] - c[1]], [rod[0], rod[2]])) / math.dist((e[0], e[2]), c) / ln))))
        tc, th = ang(k["crank_pivot"], q), ang(k["horn_pivot"], p)
        worst = min(worst, tc, 180 - tc, th, 180 - th)
        if round(arm, 3) in named: lines.append(f"  {named[round(arm, 3)]:5s} arm {arm:+6.1f} deg, rod {ln:5.2f} mm, angle rod to crank {tc:5.1f}, rod to horn {th:5.1f} deg; crank pin X {q[0]:.1f} Z {q[2]:.1f}, horn pin X {p[0]:.1f} Z {p[2]:.1f}")
    if max(lens) - min(lens) > 0.01: fails.append(f"pushrod changes its length by {max(lens) - min(lens):.2f}")
    lines.append(f"  {'ok' if worst >= 40 else 'FAIL':4s} smallest angle between rod and lever over the whole travel {worst:.0f} deg (need 40)")
    if worst < 40: fails.append("poor transmission angle")
    return lines, fails

def fork_play(C):
    """the fork is turned on the crank until it touches, both ways"""
    ax = C.L["joints"]["lift"]["axis_point"]; piv = (ax[0], ax[2]); r = C.L["joints"]["lift"]["arm_radius"]
    a, b = C.B["lift_fork"].raw, C.B["lift_crank"].raw
    f = lambda deg: F.free(F.place(a, F.turn_y(piv, deg)), b)
    if not f(0): return ["  look fork and crank touch in the drawn position: play not measured"], ["lift_fork touches lift_crank in the drawn position, play unknown"]
    out = []
    for s in (1, -1):
        lo, hi = 0.0, None
        for d in np.arange(0.2, 12.1, 0.2):
            if not f(s * d): hi = d; break
            lo = d
        if hi is None: out.append(99.0); continue
        while hi - lo > 0.01:
            m = (lo + hi) / 2; lo, hi = (m, hi) if f(s * m) else (lo, m)
        out.append(lo)
    mm = math.radians(sum(out)) * r; ok = mm < 1.0
    return [f"  {'ok' if ok else 'FAIL':4s} fork on crank: +{out[0]:.2f} / -{out[1]:.2f} deg, {mm:.2f} mm in all at the front plate (need under 1.0)"], [] if ok else [f"fork play {mm:.1f} mm at the front plate"]

# ---------------------------------------------------------------- antenna
ANTENNA = [7, 13, -6.2, 11.8, 34.6, 37.7]
def antenna(C):
    a = G.prim(dict(box=ANTENNA)).wrapped
    b, s = F.nearest(C.B["battery"].raw, a), F.nearest(C.B["speaker"].raw, a)
    lines = [f"  {'ok' if b >= 15 else 'FAIL':4s} battery to antenna {b:.2f} (need 15.0)", f"  {'ok' if s >= 12.7 else 'look':4s} speaker to antenna {s:.2f} (12.7 in the last layout, wanted 12.7 or more)"]
    fails = [f"battery is {b:.2f} from the antenna"] if b < 15 - 1e-3 else []
    if s < 12.0: fails.append(f"speaker is {s:.2f} from the antenna")
    return lines, fails

# ---------------------------------------------------------------- camera flat cable
def cable(C):
    """length, side the lens ends on, turning that a flat cable cannot do, bend radius, crossing of the head wall"""
    L, lines, fails = C.L, [], []
    part = next(p for p in L["parts"] if p["name"] == "camera_cable")
    fold0 = part["add"][0]["ribbon"]["fold"]
    for h in C.HEADS:
        pts, width, th, fold = G.cable_points(L, h)
        d = [G.V(pts[i + 1]) - G.V(pts[i]) for i in range(len(pts) - 1)]
        ln = sum(v.length for v in d); seg = [v.length for v in d]
        d = [v.normalized() for v in d]
        w = G.ribbon_widths(pts, fold)
        # lens side = sign * (direction x width). In J21 the contacts face the board, so the lens side is +Z;
        # one flat crease turns it over, every other joint is a bend about an axis in the cable and keeps it
        sign = 1.0 if d[0].cross(w[0]).Z > 0 else -1.0
        normal = [d[i].cross(w[i]).normalized() * sign for i in range(len(d))]
        creases, planar, rmin = 0, 0.0, 99.0
        for i in range(1, len(d)):
            if i == fold:
                flat = Vector(d[i].X, d[i].Y, 0).normalized()
                after = flat.cross(w[i]).normalized() * sign
                if abs(after.Z + 1) < 0.05: creases += 1          # +Z before, -Z after: one fold-over
                else: fails.append(f"crease does not turn the cable over ({after.Z:.2f})")
            else:
                planar += math.degrees(math.asin(min(1, abs(w[i - 1].dot(d[i])))))
                turn = math.acos(max(-1, min(1, d[i - 1].dot(d[i]))))
                if turn > 1e-3: rmin = min(rmin, min(seg[i - 1], seg[i]) / 2 / math.tan(turn / 2))     # largest arc that fits the drawn corner
        a = math.radians(h)
        lens = Vector(math.cos(a), 0, math.sin(a))                  # the camera looks along the head X axis
        err = math.degrees(math.acos(max(-1, min(1, normal[-1].dot(lens)))))
        tot = ln + part["insertion"]; spare = part["length_limit"] - tot
        taut = G.cable_taut(L, h) if "taut_length" in part else tot                 # insertion, crease and last bend are in it
        slack = part["length_limit"] - taut
        lines.append(f"  head{h:+4.0f}: drawn {tot:5.1f}, pulled straight {taut:5.1f} of {part['length_limit']:.0f}, spare {slack:4.1f} | creases {creases} | lens side off the lens axis {err:4.1f} deg | run-out in its plane {planar:4.1f} deg | tightest bend r {rmin:.1f}")
        if spare < -0.05: fails.append(f"cable drawn {tot:.1f} long at head {h}")
        if slack < 3.0 - 1e-3: fails.append(f"cable slack {slack:.1f} < 3 at head {h}")
        if err > 5.0: fails.append(f"lens side ends {err:.0f} deg from forward at head {h}")
        if creases != 1: fails.append("crease count changed")
        if planar > 20: fails.append(f"cable turns {planar:.0f} deg in its own plane at head {h}")
        if rmin < 1.95: fails.append(f"cable bent to r {rmin:.1f} at head {h}")
        hw = (min(p[1] for p in pts[fold + 1:]) - width / 2, max(p[1] for p in pts[fold + 2:]) + width / 2)
        lines.append(f"            width after the fold: Y {hw[0]:.1f}..{hw[1]:.1f}")
    return lines, fails

# ---------------------------------------------------------------- look
def view(az, el):
    """direction of sight: az 0 = from the front, 90 = from the left; el = above the horizon"""
    a, e = math.radians(az), math.radians(el)
    return (-math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), -math.sin(e))
LOOK = {"front": (0, 0), "front low left": (22, 8), "front left": (35, 22), "front right": (-35, 22), "left": (90, 0), "left above": (75, 30), "right": (-90, 0), "right above": (-75, 30),
        "rear left": (145, 26), "rear right": (-145, 26), "rear": (180, 8), "top": (180, 80)}
OUTSIDE = ("track_", "dock_screw", "cliff_", "slide_switch", "magnet")            # outside on purpose
TILT = math.radians(D.SPK_TILT)
WINDOWS = {n: ("head", 0.0) for n in ("lcd", "camera", "ir_led", "ir_rx")} | {n: ("body", 0.0) for n in ("tof", "mic_gasket")} | {"speaker": ("body", math.pi - TILT)}
# meant to be seen, by those who look at the face, the chest or the grille from its open side: (what it turns with, direction it looks to)
def through_window(n, head, d):
    if n not in WINDOWS: return False
    g, a = WINDOWS[n]; a += math.radians(head) if g == "head" else 0
    return d[0] * math.cos(a) + d[2] * math.sin(a) < 0.02

def look(C, head, lift, names=None, scale=6):
    """mm2 of bought parts, board and wires that can be seen in the normal views"""
    lines, fails = [], []
    items, who = [], {}
    for k, (n, m) in enumerate(C.metas.items(), 1):
        if m["kind"] == "volume": continue
        items.append((C.tri(n, head, lift), k)); who[k] = n
    for label, (az, el) in LOOK.items():
        if names and label not in names: continue
        img, zb, (r, u, d, x0, y1, sc) = F.ids(items, view(az, el), scale)
        if -150 < az < -30:                                                    # the USB socket is meant to be seen in its opening
            k = next(k for k, n in who.items() if n == "main_board"); yy, xx = np.nonzero(img == k)
            P = ((xx + 0.5) / sc + x0)[:, None] * r + (y1 - (yy + 0.5) / sc)[:, None] * u + zb[yy, xx][:, None] * d
            m = (P[:, 0] > 28.4) & (P[:, 0] < 42.9) & (P[:, 2] > 30.5) & (P[:, 2] < 40.7); img[yy[m], xx[m]] = 0
        cnt = np.bincount(img.ravel(), minlength=len(C.metas) + 1)
        seen, bad = {}, {}
        for k, n in who.items():
            a = float(cnt[k]) / scale ** 2; m = C.metas[n]
            if a < 0.1 or m["kind"] == "printed" or n.startswith(OUTSIDE) or m["kind"] == "screw": continue
            seen[n] = a
            if through_window(n, head, view(az, el)): continue
            if n.startswith("motor_") and a < (8 if abs(abs(az) - 90) < 20 else 3): continue      # end of the 3 mm shaft in the hub, or the shaft between wheel and wall
            if a > max(0.5, C.allowed_area(n)): bad[n] = round(a, 1)
        lines.append(f"  {'ok' if not bad else 'FAIL':4s} head{head:+3.0f} {label:15s} " + (", ".join(f"{n} {a:.1f}" for n, a in sorted(seen.items(), key=lambda q: -q[1])) or "nothing") + (f"   too much: {bad}" if bad else ""))
        if bad: fails.append(f"seen from {label}, head {head:+.0f}: {bad}")
    return lines, fails

def slot_patch(C):
    """thin sheet in every opening of the barrel (r 20.2) between 150 deg (above are the vents) and 285 deg (then the chin is the skin), head at 0"""
    R = [F.Rays(C.B[n].tri) for n, m in C.metas.items() if m["group"] == "head" and m["kind"] == "printed"]
    da, dy = 1.5, 0.5
    A, Y = np.meshgrid(np.arange(150, 285, da), np.arange(-23.25, 23.3, dy), indexing="ij")
    skin = lambda y: D.RB - 4.5 + np.sqrt(4.5 ** 2 - np.clip(np.abs(y) - (D.HW - 4.5), 0, 4.4) ** 2) - 0.3            # the long edges of the head are rounded with 4.5
    P = lambda a, y: np.stack([D.PX + skin(y) * np.cos(np.radians(a)), y, D.PZ + skin(y) * np.sin(np.radians(a))], -1)
    p = P(A, Y).reshape(-1, 3); full = np.zeros(len(p), bool)
    for q in R: full |= q.inside(p)
    m = ~full & (p[:, 0] < D.FX - 3)
    a, y = A.ravel()[m], Y.ravel()[m]
    c = [P(a + i * da / 2, y + j * dy / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tri = np.concatenate([np.stack([c[0], c[1], c[2]], 1), np.stack([c[0], c[2], c[3]], 1)])
    return tri, a, y

def slot(C, heads):
    """the slot for cable and wires must stay hidden at every tilt"""
    lines, fails = [], []
    tri, a, y = slot_patch(C)
    if not len(a): return ["  no opening in the back or underside of the barrel"], ["no slot for the camera cable found"]
    lines.append(f"  openings of the barrel in the head frame: {a.min() - .75:.0f}..{a.max() + .75:.0f} deg, Y {y.min():.1f}..{y.max():.1f}, {len(a) * 1.5 * math.pi / 180 * 20.2 * .5:.0f} mm2")
    ax = C.L["joints"]["head"]["axis_point"]; worst = {}
    zone = np.tile((a // 15).astype(int), 2)                              # which 15 degrees of the barrel, to say where
    for h in heads:
        t = F.move(tri, F.turn_y((ax[0], ax[2]), h))
        items = [(C.tri(n, h, C.LIFTS[0]), 1) for n, m in C.metas.items() if (m["kind"] == "printed" and not n.startswith("wheel_")) or (m["kind"] == "bought" and m["group"] == "head")] + [(np.concatenate([t[zone == z], t[zone == z][:, ::-1]]), 100 + z) for z in np.unique(zone)]
        for label in ("front", "front low left", "front left", "left", "left above", "right above", "rear left", "rear right", "rear", "top"):
            img, _, _ = F.ids(items, view(*LOOK[label]), 4)
            cnt = np.bincount(img.ravel(), minlength=130)[100:]; s = float(cnt.sum()) / 16
            if s > worst.get(label, (0,))[0]: worst[label] = (s, h, f"{cnt.argmax() * 15}..{cnt.argmax() * 15 + 15} deg")
    bad = {k: v for k, v in worst.items() if v[0] > max(0.5, C.allowed_area("head_slot"))}
    lines.append(f"  {'ok' if not bad else 'FAIL':4s} seen of it over {len(heads)} tilts: " + (", ".join(f"{k} {v[0]:.1f} mm2 at {v[1]:+.0f} (opening at {v[2]})" for k, v in worst.items()) or "nothing from any side"))
    if bad: fails.append(f"slot of the head shows: { {k: (round(v[0], 1), v[1], v[2]) for k, v in bad.items()} }")
    return lines, fails

def face(C):
    """the plate lies lower than the rim all round it, and inside it"""
    P, H = C.B["face_plate"].tri, F.Rays(C.B["head_front"].tri)
    x = P[..., 0].max(); front = P.reshape(-1, 3) * (0, 1, 1)          # outline of the whole plate: its front face alone is smaller by the chamfer
    q = front[ConvexHull(front[:, 1:]).vertices]; nxt = np.roll(q, -1, 0)                       # outline of the plate, a point every 0.5 mm
    rim, out = [], []
    for a, b in zip(q, nxt):
        n = max(1, int(np.linalg.norm(b - a) / 0.5)); u = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        rim += [a + (b - a) * (i + 0.5) / n for i in range(n)]; out += [(0, u[2], -u[1])] * n
    rim, out = np.array(rim), np.array(out)
    o = rim + out * 0.6; o[:, 0] = 120
    t, _ = H.first(o, np.tile((-1.0, 0, 0), (len(o), 1)))
    depth = 120 - t - x; ok = np.isfinite(t).all() and depth.min() >= 0.1
    b = F.tri_box(P)
    return [f"  {'ok' if ok else 'FAIL':4s} face plate {b[4] - b[1]:.1f} x {b[5] - b[2]:.1f}, front {np.min(depth):.2f}..{np.max(depth):.2f} below the rim round it (need 0.10)"], [] if ok else [f"face plate stands out of the rim ({depth.min():.2f})"]
