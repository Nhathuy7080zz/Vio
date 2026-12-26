"""Build every solid of layout.json with build123d. build(layout, head_deg, lift_name) -> {name: (meta, shape)}"""
import json, math, pathlib, functools
from build123d import (Vertex, Solid, Face, Wire, Vector, Plane, Axis, Compound, Location, Edge, extrude, fillet, import_step)

HERE = pathlib.Path(__file__).parent

def load():
    return json.loads((HERE / "layout.json").read_text())

def V(p): return Vector(*[float(a) for a in p])

def poly_face(pts3):
    return Face(Wire.make_polygon([V(p) for p in pts3], close=True))

def round_poly(pts, n=8):
    """[[u,v,r?]] -> polyline with filleted corners (arcs as n segments)"""
    out, m = [], len(pts)
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0
        if r <= 0:
            out.append((p[0], p[1])); continue
        a, c = pts[i - 1], pts[(i + 1) % m]
        u = (a[0] - p[0], a[1] - p[1]); v = (c[0] - p[0], c[1] - p[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        u = (u[0] / lu, u[1] / lu); v = (v[0] / lv, v[1] / lv)
        th = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
        t = r / math.tan(th / 2)
        t = min(t, lu * 0.999, lv * 0.999); r = t * math.tan(th / 2)
        bis = (u[0] + v[0], u[1] + v[1]); lb = math.hypot(*bis)
        d = r / math.sin(th / 2)
        o = (p[0] + bis[0] / lb * d, p[1] + bis[1] / lb * d)
        s = (p[0] + u[0] * t, p[1] + u[1] * t); e = (p[0] + v[0] * t, p[1] + v[1] * t)
        a0 = math.atan2(s[1] - o[1], s[0] - o[0]); a1 = math.atan2(e[1] - o[1], e[0] - o[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(o[0] + r * math.cos(a0 + da * k / n), o[1] + r * math.sin(a0 + da * k / n)) for k in range(n + 1)]
    clean = []
    for q in out:
        if not clean or math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > 1e-4:
            clean.append(q)
    if math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 1e-4:
        clean.pop()
    return clean

def cylinder(p0, p1, r):
    d = V(p1) - V(p0)
    return Solid.make_cylinder(r, d.length, Plane(origin=V(p0), z_dir=d.normalized()))

def fuse(shapes):
    shapes = [s for s in shapes if s is not None]
    if not shapes: return None
    a = shapes[0]
    return a.fuse(*shapes[1:]) if len(shapes) > 1 else a

def ribbon_widths(pts, fold):
    """unit width direction of each segment: along X before the crease at point `fold`; after it the Y axis made square to
    the segment (the cable is wound round axes along Y, whatever its heading)"""
    out = []
    for i in range(len(pts) - 1):
        d = (V(pts[i + 1]) - V(pts[i])).normalized()
        out.append(Vector(1, 0, 0) if i < fold else (Vector(0, 1, 0) - d * d.Y).normalized())
    return out

def ribbon_segments(pts, width, t, fold):
    """flat cable, one loft per segment"""
    def ring(o, wi, n):
        return Wire.make_polygon([o + wi + n, o - wi + n, o - wi - n, o + wi - n], close=True)
    out = []
    for i, w in enumerate(ribbon_widths(pts, fold)):
        p, q = V(pts[i]), V(pts[i + 1])
        n = (q - p).normalized().cross(w).normalized() * (t / 2)
        wi = w * (width / 2)
        out.append(Solid.make_loft([ring(p, wi, n), ring(q, wi, n)], True))
    # the flat crease reaches further out than either strip: a two-layer triangle beyond the end of the first run
    c, h = V(pts[fold]), V(pts[fold + 1]) - V(pts[fold])
    hx, hy = h.X / math.hypot(h.X, h.Y), h.Y / math.hypot(h.X, h.Y)
    slope = (1 + hy) / hx                                     # the crease bisects incoming +Y and the new heading
    a, b = (c.X - width / 2, c.Y - slope * width / 2), (c.X + width / 2, c.Y + slope * width / 2)
    # both strips end at the crease line: what a loft leaves beyond it does not exist in a folded cable
    k = 60 / math.hypot(1, slope); u, v = (k, k * slope), (k * slope, -k)
    side = [(c.X - u[0], c.Y - u[1], -50), (c.X + u[0], c.Y + u[1], -50), (c.X + u[0] + v[0], c.Y + u[1] + v[1], -50), (c.X - u[0] + v[0], c.Y - u[1] + v[1], -50)]
    keep = Solid.extrude(poly_face(side), Vector(0, 0, 200))
    for i in range(len(pts) - 1):
        if i < fold or math.dist(pts[i], pts[fold]) < width: out[i] = as_shape(out[i].intersect(keep))
    tri = [(a[0], a[1], c.Z - 0.4), (b[0], a[1], c.Z - 0.4), (b[0], b[1], c.Z - 0.4)]
    out.append(Solid.extrude(poly_face(tri), Vector(0, 0, 0.8)))
    return out

def rounded_prism(q):
    """extruded outline with true arcs whose two end faces (across the extrusion) have edges rounded with radius r.
    q = {plane, pts [[u, v, fillet_r?]], frm, to, r}. Optional "only": [[u0, u1, v0, v1]], edges whose middle lies in one of these boxes"""
    a, b = min(q["frm"], q["to"]), max(q["frm"], q["to"])
    at = dict(XZ=lambda u, v: Vector(u, a, v), YZ=lambda u, v: Vector(a, u, v), XY=lambda u, v: Vector(u, v, a))[q["plane"]]
    d = Vector(*dict(XZ=(0, 1, 0), YZ=(1, 0, 0), XY=(0, 0, 1))[q["plane"]])
    pts, E, T = q["pts"], [], []
    for i, p in enumerate(pts):
        c = round_poly([pts[i - 1][:2], p, pts[(i + 1) % len(pts)][:2]], 2)
        c = [x for x in c if math.dist(x, pts[i - 1][:2]) > 1e-6 and math.dist(x, pts[(i + 1) % len(pts)][:2]) > 1e-6] if len(p) > 2 and p[2] > 0 else [tuple(p[:2])]
        T.append(c)
    for i, c in enumerate(T):
        if len(c) == 3: E.append(Edge.make_three_point_arc(at(*c[0]), at(*c[1]), at(*c[2])))
        nx = T[(i + 1) % len(T)][0]
        if math.dist(c[-1], nx) > 1e-4: E.append(Edge.make_line(at(*c[-1]), at(*nx)))
    s = Solid.extrude(Face(Wire(E)), d * (b - a))
    k = dict(XZ="Y", YZ="X", XY="Z")[q["plane"]]; uv = dict(XZ="XZ", YZ="YZ", XY="XY")[q["plane"]]
    def end(e):
        m = e.center()
        return min(abs(getattr(m, k) - a), abs(getattr(m, k) - b)) < 1e-4 and ("only" not in q or any(w[0] <= getattr(m, uv[0]) <= w[1] and w[2] <= getattr(m, uv[1]) <= w[3] for w in q["only"]))
    return as_shape(fillet([e for e in s.edges() if end(e)], q["r"]))

def prim(p):
    if "box" in p:
        x0, x1, y0, y1, z0, z1 = p["box"]
        s = Solid.make_box(x1 - x0, y1 - y0, z1 - z0, Plane(origin=(x0, y0, z0)))
        if "rot" in p:
            r = p["rot"]
            ax = dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))[r["axis"]]
            s = s.rotate(Axis(V(r["about"]), V(ax)), r["deg"])
        return s
    if "cyl" in p: return cylinder(*p["cyl"])
    if "cone" in p:
        p0, p1, r0, r1 = p["cone"]; d = V(p1) - V(p0)
        return Solid.make_cone(r0, r1, d.length, Plane(origin=V(p0), z_dir=d.normalized()))
    if "path" in p:
        pts, r = p["path"]
        segs = [cylinder(pts[i], pts[i + 1], r) for i in range(len(pts) - 1)]
        segs += [Solid.make_sphere(r, Plane(origin=V(q))) for q in pts[1:-1]]
        return Compound(segs)          # kept unfused: overlaps only matter against other parts
    if "prism" in p:
        q = p["prism"]; pl, frm, to = q["plane"], q["frm"], q["to"]
        a, b = min(frm, to), max(frm, to)
        uv = round_poly(q["pts"])
        if pl == "XZ": pts3, d = [(u, a, v) for u, v in uv], (0, 1, 0)
        elif pl == "YZ": pts3, d = [(a, u, v) for u, v in uv], (1, 0, 0)
        else: pts3, d = [(u, v, a) for u, v in uv], (0, 0, 1)
        return Solid.extrude(poly_face(pts3), V(d) * (b - a))
    if "rprism" in p:
        return rounded_prism(p["rprism"])
    if "isect" in p:
        s = prim(p["isect"][0])
        for q in p["isect"][1:]:
            s = s.intersect(prim(q))
            s = as_shape(s)
        return s
    if "pyramid" in p:
        q = p["pyramid"]; a = V(q["apex"]); L = q["length"]
        def ring(dist):
            hw = dist * math.tan(math.radians(q["half_h"])) + 0.05
            pts = []
            for sy, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                ang = math.radians(q["pitch"] + sz * q["half_v"])
                pts.append((a.X + dist, a.Y + sy * hw, a.Z + dist * math.tan(ang) + sz * 0.05))
            return Wire.make_polygon([V(x) for x in pts], close=True)
        return Solid.make_loft([ring(0.2), ring(L)], True)
    raise ValueError(p)

def as_shape(x):
    if x is None: return None
    if isinstance(x, (list, tuple)):
        return Compound(list(x)) if len(x) != 1 else x[0]
    return x

def solids_of(s):
    return [] if s is None else list(s.solids())

def cut(s, tools):
    for t in tools:
        if s is None: break
        for tt in (solids_of(t) or [t]):
            s = as_shape(s.cut(tt))
    return s

def build_part(p):
    s = fuse([prim(a) for a in p["add"]])
    s = cut(s, [prim(a) for a in p.get("sub", [])])
    if p.get("add_after"):
        s = as_shape(s.fuse(*[prim(a) for a in p["add_after"]]))
    s = cut(s, [prim(a) for a in p.get("sub_after", [])])
    return s

@functools.lru_cache(maxsize=1)
def board_shape(path):
    s = import_step(str(HERE / path))
    s = s.rotate(Axis.X, 180).moved(Location((13, -19.5, 34.6)))
    return Compound(list(s.solids()))

def screw_shape(sc, dims):
    d = dims[sc["size"]]; o = V(sc["seat"]); u = V(sc["dir"]).normalized()
    shank = cylinder(o, o + u * sc["length"], d["shank_r"])
    head = cylinder(o - u * d["head_h"], o, d["head_r"])
    return Compound([shank, head])

# ---------------------------------------------------------------- poses
def rot_y(shape, pivot, deg):
    """positive = nose/arm up (X forward rises)"""
    if abs(deg) < 1e-9: return shape
    return shape.rotate(Axis(Vector(pivot[0], 0, pivot[1]), Vector(0, 1, 0)), -deg)

def rot_pt(p, pivot, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, z = p[0] - pivot[0], p[2] - pivot[1]
    return [pivot[0] + c * x - s * z, p[1], pivot[1] + s * x + c * z]

def flex_points(p, head_deg):
    """centre line of a flexible part (group "flex": camera cable, looms) at this tilt, between the solved poses (flex.py)"""
    H, Q = p["poses"]["head_deg"], p["poses"]["pts"]
    i = max(0, min(len(H) - 2, sum(h <= head_deg for h in H) - 1)); t = (head_deg - H[i]) / (H[i + 1] - H[i])
    return [[a + (b - a) * t for a, b in zip(u, v)] for u, v in zip(Q[i], Q[i + 1])]

def cable_points(L, head_deg):
    p = next(p for p in L["parts"] if p["name"] == "camera_cable"); q = p["add"][0]["ribbon"]
    return flex_points(p, head_deg), q["width"], q["t"], q["fold"]

def cable_taut(L, head_deg):
    """shortest length of cable that still reaches (insertion, crease, bend at the camera included)"""
    T = next(p for p in L["parts"] if p["name"] == "camera_cable")["taut_length"]
    i = max(0, min(len(T) - 2, sum(h <= head_deg for h, _ in T) - 1)); (h0, a), (h1, b) = T[i], T[i + 1]
    return a + (b - a) * (head_deg - h0) / (h1 - h0)

@functools.lru_cache(maxsize=4096)
def _horn(ch, cv, hh, hv, rc, rh, off, mid, hmid, arm):
    e = lambda x, z, r, a: (x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)))
    rod = math.dist(e(ch, cv, rc, off + mid), e(hh, hv, rh, hmid)); h = hmid
    n = max(1, math.ceil(abs(arm - mid) / 2))
    for k in range(1, n + 1):                                  # follow the arm from the middle, so that the solution stays on its branch
        q = e(ch, cv, rc, off + mid + (arm - mid) * k / n)
        for _ in range(30):
            f = math.dist(e(hh, hv, rh, h), q) - rod
            if abs(f) < 1e-9: break
            h -= max(-5, min(5, f * 0.02 / (math.dist(e(hh, hv, rh, h + .01), q) - math.dist(e(hh, hv, rh, h - .01), q))))
    return h

