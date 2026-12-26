"""Exact interference, clearances, keep-outs, assembly, cable, walls, look, size and balance of layout.json.

  python check_layout.py                                   all parts, 4 at a time, writes check_output.txt
  python check_layout.py --part static,fits --only rear_cover,chassis --layout <copy.json>     quick look while designing
  options: --jobs N (processes at the same time), --layout file, --out file, --exported (printed parts from cad/export/step)

Parts are independent of each other and run in one process each (about 0.5 to 1 GB):
  guards    completeness, wire ends, seating, screws, drive, linkage, cable, keep-outs, antenna, size, balance
  static    everything that does not move against each other: overlap, wheels against the rest
  fits      table of static fits, gap per side
  head      head and camera cable over the whole tilt against all fixed parts
  lift      lift over the whole travel against fixed parts, and against the head at every tilt
  assembly1, assembly2     insertion sweeps, driver access, thick board, battery exchange
  walls     wall thickness, wedge edges, print faces
  look1..3  what is seen from outside at head 0, +45, -22 and with the lift high; slot of the head at every tilt
Exit code 1 on any failure."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, math, time, itertools, pathlib, re, subprocess, tempfile
sys.dont_write_bytecode = True
import numpy as np
import layout as G
import datums as D
import fastgeo as F
import extra_checks as X

VOL_LIM = 0.5          # mm3
MOVE_GAP = 0.5         # mm, printed or rigid moving part against anything else
NEAR = 1.5             # distances are measured below this
RIBBON_GAP = 0.2       # mm, flat cable against anything it is not plugged into: a 0.3 ribbon inside a wall has no volume to speak of
HEAD_STEP, LIFT_STEP = 3.0, 5.0      # largest steps of the motion sweep, deg

# wires may touch what they connect; a part with a "connects" list in the layout uses that instead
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
TOUCH = [("track_", "wheel_"), ("pushrod", "lift_horn"), ("pushrod", "lift_crank"), ("battery", "battery_swell"), ("battery_swell", "w_thermistor"),
         ("plug_", "main_board"), ("thermistor", "battery"), ("head_servo", "head_horn"), ("lift_servo", "lift_horn"), ("motor_front_left", "wheel_front_left"), ("motor_rear_right", "wheel_rear_right")]
# running fits: these turn on or in each other with a small designed clearance (>= 0.1)
JOURNALS = [("lift_crank", "neck_yoke"), ("lift_fork", "neck_yoke"), ("head_journal", "neck_yoke"), ("head_journal", "disc_left"), ("lift_pin", "neck_yoke"), ("head_servo", "neck_yoke")]

# thrust rings: (radius, axis x z, |Y| of the face they stand on). Inside the radius the pair may run at >= 0.1, everything outside it keeps MOVE_GAP
RINGS = {("head_rear", "neck_yoke"): (9.5, (D.PX, D.PZ), D.HW), ("head_front", "neck_yoke"): (9.5, (D.PX, D.PZ), D.HW),
         ("chassis", "wheel_front_right"): (3.3, D.FRONT, 23.4), ("chassis", "wheel_rear_left"): (3.3, D.REAR, 23.4)}

REQUIRED = """main_board battery thermistor motor_front_left motor_rear_right lift_servo head_servo head_horn lift_horn tof audio
 mic_gasket speaker cliff_front_left cliff_front_right cliff_rear_left cliff_rear_right slide_switch dock_screw_left dock_screw_right
 magnet_left magnet_right lcd lcd_plug camera ir_led ir_rx aht20 plug_J2_tof plug_J3_cliff_left plug_J4_cliff_right plug_J5_head
 plug_J8_lcd plug_J12_battery track_left track_right w_motor_left w_motor_right w_battery w_thermistor w_switch w_audio w_speaker w_tof
 w_dock_left w_dock_right w_servo_head w_servo_lift w_cliff_front_left w_cliff_front_right w_cliff_rear_left w_cliff_rear_right camera_cable
 chassis board_tray rear_cover battery_lid battery_strip speaker_lid neck_yoke deck_bar head_front head_rear head_journal face_plate aht_lid disc_left disc_right
 lift_fork lift_crank lift_pin wheel_front_left wheel_front_right wheel_rear_left wheel_rear_right""".split()
KEEPOUTS = "antenna_zone_metal antenna_air usb_plug_body tof_view camera_view ir_emit_view ir_rx_view cliff_view_fl cliff_view_fr cliff_view_rl cliff_view_rr".split()
SEAT = 0.7      # a bought part must be this close to a printed part or the board that holds it
END = 1.0       # a wire end must be this close to what it connects
SEAT_VIA = {"head_horn": "head_servo", "lift_horn": "lift_servo", "lcd_plug": "lcd", "thermistor": "battery", "track_left": "wheel_front_left", "track_right": "wheel_front_right"}

def sweep_angles(lo, hi, step, judged=()):
    n = math.ceil((hi - lo) / step)
    return sorted({round(lo + (hi - lo) * i / n, 3) for i in range(n + 1)} | {float(j) for j in judged})

# ---------------------------------------------------------------- everything a part of the check needs
class Context:
    def __init__(self, only=None):
        self.L = L = F.load(); self.only = set(only or [])
        self.B = F.build(L)
        self.metas = {m["name"]: m for m in G.metas_of(L)}
        for m in self.metas.values():
            m["holds"] = (m.get("holds") or []) if m["kind"] == "screw" else []           # for rigid parts only the list TOUCH counts
            m["flex"] = "poses" in m or m["kind"] == "ribbon"                              # changes its shape with the tilt of the head
        self.HEADS, self.LIFTS = L["poses"]["head_deg"], list(L["poses"]["lift"].values())
        self.HSW = sweep_angles(self.HEADS[0], self.HEADS[-1], HEAD_STEP, self.HEADS)
        self.LSW = sweep_angles(min(self.LIFTS), max(self.LIFTS), LIFT_STEP, self.LIFTS)
        self.exceptions = L.get("exceptions", [])
        self.used, self._raw, self._tri = set(), {}, {}

    def excused(self, check, part, cluster, value=None, axis=None):
        """reason from the layout's list of exceptions, or None"""
        for i, e in enumerate(self.exceptions):
            if e["check"] != check or e["part"] != part: continue
            if cluster is not None and e.get("box"):                 # without a box the reason holds for the whole part
                b, c = e["box"], cluster[2]
                if not all(b[2 * k] - 0.05 <= c[k] <= b[2 * k + 1] + 0.05 for k in range(3)): continue
            if cluster is not None and cluster[1] < e.get("min", 0) - 0.03: continue
            if axis is not None and e.get("axis", axis) != axis: continue
            if value is not None and value < e.get("min", 0) - 0.03: continue
            self.used.add(i); return e["why"]

    def allowed_area(self, part):
        for i, e in enumerate(self.exceptions):
            if e["check"] == "visible" and e["part"] == part: self.used.add(i); return e.get("max", e.get("min", 0))
        return 0

    def key(self, n, h, l):
        m = self.metas[n]
        if m["group"] == "head" or m["flex"]: return (n, h, None)
        if m["group"] in ("lift", "pushrod"): return (n, None, l)
        return (n, None, None)

    def raw(self, n, h=0.0, l=None):
        """(shape, box) in a pose"""
        l = self.LIFTS[0] if l is None else l; k = self.key(n, h, l)
        if k not in self._raw:
            m = self.metas[n]
            if n in self.B and not m["flex"]: s = F.place(self.B[n].raw, F.matrix(self.L, m["group"], h, l))
            else: s = F._mesh(G.pose_part(self.L, self.B, m, h, l).wrapped)          # cable, looms and pushrod: a new shape in every pose
            self._raw[k] = (s, F.box_of(s))
        return self._raw[k]

    def tri(self, n, h=0.0, l=None):
        l = self.LIFTS[0] if l is None else l; k = self.key(n, h, l)
        if k not in self._tri:
            self._tri[k] = F.move(self.B[n].tri, F.matrix(self.L, self.metas[n]["group"], h, l)) if n in self.B and not self.metas[n]["flex"] else F.triangles(self.raw(n, h, l)[0])
        return self._tri[k]

    def wanted(self, *names): return not self.only or any(n in self.only for n in names)
    def moving(self, n): return self.metas[n]["group"] in ("head", "lift", "pushrod", "wheel")
    def printed(self): return [n for n, m in self.metas.items() if m["kind"] == "printed"]

    def allowed(self, na, nb):
        a, b = self.metas[na], self.metas[nb]
        for x, y in ((a, b), (b, a)):
            if any(y["name"].startswith(h) for h in x["holds"]): return True
            if x["kind"] in SOFT and y["name"] in (x.get("connects") or CONNECTS.get(x["name"], [])): return True
        for p, q in TOUCH:
            if (na.startswith(p) and nb.startswith(q)) or (nb.startswith(p) and na.startswith(q)): return True
        return a["kind"] in ("wire", "plug") and b["kind"] in ("wire", "plug")

    def measure(self, na, nb, h, l):
        a, ba = self.raw(na, h, l); b, bb = self.raw(nb, h, l)
        if F.gap(ba, bb) > NEAR: return None
        v, d = F.contact(a, b, NEAR)
        return None if d is None else (na, nb, h, l, v, d)

    def spot(self, na, nb, h, l):
        """where two parts are nearest, or touch"""
        a, b = self.raw(na, h, l)[0], self.raw(nb, h, l)[0]; q = F.dist(a, b, NEAR, True)
        return f" at {q[1]}" if q else ""

    def pose_str(self, na, nb, h, l):
        g = [self.metas[n]["group"] for n in (na, nb)] + ["head" for n in (na, nb) if self.metas[n]["flex"]]
        return ",".join(([f"head{h:+.0f}"] if "head" in g else []) + ([f"lift{l:+.0f}"] if "lift" in g or "pushrod" in g else [])) or "static"

