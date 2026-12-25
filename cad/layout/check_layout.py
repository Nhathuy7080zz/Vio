"""Exact interference, clearances, keep-outs, cable, size and balance of layout.json.
Exit code 1 on any failure. Usage: python check_layout.py [--jobs N]"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, math, json, time, itertools
from multiprocessing import Pool
from build123d import Compound
import layout as G
import extra_checks as X

VOL_LIM = 0.5          # mm3
MOVE_GAP = 0.5         # mm, printed or rigid moving part against anything else
NEAR = 1.5             # distances are measured below this
RIBBON_GAP = 0.2       # mm, flat cable against anything it is not plugged into: a 0.3 ribbon inside a wall has no volume to speak of
HEAD_STEP, LIFT_STEP = 3.0, 5.0      # largest steps of the motion sweep, deg

def sweep_angles(lo, hi, step, judged):
    n = math.ceil((hi - lo) / step)
    return sorted({round(lo + (hi - lo) * i / n, 3) for i in range(n + 1)} | {float(j) for j in judged})

# wires may touch what they connect
CONNECTS = {
    "w_J8_bend": ["plug_J8_lcd", "w_lcd_neck"], "w_lcd_neck": ["w_lcd_head", "w_head_sensors", "w_J8_bend"],
    "w_head_sensors": ["plug_J5_head"], "w_motor_left": ["motor_front_left", "main_board"],
    "w_motor_right": ["motor_rear_right", "main_board"], "w_battery": ["battery", "plug_J12_battery"],
    "w_thermistor": ["thermistor", "main_board"], "w_switch": ["slide_switch", "main_board"],
    "w_cliff_front_left": ["cliff_front_left", "plug_J3_cliff_left"], "w_cliff_rear_left": ["cliff_rear_left", "plug_J3_cliff_left"],
    "w_cliff_front_right": ["cliff_front_right", "plug_J4_cliff_right"], "w_cliff_rear_right": ["cliff_rear_right", "plug_J4_cliff_right"],
    "w_tof": ["tof", "plug_J2_tof"], "w_dock_left": ["dock_screw_left", "main_board"], "w_dock_right": ["dock_screw_right", "main_board"],
    "w_audio": ["audio", "main_board"], "w_speaker": ["audio", "speaker"], "w_servo_head": ["head_servo", "main_board"], "w_servo_lift": ["lift_servo", "main_board"],
    "w_lcd_head": ["lcd_plug"], "w_aht_head": ["aht20"], "w_ir_led_head": ["ir_led"], "w_ir_rx_head": ["ir_rx"],
    "camera_cable": ["camera", "main_board"], "lcd_plug": ["lcd"], "mic_gasket": ["audio"],
}
# designed contact or mesh between two parts
TOUCH = [("track_", "wheel_"), ("pushrod", "lift_horn"), ("pushrod", "lift_crank"), ("lift_crank", "lift_fork"),
         ("battery", "battery_swell"), ("battery_swell", "w_thermistor"), ("plug_", "main_board"), ("thermistor", "battery")]

# running fits: these rotate on or in each other with a small designed clearance (>= 0.1)
JOURNALS = [("lift_crank", "chassis"), ("lift_fork", "chassis")]

BOARD_SLICES = 36

def base_name(n):
    return n.split('#')[0]

def allowed(a, b):
    na, nb = base_name(a["name"]), base_name(b["name"])
    if na == nb: return True
    for x, y in ((a, b), (b, a)):
        if any(y["name"].startswith(h) for h in x.get("holds", [])): return True
        if base_name(y["name"]) in CONNECTS.get(x["name"], []): return True
        if x["kind"] == "screw" and y["kind"] == "screw": return False
    for p, q in TOUCH:
        if (na.startswith(p) and nb.startswith(q)) or (nb.startswith(p) and na.startswith(q)): return True
    if a["kind"] in ("wire", "plug") and b["kind"] in ("wire", "plug"): return True
    return False

def bbox(s):
    b = s.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)

def gap(a, b):
    return math.sqrt(sum(max(a[i] - b[i + 3], b[i] - a[i + 3], 0) ** 2 for i in range(3)))

_cache = {}
def measure(pa, pb):
    vol, dist = 0.0, None
    for x, bx in pa:
        for y, by in pb:
            g = gap(bx, by)
            if g > NEAR: continue
            d = x.distance_to(y)
            dist = d if dist is None else min(dist, d)
            if d < 1e-6:                       # touching or overlapping: only then pay for the boolean
                c = x.intersect(y)
                if c is not None:
                    vol += sum(s.volume for s in G.as_shape(c).solids()) if not isinstance(c, list) else sum(s.volume for k in c for s in k.solids())
    return vol, dist

def state_key(meta, h, l):
    g = meta["group"]
    if g == "head" or meta["name"] == "camera_cable": return (meta["name"], h)
    if g in ("lift", "pushrod"): return (meta["name"], l)
    return (meta["name"], None)

# ---------------------------------------------------------------- workers
W = {}
def init():
    W["L"] = G.load(); W["base"] = G.build_static(W["L"])
    W["metas"] = {m["name"]: m for m in G.metas_of(W["L"])}

def solids_at(name, h, l):
    """solids with their boxes of one part (or one slice of the board) in one state"""
    m = W["metas"][base_name(name)]
    key = (name,) + state_key(m, h, l)[1:]
    if key not in _cache:
        s = G.pose_part(W["L"], W["base"], m, h, l)
        sols = list(s.solids())
        if "#" in name: sols = sols[int(name.split("#")[1])::BOARD_SLICES]
        _cache[key] = [(x, bbox(x)) for x in sols]
    return _cache[key]

def job_pairs(args):
    out = []
    for (na, nb, h, l) in args:
        t = time.time()
        v, d = measure(solids_at(na, h, l), solids_at(nb, h, l))
        if time.time() - t > 3 and os.environ.get("SLOW"):
            print(f"slow {na} {nb} {time.time() - t:.1f}", flush=True)
        if d is not None:
            out.append((na, nb, h, l, v, d))
    return out

def job_cable(h):
    return X.cable_vs_head(W["L"], W["base"], h)

def job_keep(args):
    out = []
    for (ki, name, h, l) in args:
        k = W["L"]["keepouts"][ki]
        key = ("keep", ki, h if k["poses"] == "low_head_frame" else 0)
        if key not in _cache:
            s = G.prim(k["prim"])
            if k["poses"] == "low_head_frame":
                hp = W["L"]["joints"]["head"]["axis_point"]
                s = G.rot_y(s, (hp[0], hp[2]), h)
            _cache[key] = [(x, bbox(x)) for x in s.solids()]
        v, _ = measure(_cache[key], solids_at(name, h, l))
        if v > VOL_LIM: out.append((k["name"], name, h, l, v))
    return out

def job_guards(_):
    import io, contextlib
    out, fails = io.StringIO(), []
    with contextlib.redirect_stdout(out):
        guards(W["L"], W["base"], fails)
    return out.getvalue(), fails

def job_sweep(a):
    return X.sweep_job((W["L"], W["base"]) + a)

def job_driver(a):
    return X.driver_job((W["L"], W["base"]) + a)

def job_wall(name):
    return X.wall_job((name, W["base"][name], 0.7))

def chunks(seq, n):
    return [seq[i::n] for i in range(n) if seq[i::n]]

# ---------------------------------------------------------------- guards against passing by accident
REQUIRED = """main_board battery thermistor motor_front_left motor_rear_right lift_servo head_servo head_horn lift_horn tof audio
 mic_gasket speaker w_servo_head w_servo_lift cliff_front_left cliff_front_right cliff_rear_left cliff_rear_right slide_switch dock_screw_left dock_screw_right
 magnet_left magnet_right lcd lcd_plug camera ir_led ir_rx aht20 plug_J2_tof plug_J3_cliff_left plug_J4_cliff_right plug_J5_head
 plug_J8_lcd plug_J12_battery track_left track_right chassis rear_cover speaker_lid neck_deck neck_yoke battery_tray head_front
 head_rear face_plate aht_lid servo_hood j12_door lift_fork lift_crank camera_cable wheel_front_left wheel_front_right wheel_rear_left wheel_rear_right""".split()
SEAT = 0.7      # a bought part must be this close to a printed part or the board that holds it
END = 1.0       # a wire end must be this close to what it connects
SEAT_VIA = {"head_horn": "head_servo", "lift_horn": "lift_servo", "lcd_plug": "lcd", "thermistor": "battery",
            "speaker": "rear_cover", "track_left": "wheel_front_left", "track_right": "wheel_front_right"}

def nearest(a, b):
    ba = [(x, bbox(x)) for x in a.solids()]; bb = [(x, bbox(x)) for x in b.solids()]
    pairs = sorted(((gap(p, q), i, j) for i, (_, p) in enumerate(ba) for j, (_, q) in enumerate(bb)))
    best = 1e9
    for g, i, j in pairs:
        if g >= best or (g > 20 and best < 1e9): break
        best = min(best, ba[i][0].distance_to(bb[j][0]))
    return best

def guards(L, base, fails):
    print("\n== guards (completeness, datums, wire ends, seating, screws, one solid per printed part)")
    n0 = len(fails)
    names = {p["name"]: p for p in L["parts"]}
    miss = [n for n in REQUIRED if n not in names]
    if miss: fails.append("missing parts " + ",".join(miss)); return
    if L["poses"]["head_deg"] != [-22.0, 0.0, 45.0] or len(set(L["poses"]["lift"].values())) != 3: fails.append("pose set changed")
    w = L["joints"]["wheels"]
    if abs(w["front_axle"][0] - w["rear_axle"][0] - 48) > 0.01: fails.append("wheelbase is not 48")
    bb = bbox(base["main_board"])
    if not (abs(bb[0] - 7) < 0.3 and abs(bb[3] - 71) < 0.3 and abs(bb[1] + 19.5) < 0.3 and abs(bb[4] - 19.5) < 0.3):
        fails.append(f"board STEP is not at the handoff position: {[round(v, 1) for v in bb]}")
    for n in names:
        if n.startswith("cliff_") and abs(bbox(base[n])[2] - 4.0) > 0.05: fails.append(f"{n} face is not at Z 4")
    for p in L["parts"]:
        if p["kind"] == "printed":
            sols = [x for x in base[p["name"]].solids() if x.volume > 0.01]
            if len(sols) != 1: fails.append(f"{p['name']} is {len(sols)} solids: {[round(x.volume, 1) for x in sols]}")
    worst = 0.0
    for n, ends in CONNECTS.items():
        if not n.startswith("w_"): continue
        for e in ends:
            if e.startswith("w_"): pass
            d = nearest(base[n], base[e]); worst = max(worst, d)
            if d > END: fails.append(f"wire {n} does not reach {e}: {d:.1f} mm")
    print(f"  wire ends: largest gap {worst:.2f} mm (limit {END})")
    hard = [s for n, s in base.items() if n == "main_board" or (n in names and names[n]["kind"] == "printed")]
    worst = (0.0, "")
    for p in L["parts"]:
        n = p["name"]
        if p["kind"] not in ("bought", "plug"): continue
        via = SEAT_VIA.get(n)
        d = nearest(base[n], base[via]) if via else min(nearest(base[n], h) for h in hard)
        if d > worst[0]: worst = (d, n)
        if d > SEAT: fails.append(f"{n} floats {d:.1f} mm from anything that holds it")
    print(f"  seating: loosest {worst[1]} {worst[0]:.2f} mm (limit {SEAT})")
    for s in L["screws"]:
        for t in s["into"]:
            d = nearest(base["screw_" + s["name"]], base[t])
            if d > 0.7: fails.append(f"screw {s['name']} misses {t}: {d:.1f} mm")
    for h in L["poses"]["head_deg"]:
        pts = G.cable_points(L, h)[0]
        # J21: robot X 14.8..34.1, Y 13.8..19.0, mouth 0..2 above the upper face
        x, y, z = pts[0]; zu = L["board"]["z_upper_face"]
        if not (14.8 <= x <= 34.1 and 13.8 <= y <= 19.5 and zu <= z <= zu + 2.5): fails.append(f"cable does not start in J21: {pts[0]}")
        hp = (L["joints"]["head"]["axis_point"][0], L["joints"]["head"]["axis_point"][2])
        cam = G.rot_y(base["camera"], hp, h)
        d = min(x.distance_to(G.Vertex(*pts[-1])) for x in cam.solids())
        if d > 1.0: fails.append(f"cable end is {d:.1f} mm from the camera at head {h}")
    print(f"  {'ok' if len(fails) == n0 else 'FAIL'}: {len(REQUIRED)} required parts, {len(L['screws'])} screws")

# ----------------------------------------------------------------
def main():
    t0 = time.time()
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else min(12, os.cpu_count() - 2)
    L = G.load()
    HEADS, LIFTS = L["poses"]["head_deg"], list(L["poses"]["lift"].values())
    lname = {v: k for k, v in L["poses"]["lift"].items()}
    HSW = sweep_angles(HEADS[0], HEADS[-1], HEAD_STEP, HEADS)
    LSW = sweep_angles(min(LIFTS), max(LIFTS), LIFT_STEP, LIFTS)
    metas = {m["name"]: m for m in G.metas_of(L)}
    board = metas.pop("main_board")
    for i in range(BOARD_SLICES):
        metas[f"main_board#{i}"] = dict(board, name=f"main_board#{i}")
    base = G.build_static(L)
    W.update(L=L, base=base, metas={m["name"]: m for m in G.metas_of(L)})
    # boxes of every part in every state of the sweep, to prune pairs
    box = {}
    def moves(m): return (m["group"] == "head" or m["kind"] == "ribbon", m["group"] in ("lift", "pushrod"))
    def key_of(m, h, l): return (m["name"],) + state_key(m, h, l)[1:]
    for n, m in metas.items():
        mh, ml = moves(m)
        for h in (HSW if mh else [0.0]):
            for l in (LSW if ml else [LIFTS[0]]):
                bb = [b for _, b in solids_at(n, h, l)]
                box[key_of(m, h, l)] = tuple(min(b[i] for b in bb) for i in range(3)) + tuple(max(b[i] for b in bb) for i in range(3, 6))
    _cache.clear()
    work = []
    for na, nb in itertools.combinations(metas, 2):
        a, b = metas[na], metas[nb]
        if allowed(a, b): continue
        (ha, la), (hb, lb) = moves(a), moves(b)
        both_head = a["group"] == b["group"] == "head"          # they turn together: one state is enough
        both_lift = a["group"] == b["group"] == "lift"
        for h in (HSW if (ha or hb) and not both_head else [0.0]):
            for l in (LSW if (la or lb) and not both_lift else [LIFTS[0]]):
                if gap(box[key_of(a, h, l)], box[key_of(b, h, l)]) <= NEAR:
                    work.append((na, nb, h, l))
    keepw = []
    for i, k in enumerate(L["keepouts"]):
        for n, m in metas.items():
            if any(n.startswith(p) for p in k["ignore"]) or (("screws" in k["ignore"]) and m["kind"] == "screw"): continue
            if k.get("only") and n not in k["only"]: continue
            if k["name"] == "antenna_zone_metal" and m["kind"] == "printed": continue
            if k["poses"] == "h0_low": combos = [(0.0, LIFTS[0])]
            elif k["poses"] in ("low_head_frame", "low_head_static"): combos = [(h, LIFTS[0]) for h in (k.get("heads") or HEADS)]
            else: combos = [(h, l) for h in HEADS for l in LIFTS]
            done = set()
            for h, l in combos:
                key = (state_key(m, h, l), h if k["poses"] == "low_head_frame" else None)
                if key not in done:
                    done.add(key); keepw.append((i, n, h, l))
    # ordering groups work by pose so each worker reuses its cache
    work.sort(key=lambda w: (str(w[2]), w[3], w[0]))
    print(f"setup {time.time() - t0:.0f} s", flush=True)
    with Pool(jobs, initializer=init) as pool:
        r3 = pool.apply_async(job_guards, (None,))
        r1 = pool.map_async(job_pairs, chunks(work, jobs * 10), chunksize=1)
        r2 = pool.map_async(job_keep, chunks(keepw, jobs * 2), chunksize=1)
        sw = [(k, j) for k, st in enumerate(L["assembly"]) for j in range(len(st["moves"]))]
        dr = [(k, n) for k, st in enumerate(L["assembly"]) for n in st["screws"]]
        r4 = pool.map_async(job_sweep, sw, chunksize=1)
        r5 = pool.map_async(job_driver, dr, chunksize=1)
        r7 = pool.map_async(job_cable, HSW, chunksize=1)
        r6 = pool.map_async(job_wall, [p["name"] for p in L["parts"] if p["kind"] == "printed"], chunksize=1)
        res = [x for c in r1.get(600) for x in c]
        print(f"pairs done {time.time() - t0:.0f} s", flush=True)
        kres = [x for c in r2.get(600) for x in c]
        guard_text, guard_fails = r3.get(600)
        sweeps = r4.get(900); drivers = r5.get(900); walls = r6.get(900)
        cable_head = {}
        for part_ in r7.get(900):
            for k_, v_ in part_.items():
                if v_[0] < cable_head.get(k_, (9,))[0]: cable_head[k_] = v_
    fails = []
    print(guard_text, end="")
    fails += guard_fails
    def block(title, out):
        lines, f = out
        print("\n== " + title); print("\n".join(lines)); fails.extend(f)
    block("thread engagement", X.threads(L, base))
    block("soldered wire ends against the handoff holes (X = x + 13, Y = y - 19.5)", X.wire_holes(L))
    block("drivetrain: track guidance and D bores", X.drivetrain(L, base))
    fails.extend(X.assembly_coverage(L))
    print("\n== assembly: insertion sweeps (1 mm steps, > 0.5 mm3) and driver access")
    nbad = 0
    for k, st in enumerate(L["assembly"]):
        print(f"  step {k + 1}: {st['title']}")
        for kk, j, hit in sweeps:
            if kk != k: continue
            m = st["moves"][j]
            label = " ".join(m["parts"]) + (" (into " + " ".join(m["into"]) + ")" if m["into"] else "")
            if hit is None: print(f"    flex  {label}: elastic fit, not swept")
            elif hit:
                nbad += 1; print(f"    FAIL  {label}: {hit}")
            else: print(f"    clear {label}")
        for kk, n, hit in drivers:
            if kk != k: continue
            if hit:
                nbad += 1; print(f"    FAIL  driver {n}: {hit}")
            else: print(f"    ok    driver {n}")
    if nbad: fails.append(f"{nbad} assembly moves or drivers blocked")
    print("\n== wall thickness by ray casting (area mm2, thinnest mm, where)")
    for name, thin, skin in walls:
        bad = [c for c in thin if c[0] >= 1.5 and not X.excepted(name, c)]
        exc = [c for c in thin if c[0] >= 1.5 and X.excepted(name, c)]
        small = sum(c[0] for c in thin if c[0] < 1.5)
        print(f"  {name:18s} under 1.2: {len(bad)} unexplained, {len(exc)} listed exceptions, {small:.0f} mm2 of edge specks")
        for c in bad: print(f"      FAIL {c}")
        for c in exc: print(f"      exc  {c}  {X.excepted(name, c)}")
        big = [c for c in skin if c[0] >= 4]
        if big: print(f"      outer skin 1.2..2.0: {sum(c[0] for c in big):.0f} mm2 at " + ", ".join(f"{c[2]} {c[1]}" for c in big[:8]))
        if bad: fails.append(f"{name}: {len(bad)} thin walls")
    block("camera cable (drawn path + 3.5 in J21, limit 75)", X.cable(L))
    rest = G.pose(L, base, 0.0, LIFTS[0])
    block("neck closure, orthographic views at head 0, above Z 38.3", X.visibility(rest))
    block("closure from above, behind and the iso views at head 0: visible mm2 of parts that are not printed", X.closure(rest))
    block("head: face plate and hull", X.face_rim(L, base))
    res = [(base_name(r[0]), base_name(r[1]), *r[2:]) for r in res]
    kres = [(k, base_name(n), h, l, v) for k, n, h, l, v in kres]
    metas["main_board"] = board
    for n in [n for n in metas if "#" in n]: del metas[n]
    print(f"pairs measured: {len(work)}, keep-out tests: {len(keepw)}")
    idle = [k["name"] for i, k in enumerate(L["keepouts"]) if not any(w[0] == i for w in keepw)]
    if idle or len(L["keepouts"]) < 13 or len(work) < 500: fails.append(f"checks did not run: idle {idle}, {len(L['keepouts'])} keep-outs, {len(work)} pairs")

    def pose_str(na, nb, h, l):
        parts = []
        if any(metas[n]["group"] == "head" or n == "camera_cable" for n in (na, nb)): parts.append(f"head{h:+.0f}")
        if any(metas[n]["group"] in ("lift", "pushrod") for n in (na, nb)): parts.append(f"lift{l:+.0f}")
        return ",".join(parts) or "static"

    print("\n== interference (> %.1f mm3), head in %d positions every %.1f deg or less, lift in %d every %.1f or less" % (VOL_LIM, len(HSW), HEAD_STEP, len(LSW), LIFT_STEP))
    bad = sorted((r for r in res if r[4] > VOL_LIM), key=lambda r: -r[4])
    for na, nb, h, l, v, d in bad[:40]:
        print(f"  FAIL {na:22s} {nb:22s} {pose_str(na, nb, h, l):18s} {v:9.1f} mm3")
    if bad: fails.append(f"{len(bad)} interfering pair-poses")
    else: print("  none")

    def moving(n): return metas[n]["group"] in ("head", "lift", "pushrod", "wheel")
    print("\n== clearances of moving parts (rigid parts; need >= %.2f where the two move against each other)" % MOVE_GAP)
    best, journal = {}, {}
    for na, nb, h, l, v, d in res:
        a, b = metas[na], metas[nb]
        if a["group"] == b["group"] and a["group"] != "pushrod": continue
        if not (moving(na) or moving(nb)): continue
        if a["kind"] in ("wire", "ribbon", "plug") or b["kind"] in ("wire", "ribbon", "plug"): continue
        k = (na, nb)
        if (na, nb) in JOURNALS or (nb, na) in JOURNALS:
            journal[k] = min(d, journal.get(k, 9)); continue
        if k not in best or d < best[k][0]: best[k] = (d, pose_str(na, nb, h, l))
    tight = 0
    for (na, nb), (d, ps) in sorted(best.items(), key=lambda kv: kv[1][0])[:45]:
        flag = "ok" if d >= MOVE_GAP - 1e-3 else "FAIL"
        print(f"  {flag:4s} {na:22s} {nb:22s} {ps:18s} {d:6.2f}")
    for k, d in journal.items():
        print(f"  fit  {k[0]:22s} {k[1]:22s} running fit        {d:6.2f}")
        if d < 0.099: fails.append(f"journal {k} binds")
    bad_gap = [(k, v) for k, v in best.items() if v[0] < MOVE_GAP - 1e-3]
    if bad_gap: fails.append(f"{len(bad_gap)} moving pairs under {MOVE_GAP}")

    print("\n== wires and flat cable against parts that move relative to them (need >= 0.50)")
    wg = {}
    for na, nb, h, l, v, d in res:
        a, b = metas[na], metas[nb]
        kinds = (a["kind"] in ("wire", "ribbon"), b["kind"] in ("wire", "ribbon"))
        if kinds[0] == kinds[1]: continue
        w_, o = (a, b) if kinds[0] else (b, a)
        if o["group"] == w_["group"] or not (moving(o["name"]) or moving(w_["name"])): continue
        if w_["name"] == "camera_cable" and o["group"] == "head": continue    # measured below, fixed part of the cable only
        k = (w_["name"], o["name"])
        if k not in wg or d < wg[k][0]: wg[k] = (d, pose_str(na, nb, h, l))
    wg.update(cable_head)
    for (a, b), (d, ps) in sorted(wg.items(), key=lambda kv: kv[1][0])[:20]:
        print(f"  {'ok' if d >= MOVE_GAP - 1e-3 else 'FAIL':4s} {a:22s} {b:22s} {ps:18s} {d:6.2f}")
    low = [k for k, v in wg.items() if v[0] < MOVE_GAP - 1e-3]
    if low: fails.append(f"{len(low)} wire/moving pairs under {MOVE_GAP}: {low[:6]}")

    print("\n== flat cable against everything it is not plugged into, any pose (need >= %.2f, contact counts as a fault)" % RIBBON_GAP)
    rg = {}
    for na, nb, h, l, v, d in res:
        a, b = metas[na], metas[nb]
        if "ribbon" not in (a["kind"], b["kind"]) or "volume" in (a["kind"], b["kind"]): continue
        o = b if a["kind"] == "ribbon" else a
        if o["name"] not in rg or d < rg[o["name"]][0]: rg[o["name"]] = (d, pose_str(na, nb, h, l))
    for n, (d, ps) in sorted(rg.items(), key=lambda kv: kv[1][0])[:14]:
        print(f"  {'ok' if d >= RIBBON_GAP - 1e-3 else 'FAIL':4s} camera_cable           {n:22s} {ps:18s} {d:6.2f}")
    low = [n for n, v in rg.items() if v[0] < RIBBON_GAP - 1e-3]
    if low: fails.append(f"flat cable touches {low}")

    print("\n== tightest static pairs (designed contact = 0.00 not listed)")
    stat = {}
    for na, nb, h, l, v, d in res:
        if moving(na) or moving(nb) or metas[na]["kind"] == "screw" or metas[nb]["kind"] == "screw": continue
        kinds = {metas[na]["kind"], metas[nb]["kind"]}
        if "printed" in kinds and len(kinds) == 1: continue
        if v <= VOL_LIM and 0.005 < d < 1.0 and kinds != {"wire"}:
            stat[(na, nb)] = d
    for (na, nb), d in sorted(stat.items(), key=lambda kv: kv[1])[:25]:
        print(f"       {na:22s} {nb:22s} {d:6.2f}")

    print("\n== keep-outs")
    if not kres: print("  all clear")
    for k, n, h, l, v in sorted(set(kres)):
        print(f"  FAIL {k:20s} {n:22s} head{h:+.0f} lift{l:+.0f} {v:8.1f} mm3")
    if kres: fails.append(f"{len(kres)} keep-out hits")

    print("\n== lift linkage")
    k = L["joints"]["lift"]["linkage"]
    for l, arm in L["poses"]["lift"].items():
        _, p, q = G.rod_shape(L, arm)
        rod = (q[0] - p[0], q[2] - p[2]); ln = math.hypot(*rod)
        a = math.radians(arm + k["crank_angle_minus_arm_angle_deg"])
        tr = math.degrees(math.acos((rod[0] * math.cos(a) + rod[1] * math.sin(a)) / ln))
        print(f"  {l:5s} arm {arm:+6.1f} deg, rod {ln:5.2f} mm, transmission angle {tr:5.1f} deg")
        if not 45 <= tr <= 135: fails.append("poor transmission angle")

    print("\n== overall size (bought + printed + screws)")
    props = {}
    def prop(n, h, l):
        """(bbox, volume, centre) of one part in one state, computed once"""
        m = metas[n]
        k = key_of(m, h, l)
        if k not in props:
            s = G.pose_part(L, base, m, h, l); sols = s.solids(); vol = sum(x.volume for x in sols)
            cc = [sum(tuple(x.center())[i] * x.volume for x in sols) / vol for i in range(3)]
            props[k] = (bbox(s), vol, cc)
        return props[k]
    def size(h, l):
        bb = [prop(n, h, l)[0] for n, m in metas.items() if m["kind"] in ("bought", "printed", "board", "screw")]
        return [min(b[i] for b in bb) for i in range(3)] + [max(b[i] for b in bb) for i in range(3, 6)]
    low, mid, high = LIFTS
    for h, l, judge in ((0.0, low, True), (0.0, mid, True), (0.0, high, True), (HEADS[0], low, False), (HEADS[-1], low, False)):
        b = size(h, l); dim = (b[3] - b[0], b[4] - b[1], b[5] - b[2])
        print(f"  head{h:+4.0f} lift-{lname[l]:4s}: L {dim[0]:6.1f}  W {dim[1]:5.1f}  H {dim[2]:5.1f}")
        if judge:
            for v, lo, hi, nm in zip(dim, (115, 60, 76), (125, 70.0, 86), "LWH"):
                if not lo <= v <= hi + 1e-6: fails.append(f"size {nm}={v:.1f} at head {h} lift {l}")
    top = max((max(prop(n, h, low)[0][5] for n, m in metas.items() if m["group"] == "head" and m["kind"] == "printed"), h) for h in HSW)
    print(f"  highest point over the whole head travel: {top[0]:.2f} at head {top[1]:+.0f}")
    if top[0] > 86.0: fails.append(f"head reaches Z {top[0]:.2f} at {top[1]:.0f} deg")

    print("\n== mass and balance (track contact X %.0f..%.0f)" % (L["joints"]["wheels"]["rear_axle"][0], L["joints"]["wheels"]["front_axle"][0]))
    xr, xf = L["joints"]["wheels"]["rear_axle"][0], L["joints"]["wheels"]["front_axle"][0]
    for h in HEADS:
        for l in LIFTS:
            M = Mx = My = Mz = 0.0
            for n, m in metas.items():
                if m["kind"] in ("ribbon", "volume"): continue
                _, vol, cc = prop(n, h, l)
                if m["kind"] == "screw": mass = 0.25
                elif m.get("mass_g") is not None: mass = m["mass_g"]
                else: mass = vol * 1.27e-3 * 0.8
                M += mass; Mx += mass * cc[0]; My += mass * cc[1]; Mz += mass * cc[2]
            cx, cy, cz = Mx / M, My / M, Mz / M
            marg = min(cx - xr, xf - cx)
            if (h, l) in ((0.0, low), (HEADS[0], high), (HEADS[0], mid), (HEADS[-1], low)):
                print(f"  head{h:+4.0f} lift-{lname[l]:4s}: {M:5.0f} g  CoM ({cx:5.1f},{cy:5.1f},{cz:5.1f})  margin {marg:5.1f} mm  tip angle {math.degrees(math.atan(marg / cz)):4.1f} deg")
            if marg < 8: fails.append(f"tip margin {marg:.1f} at head {h} lift {l}")

    print("\n" + ("PASS" if not fails else f"FAIL ({len(fails)}):\n  " + "\n  ".join(fails[:40])) + f"\n({time.time() - t0:.0f} s)")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