def horn_angle(k, arm_deg):
    """angle of the lift horn for an arm angle, general four-bar; k = joints.lift.linkage"""
    return _horn(*k["crank_pivot"], *k["horn_pivot"], k["crank_length"], k["horn_length"], k["crank_angle_minus_arm_angle_deg"], k["mid_arm_deg"], k["horn_angle_at_mid_deg"], arm_deg)

def rod_shape(L, lift_deg):
    k = L["joints"]["lift"]["linkage"]; y = k["rod_plane_y"]
    end = lambda o, r, a: (o[0] + r * math.cos(math.radians(a)), y, o[1] + r * math.sin(math.radians(a)))
    p = end(k["horn_pivot"], k["horn_length"], horn_angle(k, lift_deg)); q = end(k["crank_pivot"], k["crank_length"], lift_deg + k["crank_angle_minus_arm_angle_deg"])
    return Compound([cylinder(p, q, k["rod_dia"] / 2)]), p, q

def build_static(L):
    """shapes at head 0 / arm angle 0 (modelling pose)"""
    out = {}
    for p in L["parts"]:
        if p["kind"] == "board":
            out[p["name"]] = board_shape(L["board"]["file"])
        elif p["kind"] != "ribbon":
            out[p["name"]] = build_part(p)
    for sc in L["screws"]:
        out["screw_" + sc["name"]] = screw_shape(sc, L["screw_dims"])
    return out