def block(title, fails, fn, *args):
    """one table; a table that cannot be made is a failure of its own and does not stop the others"""
    print("\n== " + title)
    try: lines, f = fn(*args)
    except Exception as e:
        import traceback
        print("  FAIL not measured: " + traceback.format_exc().strip().splitlines()[-1]); fails.append(f"{title.split(':')[0]}: not measured ({type(e).__name__} {e})"); return
    print("\n".join(lines)); fails.extend(f)

# ---------------------------------------------------------------- pairs
SOFT = ("wire", "ribbon", "plug", "volume")
def overlaps(C, res, fails):
    bad = sorted((r for r in res if r[4] > VOL_LIM), key=lambda r: -r[4])
    print("\n== interference (> %.1f mm3)" % VOL_LIM)
    seen = {}
    for na, nb, h, l, v, d in bad: seen.setdefault((na, nb), []).append((v, C.pose_str(na, nb, h, l), h, l))
    for (na, nb), q in list(seen.items())[:60]: print(f"  FAIL {na:22s} {nb:22s} {q[0][1]:18s} {q[0][0]:9.1f} mm3" + C.spot(na, nb, *q[0][2:]) + (f"  ({len(q)} poses)" if len(q) > 1 else ""))
    if bad: fails.append(f"{len(seen)} interfering pairs: " + ", ".join(f"{a}|{b}" for a, b in list(seen)[:8]))
    else: print("  none")

def clearances(C, res, fails):
    """rigid parts that move against each other"""
    print("\n== clearances of moving parts (need >= %.2f; head to socket and cheeks are 0.6 by design)" % MOVE_GAP)
    best, journal = {}, {}
    for na, nb, h, l, v, d in res:
        a, b = C.metas[na], C.metas[nb]
        if a["group"] == b["group"] and a["group"] != "pushrod": continue
        if not (C.moving(na) or C.moving(nb)) or a["kind"] in SOFT or b["kind"] in SOFT: continue
        t = journal if {(na, nb), (nb, na)} & (set(JOURNALS) | set(RINGS)) else best
        if (na, nb) not in t or d < t[na, nb][0]: t[na, nb] = (d, C.pose_str(na, nb, h, l), h, l)
    for (na, nb), (d, ps, h, l) in sorted(best.items(), key=lambda kv: kv[1][0])[:50]:
        print(f"  {'ok' if d >= MOVE_GAP - 1e-3 else 'FAIL':4s} {na:22s} {nb:22s} {ps:18s} {d:6.2f}" + ("" if d >= MOVE_GAP - 1e-3 else C.spot(na, nb, h, l)))
    for (na, nb), (d, ps, h, l) in journal.items():
        print(f"  {'fit' if d >= 0.099 else 'FAIL':4s} {na:22s} {nb:22s} {'running fit':18s} {d:6.2f}  ({ps})")
        if d < 0.099: fails.append(f"running fit {na}|{nb} has {d:.2f}")
    low = [k for k, v in best.items() if v[0] < MOVE_GAP - 1e-3]
    if low: fails.append(f"{len(low)} moving pairs under {MOVE_GAP}: " + ", ".join(f"{a}|{b} {best[a, b][0]:.2f}" for a, b in low[:8]))

def rings(C, fails):
    """a pair with thrust rings: the same distance once more with the rings cut off at the side of the head"""
    for (a, b), (r, axis, y) in RINGS.items():
        if a not in C.B or b not in C.B or not C.wanted(a, b): continue
        rest = F.without(C.B[a].raw, axis, r, y); best = (9.0, 0, "")
        for h in (C.HSW if C.metas[a]["group"] == "head" else [0.0]):
            d = F.dist(F.place(rest, F.matrix(C.L, C.metas[a]["group"], h, C.LIFTS[0])), C.raw(b)[0], NEAR, True)
            if d is not None and d[0] < best[0]: best = (d[0], h, d[1])
        ok = best[0] >= MOVE_GAP - 1e-3
        print(f"  {'ok' if ok else 'FAIL':4s} {a} against {b} outside the thrust rings (r {r}): " + (f"{best[0]:.2f} at head {best[1]:+.0f}, {best[2]}" if best[0] < 9 else f"more than {NEAR}"))
        if not ok: fails.append(f"{a}|{b} {best[0]:.2f} outside the thrust rings")

def soft_clearances(C, res, extra, fails):
    print("\n== wires and flat cable against parts that move relative to them (need >= 0.50)")
    wg = dict(extra)
    for na, nb, h, l, v, d in res:
        a, b = C.metas[na], C.metas[nb]
        kinds = (a["kind"] in ("wire", "ribbon", "plug"), b["kind"] in ("wire", "ribbon", "plug"))
        if kinds[0] == kinds[1] or "volume" in (a["kind"], b["kind"]): continue
        w_, o = (a, b) if kinds[0] else (b, a)
        if o["group"] == w_["group"] or not (C.moving(o["name"]) or C.moving(w_["name"])): continue
        if w_["flex"] and o["group"] not in ("lift", "pushrod") and o["kind"] in ("printed", "bought", "screw", "board") and o["group"] == "head": continue      # measured apart below
        k = (w_["name"], o["name"])
        if k not in wg or d < wg[k][0]: wg[k] = (d, C.pose_str(na, nb, h, l), h, l)
    for (a, b), v in sorted(wg.items(), key=lambda kv: kv[1][0])[:20]:
        print(f"  {'ok' if v[0] >= MOVE_GAP - 1e-3 else 'FAIL':4s} {a:22s} {b:22s} {v[1]:18s} {v[0]:6.2f}" + (C.spot(a, b, *v[2:]) if v[0] < MOVE_GAP - 1e-3 and len(v) > 2 else ""))
    low = [k for k, v in wg.items() if v[0] < MOVE_GAP - 1e-3]
    if low: fails.append(f"{len(low)} wire/moving pairs under {MOVE_GAP}: {low[:6]}")