def metas_of(L):
    out = [dict(p) for p in L["parts"]]
    out += [dict(name="screw_" + s["name"], kind="screw", group=s["group"], holds=s["into"], add=[], color=s.get("color")) for s in L["screws"]]
    out.append(dict(name="pushrod", kind="bought", group="pushrod", holds=["lift_horn", "lift_crank"], mass_g=0.3))
    return out

def pose_part(L, base, m, head_deg, lift):
    """one part in the requested pose; lift = name of a pose or arm angle in degrees"""
    n, g = m["name"], m["group"]
    a = L["poses"]["lift"].get(lift, lift) if isinstance(lift, str) else lift
    if m["kind"] == "ribbon":
        return Compound(ribbon_segments(*cable_points(L, head_deg)))
    if "poses" in m: return prim(dict(path=[flex_points(m, head_deg), m["poses"]["r"]]))
    if n == "pushrod": return rod_shape(L, a)[0]
    axis = lambda j: (L["joints"][j]["axis_point"][0], L["joints"][j]["axis_point"][2])
    if g == "head": return rot_y(base[n], axis("head"), head_deg)
    if g == "lift": return rot_y(base[n], axis("lift"), a)
    if g == "pushrod":                                          # horn: modelled at arm angle 0
        k = L["joints"]["lift"]["linkage"]; return rot_y(base[n], k["horn_pivot"], horn_angle(k, a) - horn_angle(k, 0.0))
    return base[n]

def pose(L, base, head_deg, lift):
    """-> {name: (meta, shape)} in the requested pose"""
    return {m["name"]: (m, pose_part(L, base, m, head_deg, lift)) for m in metas_of(L)}

if __name__ == "__main__":
    import time
    t = time.time(); L = load(); base = build_static(L)
    for n, s in base.items():
        if not n.startswith("screw_"):
            bb = s.bounding_box()
            print(f"{n:22s} solids={len(s.solids()):3d} vol={s.volume:9.1f} bb=({bb.min.X:.1f},{bb.min.Y:.1f},{bb.min.Z:.1f})..({bb.max.X:.1f},{bb.max.Y:.1f},{bb.max.Z:.1f})")
    print("built in", round(time.time() - t, 1), "s")