def part_static(C, fails):
    res, n = [], 0
    for na, nb in itertools.combinations(C.metas, 2):
        if not C.wanted(na, nb) or C.allowed(na, nb): continue
        a, b = C.metas[na], C.metas[nb]
        if a["flex"] or b["flex"]: continue
        ga, gb = (g if g in ("head", "lift", "pushrod") else "fixed" for g in (a["group"], b["group"]))
        if ga != gb: continue
        r = C.measure(na, nb, 0.0, C.LIFTS[0]); n += 1
        if r: res.append(r)
    print(f"pairs looked at: {n}, nearer than {NEAR}: {len(res)}")
    if not C.only and len(res) < 100: fails.append(f"only {len(res)} static pairs: the check did not run")
    overlaps(C, res, fails); clearances(C, res, fails); soft_clearances(C, res, {}, fails)
    print("\n== tightest static pairs with a wire, plug or bought part (contact = 0.00 not listed)")
    st = {}
    for na, nb, h, l, v, d in res:
        if C.moving(na) != C.moving(nb) or "screw" in (C.metas[na]["kind"], C.metas[nb]["kind"]): continue
        if {C.metas[na]["kind"], C.metas[nb]["kind"]} in ({"printed"}, {"wire"}): continue
        if v <= VOL_LIM and 0.005 < d < 0.4: st[na, nb] = d
    for (na, nb), d in sorted(st.items(), key=lambda kv: kv[1])[:30]: print(f"       {na:22s} {nb:22s} {d:6.2f}")

def part_fits(C, fails):
    pairs = []
    rigid = lambda m: m["kind"] in ("printed", "bought", "board") and not m["name"].startswith(("track_", "dock_screw"))
    group = lambda m: m["group"] if m["group"] in ("head", "lift", "pushrod") else "fixed"
    for na, nb in itertools.combinations(C.metas, 2):
        a, b = C.metas[na], C.metas[nb]
        if not C.wanted(na, nb) or not rigid(a) or not rigid(b) or group(a) != group(b) or "wheel" in (a["group"], b["group"]) or "printed" not in (a["kind"], b["kind"]): continue
        x, bx = C.raw(na); y, by = C.raw(nb)
        if F.gap(bx, by) < 1.0 and F.dist(x, y, 1.0) is not None: pairs.append((na, nb))
    block("static fits", fails, X.fits, C, pairs)

def cable_vs_head(C, h):
    """the stretch of flat cable that does not turn with the head, against every part that does"""
    out = {}
    pts, w, t, fold = G.cable_points(C.L, h)
    q = next(p for p in C.L["parts"] if p["name"] == "camera_cable")["add"][0]["ribbon"]["pts"]
    segs = G.ribbon_segments(pts, w, t, fold)
    flags = [p[3] for p in q] if len(q) == len(pts) else [math.hypot(p[0] - D.PX, p[2] - D.PZ) < D.RB for p in pts]
    fixed = [x for i, x in enumerate(segs[:len(pts) - 1]) if not flags[i] and not flags[i + 1]] + [segs[-1]]
    for a in fixed:
        a = F._mesh(a.wrapped)
        for n, m in C.metas.items():
            if m["group"] != "head" or m["kind"] in X.FLEX: continue
            d = F.dist(a, C.raw(n, h)[0], 1.0)
            if d is not None and d < out.get(n, (9,))[0]: out[n] = (d, f"head{h:+.0f}")
    return {("camera_cable(fixed)", n): v for n, v in out.items()}

def part_head(C, fails):
    res, extra = [], {}
    head = [n for n, m in C.metas.items() if m["group"] == "head" or m["flex"]]
    rest = [n for n, m in C.metas.items() if m["group"] not in ("head", "lift", "pushrod") and not m["flex"]]
    pairs = [(a, b) for a in head for b in rest] + [(a, b) for a, b in itertools.combinations(head, 2) if C.metas[a]["flex"] or C.metas[b]["flex"]]
    pairs = [p for p in pairs if C.wanted(*p) and not C.allowed(*p)]
    for h in C.HSW:
        res += [r for a, b in pairs if (r := C.measure(a, b, h, C.LIFTS[0]))]
        if C.wanted("camera_cable") and "poses" not in C.metas["camera_cable"]:          # a cable that bends with the head has its own table below
            for k, v in cable_vs_head(C, h).items():
                if v[0] < extra.get(k, (9,))[0]: extra[k] = v
        for d in (C._raw, C._tri):
            for k in [k for k in d if k[1] is not None]: del d[k]
    print(f"head in {len(C.HSW)} positions, {HEAD_STEP} deg or less apart; {len(pairs)} pairs, {len(res)} pair-poses nearer than {NEAR}")
    if not C.only and len(res) < 100: fails.append("head sweep did not run")
    overlaps(C, res, fails); clearances(C, res, fails); rings(C, fails); soft_clearances(C, res, extra, fails)
    print("\n== flat cable and looms that bend with the head, against every rigid part, any pose (need >= %.2f, contact counts as a fault)" % RIBBON_GAP)
    rg = {}
    for na, nb, h, l, v, d in res:
        a, b = C.metas[na], C.metas[nb]
        if not (a["flex"] or b["flex"]) or "volume" in (a["kind"], b["kind"]): continue
        w_, o = (a, b) if a["flex"] else (b, a)
        if o["kind"] in ("wire", "plug") and "camera_cable" not in (na, nb): continue
        k = (w_["name"], o["name"])
        if k not in rg or d < rg[k][0]: rg[k] = (d, C.pose_str(na, nb, h, l), h, l)
    for (w_, n), (d, ps, h, l) in sorted(rg.items(), key=lambda kv: kv[1][0])[:30]:
        print(f"  {'ok' if d >= RIBBON_GAP - 1e-3 else 'FAIL':4s} {w_:22s} {n:22s} {ps:18s} {d:6.2f}" + ("" if d >= RIBBON_GAP - 1e-3 else C.spot(w_, n, h, l)))
    low = [f"{k[0]}|{k[1]} {v[0]:.2f}" for k, v in rg.items() if v[0] < RIBBON_GAP - 1e-3]
    if low: fails.append(f"flexible parts touch: {low}")

def part_lift(C, fails):
    res = []
    lift = [n for n, m in C.metas.items() if m["group"] in ("lift", "pushrod")]
    fixed = [n for n, m in C.metas.items() if m["group"] not in ("head", "lift", "pushrod") and not m["flex"]]
    head = [n for n, m in C.metas.items() if m["group"] == "head" or m["flex"]]
    own = [(a, b) for a, b in itertools.combinations(lift, 2) if C.metas[a]["group"] != C.metas[b]["group"] or C.metas[a]["group"] == "pushrod"]
    ok = lambda p: C.wanted(*p) and not C.allowed(*p)
    pf = [p for p in [(a, b) for a in lift for b in fixed] + own if ok(p)]; ph = [p for p in ((a, b) for a in lift for b in head) if ok(p)]
    for l in C.LSW: res += [r for a, b in pf if (r := C.measure(a, b, 0.0, l))]
    for h in C.HSW:
        for l in C.LSW: res += [r for a, b in ph if (r := C.measure(a, b, h, l))]
        for d in (C._raw, C._tri):
            for k in [k for k in d if k[1] is not None]: del d[k]
    print(f"lift in {len(C.LSW)} positions, {LIFT_STEP} deg or less apart, each with the head in {len(C.HSW)}; {len(pf) + len(ph)} pairs, {len(res)} pair-poses nearer than {NEAR}")
    if not C.only and len(res) < 20: fails.append("lift sweep did not run")
    overlaps(C, res, fails); clearances(C, res, fails); soft_clearances(C, res, {}, fails)
    if not C.only:
        block("lift linkage", fails, X.linkage, C)
        block("play of the fork", fails, X.fork_play, C)

# ---------------------------------------------------------------- guards
def guards(C, fails):
    print("\n== guards (completeness, datums, wire ends, seating, one solid per printed part)")
    L, B = C.L, C.B; n0 = len(fails); names = {p["name"]: p for p in L["parts"]}
    miss = [n for n in REQUIRED if n not in names]
    if miss: fails.append("missing parts " + ",".join(miss)); print("  FAIL missing " + ", ".join(miss))
    if L["poses"]["head_deg"] != D.HEAD or L["poses"]["lift"] != D.LIFT: fails.append("pose set differs from datums.py")
    j = L["joints"]
    for want, got, what in (((D.PX, D.PZ), j["head"]["axis_point"][::2], "head axis"), (D.LP, j["lift"]["axis_point"][::2], "lift axis")):
        if math.dist(want, got) > 1e-3: fails.append(f"{what} differs from datums.py: {got}")
    bb = F.tri_box(B["main_board"].tri)
    if not (abs(bb[0] - 7) < 0.3 and abs(bb[3] - 71) < 0.3 and abs(bb[1] + 19.5) < 0.3 and abs(bb[4] - 19.5) < 0.3):
        fails.append(f"board STEP is not at the handoff position: {[round(v, 1) for v in bb]}")
    for n in names:
        if n.startswith("cliff_") and abs(F.tri_box(B[n].tri)[2] - 4.0) > 0.05: fails.append(f"{n} face is not at Z 4")
    for n in C.printed():
        vols = [F.raw_volume(s) for s in F.solids(B[n].raw)]
        if sum(v > 0.01 for v in vols) != 1: fails.append(f"{n} is {len(vols)} solids: {[round(v, 1) for v in vols[:6]]}")
    worst = (0.0, "")
    for n, m in C.metas.items():
        if m["kind"] != "wire": continue
        ends = m.get("connects") or CONNECTS.get(n)
        if not ends: fails.append(f"wire {n} has no 'connects'"); continue
        for e in ends:
            if e not in B: fails.append(f"wire {n} connects {e}, which does not exist") if e != "camera_cable" else None; continue
            d = F.nearest(B[n].raw, B[e].raw); worst = max(worst, (d, f"{n} to {e}"))
            if d > END: fails.append(f"wire {n} does not reach {e}: {d:.1f} mm")
    print(f"  wire ends: largest gap {worst[0]:.2f} mm at {worst[1]} (limit {END})")
    hard = [n for n in B if n == "main_board" or (n in names and names[n]["kind"] == "printed")]
    worst = (0.0, "")
    for n, p in names.items():
        if p["kind"] not in ("bought", "plug") or n not in B: continue
        via = SEAT_VIA.get(n)
        d = F.nearest(B[n].raw, B[via].raw) if via in B else min(F.nearest(B[n].raw, B[h].raw) for h in hard if F.gap(C.raw(n)[1], C.raw(h)[1]) < 5)
        worst = max(worst, (d, n))
        if d > SEAT: fails.append(f"{n} floats {d:.1f} mm from anything that holds it")
    print(f"  seating: loosest {worst[1]} {worst[0]:.2f} mm (limit {SEAT})")
    if "camera_cable" in names:
        for h in C.HEADS:
            pts = G.cable_points(L, h)[0]; x, y, z = pts[0]; zu = L["board"]["z_upper_face"]
            if not (14.8 <= x <= 34.1 and 13.8 <= y <= 19.5 and zu <= z <= zu + 2.5): fails.append(f"cable does not start in J21: {pts[0]}")      # J21: X 14.8..34.1, Y 13.8..19.0, mouth 0..2 above the board
            d = F.nearest(G.Vertex(*pts[-1]).wrapped, C.raw("camera", h)[0]) if False else min(s.distance_to(G.Vertex(*pts[-1])) for s in F.b3d(C.raw("camera", h)[0]).solids())
            if d > 1.0: fails.append(f"cable end is {d:.1f} mm from the camera at head {h}")
    print(f"  {'ok' if len(fails) == n0 else 'FAIL'}: {len(REQUIRED)} required parts, {len(L['screws'])} screws")

def keepouts(C, fails):
    print("\n== keep-outs")
    hits, n = [], 0; ax = C.L["joints"]["head"]["axis_point"]; names = [k["name"] for k in C.L["keepouts"]]
    for k in KEEPOUTS:
        if k not in names: fails.append(f"keep-out {k} is missing")
    for k in C.L["keepouts"]:
        zone = F._mesh(G.prim(k["prim"]).wrapped); idle = True
        for name, m in C.metas.items():
            if any(name.startswith(p) for p in k["ignore"]) or ("screws" in k["ignore"] and m["kind"] == "screw"): continue
            if k.get("only") and name not in k["only"]: continue
            if k["name"] == "antenna_zone_metal" and m["kind"] == "printed": continue
            if k["poses"] == "h0_low": combos = [(0.0, C.LIFTS[0])]
            elif k["poses"] in ("low_head_frame", "low_head_static"): combos = [(h, C.LIFTS[0]) for h in (k.get("heads") or C.HEADS)]
            else: combos = [(h, l) for h in C.HEADS for l in C.LIFTS]
            done = set()
            for h, l in combos:
                fr = h if k["poses"] == "low_head_frame" else 0.0; key = (C.key(name, h, l), fr)
                if key in done: continue
                done.add(key); idle = False; n += 1
                z = F.place(zone, F.turn_y((ax[0], ax[2]), fr)); s, b = C.raw(name, h, l)
                if F.gap(F.box_of(z), b) > 0: continue
                v, _ = F.contact(z, s, 0.5)
                if v > VOL_LIM: hits.append((k["name"], name, h, l, v))
        if idle: fails.append(f"keep-out {k['name']} was not tested against anything")
    for k, name, h, l, v in hits: print(f"  FAIL {k:20s} {name:22s} head{h:+.0f} lift{l:+.0f} {v:8.1f} mm3")
    if hits: fails.append(f"{len(hits)} keep-out hits: " + ", ".join(sorted({f'{h[1]} in {h[0]}' for h in hits})[:6]))
    else: print(f"  all clear ({len(names)} zones, {n} tests)")

def size_and_balance(C, fails):
    print("\n== overall size (bought + printed + screws)")
    solid = [n for n, m in C.metas.items() if m["kind"] in ("bought", "printed", "board", "screw")]
    lname = {v: k for k, v in C.L["poses"]["lift"].items()}; low, mid, high = C.LIFTS
    for h, l in ((0.0, low), (0.0, mid), (0.0, high), (C.HEADS[0], low), (C.HEADS[-1], low), (C.HEADS[-1], high)):
        b = [F.tri_box(C.tri(n, h, l)) for n in solid]
        dim = [max(q[i + 3] for q in b) - min(q[i] for q in b) + (0.03 if i != 2 else 0.0) for i in range(3)]        # the mesh is up to 0.03 inside
        print(f"  head{h:+4.0f} lift-{lname[l]:4s}: L {dim[0]:6.1f}  W {dim[1]:5.1f}  H {dim[2]:5.1f}")
        if h == 0.0:
            for v, lo, hi, nm in zip(dim, (0, 60, 76), (125, 70.05, 86), "LWH"):
                if not lo <= v <= hi + 1e-6: fails.append(f"size {nm}={v:.1f} at head {h} lift {lname[l]}")
            C.longest = max(getattr(C, "longest", 0), dim[0])
    if C.longest < 115: fails.append(f"longest pose is only {C.longest:.1f}")
    top = max((max(F.tri_box(C.tri(n, h))[5] for n, m in C.metas.items() if m["group"] == "head" and m["kind"] == "printed"), h) for h in C.HSW)
    fixed = max((F.tri_box(C.tri(n))[5], n) for n, m in C.metas.items() if m["group"] == "fixed" and m["kind"] == "printed")
    print(f"  highest point over the whole head travel: {top[0]:.2f} at head {top[1]:+.0f}; of the body {fixed[0]:.2f} ({fixed[1]})")
    if max(top[0], fixed[0]) > 86.0: fails.append(f"highest point Z {max(top[0], fixed[0]):.2f}")
    w = C.L["joints"]["wheels"]; xr, xf = w["rear_axle"][0], w["front_axle"][0]
    print("\n== mass and balance (track contact X %.0f..%.0f, need 15 inside it in every pose)" % (xr, xf))
    worst = 99
    for h in C.HEADS:
        for l in C.LIFTS:
            M, S = 0.0, np.zeros(3)
            for n, m in C.metas.items():
                if m["kind"] in ("ribbon", "volume") or n not in C.B: continue
                it = C.B[n]
                g = 0.25 if m["kind"] == "screw" else m["mass_g"] if m.get("mass_g") is not None else it.vol * 1.27e-3 * 0.8
                t = F.matrix(C.L, m["group"], h, l); M += g; S += g * (t[:3, :3] @ it.com + t[:3, 3])
            c = S / M; marg = min(c[0] - xr, xf - c[0]); worst = min(worst, marg)
            print(f"  head{h:+4.0f} lift-{lname[l]:4s}: {M:5.0f} g  centre ({c[0]:5.1f},{c[1]:5.1f},{c[2]:5.1f})  inside by {marg:5.1f} mm, tip angle {math.degrees(math.atan(marg / c[2])):4.1f} deg")
    if worst < 15: fails.append(f"centre of gravity only {worst:.1f} inside the track contact")

def part_guards(C, fails):
    try: guards(C, fails)
    except KeyError as e: print("  FAIL stopped at", e); fails.append(f"guards stopped, {e} is missing")
    block("outlines", fails, X.outlines, C.L)
    block("screws: thread engagement and what is under the head", fails, X.screws, C)
    block("soldered wire ends against the handoff holes (X = x + 13, Y = y - 19.5)", fails, X.wire_holes, C.L)
    block("drive", fails, X.drivetrain, C)
    block("antenna distances", fails, X.antenna, C)
    block("camera cable (path + 3.5 in J21, limit 75)", fails, X.cable, C)
    block("face", fails, X.face, C)
    keepouts(C, fails); size_and_balance(C, fails)

# ---------------------------------------------------------------- assembly
def part_assembly(C, fails, shard):
    L, n, nbad = C.L, 0, 0
    if shard == 0: fails.extend(X.assembly_coverage(L))
    print("insertion sweeps (1 mm steps, > 0.5 mm3) and driver access")
    for k, st in enumerate(L["assembly"]):
        head = f"  step {k + 1}: {st['title']}"
        for j, m in enumerate(st["moves"]):
            n += 1
            if n % 2 != shard or not C.wanted(*m["parts"]): continue
            if head: print(head); head = None
            t = time.time(); hit = X.sweep_move(C, k, j)
            label = " ".join(m["parts"]) + (" (into " + " ".join(m["into"]) + ")" if m["into"] else "")
            if hit is None: print(f"    flex  {label}: elastic fit, not swept")
            elif hit: nbad += 1; print(f"    FAIL  {label}: {hit}")
            else: print(f"    clear {label}" + (f" ({time.time() - t:.0f} s)" if time.time() - t > 10 else ""))
        for s in st["screws"]:
            n += 1
            if n % 2 != shard or not C.wanted(s): continue
            if head: print(head); head = None
            hit = X.driver(C, k, s)
            nbad += bool(hit); print(f"    {'FAIL ' if hit else 'ok   '} driver {s}" + (f": {hit}" if hit else ""))
    if nbad: fails.append(f"{nbad} assembly moves or drivers blocked")
    if shard == 1 and not C.only:
        block("thick board", fails, X.fat_board, C)
        block("battery exchange", fails, X.battery_out, C)

def part_walls(C, fails):
    names = [n for n in C.printed() if C.wanted(n)]
    print("wall thickness by ray casting (area mm2, thinnest mm, where)")
    for n in names:
        lines, f = X.walls(C, n); print("\n".join(lines)); fails += f
    print("\n== printing: face on the bed, overhang")
    for n in names + [t for t in ("track_left", "track_right") if C.wanted(t)]:
        lines, f = X.printing(C, n); print("\n".join(lines)); fails += f

def part_look(C, fails, which):
    print("mm2 of bought parts, board and wires in the normal views")
    for h, l in ([(0.0, 0)], [(45.0, 0), (45.0, 2)], [(-22.0, 0)])[which]:
        lines, f = X.look(C, h, C.LIFTS[l], None if l == 0 else ("front left", "front low left", "left above", "rear left")); print(f" lift {C.LIFTS[l]:+.0f}"); print("\n".join(lines)); fails += f
    if which == 2: block("slot of the head", fails, X.slot, C, sweep_angles(C.HEADS[0], C.HEADS[-1], 7.5, C.HEADS))

PARTS = {"guards": part_guards, "static": part_static, "fits": part_fits, "head": part_head, "lift": part_lift,
         "assembly1": lambda C, f: part_assembly(C, f, 0), "assembly2": lambda C, f: part_assembly(C, f, 1), "walls": part_walls,
         "look1": lambda C, f: part_look(C, f, 0), "look2": lambda C, f: part_look(C, f, 1), "look3": lambda C, f: part_look(C, f, 2)}

# ----------------------------------------------------------------
def run_here(name, only):
    t = time.time(); fails = []
    print("#" * 20, name)
    try:
        C = Context(only); print(f"solids ready after {time.time() - t:.0f} s")
        PARTS[name](C, fails)
        if C.used: print("\nexceptions of the layout used here:"); [print(f"  {C.exceptions[i]['check']} {C.exceptions[i]['part']}: {C.exceptions[i]['why']}") for i in sorted(C.used)]
    except Exception:
        import traceback
        traceback.print_exc(file=sys.stdout); fails.append(f"{name} stopped with an error")
    print(f"\n{name}: " + ("PASS" if not fails else f"FAIL ({len(fails)})\n  - " + "\n  - ".join(fails)) + f"\n({time.time() - t:.0f} s)", flush=True)
    return fails

def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if "--layout" in a: os.environ["VIO_LAYOUT"] = str(pathlib.Path(opt("--layout")).resolve())
    if "--exported" in a: os.environ["VIO_EXPORTED"] = "1"
    names = [n for p in opt("--part", ",".join(PARTS)).split(",") for n in PARTS if n == p or re.fullmatch(p + r"\d", n)]
    if not names: sys.exit("unknown part, choose from " + ", ".join(PARTS))
    only = opt("--only", "").split(",") if "--only" in a else None
    if len(names) == 1: sys.exit(1 if run_here(names[0], only) else 0)
    t0, jobs = time.time(), int(opt("--jobs", 4)); F.clean_cache()
    F.build(F.load())                                   # fills the cache once, before the parts read it
    order = [n for n in ("head", "assembly1", "assembly2", "look1", "look2", "look3", "lift", "guards", "walls", "static", "fits") if n in names]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="vio_check_")); running, done = {}, {}
    base = [sys.executable, str(pathlib.Path(__file__).resolve())] + (["--only", opt("--only")] if only else [])
    while order or running:
        while order and len(running) < jobs:
            n = order.pop(0); f = open(tmp / n, "w")
            running[n] = (subprocess.Popen(base + ["--part", n], stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8")), f)
        for n, (p, f) in list(running.items()):
            if p.poll() is not None:
                f.close(); done[n] = p.returncode; del running[n]
                print(f"{n}: {'pass' if p.returncode == 0 else 'FAIL'} ({time.time() - t0:.0f} s)", file=sys.stderr, flush=True)
        time.sleep(0.2)
    text = {n: (tmp / n).read_text(encoding="utf-8", errors="replace") for n in names}
    bad = [n for n in names if done[n] != 0]
    total = "\n".join(text[n] for n in names) + "\n" + "=" * 60 + "\n"
    ex = F.load().get("exceptions", [])
    total += f"{len(ex)} exceptions listed in the layout:\n" + "".join(f"  {e['check']:8s} {e['part']}: {e['why']}\n" for e in ex)
    total += ("PASS" if not bad else "FAIL in " + ", ".join(bad) + "\n" + "\n".join("  " + l for n in bad for l in [n + ":"] + text[n].split(f"\n{n}: ")[-1].splitlines()[1:-1])) + f"\n({time.time() - t0:.0f} s, {jobs} at a time)\n"
    out = opt("--out", None if os.environ.get("VIO_LAYOUT") or os.environ.get("VIO_EXPORTED") or only or len(names) < len(PARTS) else str(G.HERE / "check_output.txt"))
    if out: pathlib.Path(out).write_text(total, encoding="utf-8")
    print(total)
    for f in tmp.iterdir(): f.unlink()
    tmp.rmdir()
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
