"""Finishing of each printed part. Runs inside Fusion (loaded by fusion_lib.py).
Edges are picked by geometry (faces, direction, position, convexity), never by index.
Every feature that fails is logged with the word FAILED."""
import math, os, types
import adsk.core, adsk.fusion

MM = 0.1
AXIS = dict(x=0, y=1, z=2)


def shared_numbers():
    g = {"__name__": "datums"}
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "layout", "datums.py")
    with open(path) as f:
        exec(compile(f.read(), path, "exec"), g)
    return types.SimpleNamespace(**g)


D = shared_numbers()


def vi(v):
    return adsk.core.ValueInput.createByReal(v * MM)


def arr(p):
    return [p.x / MM, p.y / MM, p.z / MM]


def midpoint(e):
    ev = e.evaluator
    _, a, b = ev.getParameterExtents()
    _, p = ev.getPointAtParameter((a + b) / 2)
    return p


def convexity(e):
    """+1 convex, -1 concave, 0 smooth"""
    if e.coEdges.count != 2:
        return 0
    ce = e.coEdges.item(0)
    f1 = ce.loop.face
    f2 = e.coEdges.item(1).loop.face
    ev = e.evaluator
    _, a, b = ev.getParameterExtents()
    _, p = ev.getPointAtParameter((a + b) / 2)
    _, t = ev.getTangent((a + b) / 2)
    _, n1 = f1.evaluator.getNormalAtPoint(p)
    _, n2 = f2.evaluator.getNormalAtPoint(p)
    n1.normalize()
    n2.normalize()
    if n1.dotProduct(n2) > 0.995:
        return 0
    s = n1.crossProduct(n2).dotProduct(t)
    if ce.isOpposedToEdge:
        s = -s
    return 1 if s > 0 else -1


def extent(bodies, axis, sign):
    k = AXIS[axis]
    vals = [arr(b.boundingBox.maxPoint if sign > 0 else b.boundingBox.minPoint)[k] for b in bodies]
    return max(vals) if sign > 0 else min(vals)


def planar_faces(bodies, axis, sign):
    k = AXIS[axis]
    for b in bodies:
        for f in b.faces:
            if f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType:
                continue
            _, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
            if n.asArray()[k] * sign > 0.999:
                yield f


def end_rim(axis, sign):
    """edges of the outer loop of the flat faces that close the part at one end of an axis"""
    def pick(bodies):
        at = extent(bodies, axis, sign)
        out = []
        for f in planar_faces(bodies, axis, sign):
            if abs(arr(f.pointOnFace)[AXIS[axis]] - at) > 0.05:
                continue
            for lp in f.loops:
                if lp.isOuter:
                    out += [e for e in lp.edges if convexity(e) > 0]
        return out
    return pick


def flat(pts, n=16):
    """[[u, v, r?]] -> polygon points, rounded corners as short chords"""
    out = []
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0
        a, c = pts[i - 1], pts[(i + 1) % len(pts)]
        u, v = (a[0] - p[0], a[1] - p[1]), (c[0] - p[0], c[1] - p[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        u, v = (u[0] / lu, u[1] / lu), (v[0] / lv, v[1] / lv)
        th = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
        if r <= 0 or th > math.pi - 1e-6:
            out.append((p[0], p[1]))
            continue
        t = min(r / math.tan(th / 2), lu, lv)
        r = t * math.tan(th / 2)
        bis = (u[0] + v[0], u[1] + v[1])
        d = r / math.sin(th / 2) / math.hypot(*bis)
        c = (p[0] + bis[0] * d, p[1] + bis[1] * d)
        a0 = math.atan2(p[1] + u[1] * t - c[1], p[0] + u[0] * t - c[0])
        a1 = math.atan2(p[1] + v[1] * t - c[1], p[0] + v[0] * t - c[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c[0] + r * math.cos(a0 + da * j / n), c[1] + r * math.sin(a0 + da * j / n)) for j in range(n + 1)]
    return out


def edge_dist(poly, q):
    """distance of q from the outline, negative inside"""
    best, inside = 1e9, False
    for i, b in enumerate(poly):
        a = poly[i - 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy))
        if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < a[0] + (q[1] - a[1]) * dx / dy:
            inside = not inside
    return -best if inside else best


def level_rim(axis, sign, at, keep):
    """convex edges of the flat faces at one coordinate whose midpoint satisfies keep: the outside of a split plane"""
    def pick(bodies):
        out = []
        for f in planar_faces(bodies, axis, sign):
            if abs(arr(f.pointOnFace)[AXIS[axis]] - at) < 0.02:
                out += [e for e in f.edges if keep(arr(midpoint(e))) and convexity(e) > 0]
        return out
    return pick


def outside_plan(points):
    """on or beyond the outer wall, whose plan outline is given as [[x, y, r?]]"""
    poly = flat(points)
    return lambda m: edge_dist(poly, (m[0], m[1])) > -0.1


def flank(y, keep=lambda m: True):
    """convex edges round the flat side faces that lie at |Y| = y and look outwards"""
    def pick(bodies):
        out = []
        for s in (1, -1):
            for f in planar_faces(bodies, "y", s):
                if abs(arr(f.pointOnFace)[1] - s * y) > 0.02:
                    continue
                for lp in f.loops:
                    if lp.isOuter:
                        out += [e for e in lp.edges if convexity(e) > 0 and keep(arr(midpoint(e)))]
        return out
    return pick


def brim(up=0.6, side=0.25):
    """convex edges between a surface that looks up and a wall that stands: the visible rim of a lid"""
    def pick(bodies):
        out = []
        for b in bodies:
            for e in b.edges:
                if e.faces.count != 2 or convexity(e) <= 0:
                    continue
                n = [f.evaluator.getNormalAtPoint(midpoint(e))[1].z for f in e.faces]
                if max(n) > up and abs(min(n, key=abs)) < side:
                    out.append(e)
        return out
    return pick


def on_head(m):
    """depth of a point under the skin of the head barrel (rounded edges included)"""
    r = math.hypot(m[0] - D.PX, m[2] - D.PZ)
    e = 4.5
    a, b = abs(m[1]) - (D.HW - e), r - (D.RB - e)
    return e - math.hypot(a, b) if a > 0 and b > 0 else min(D.HW - abs(m[1]), D.RB - r)


def where(pred):
    """all convex edges whose (midpoint, edge) satisfy pred"""
    def pick(bodies):
        return [e for b in bodies for e in b.edges if pred(arr(midpoint(e)), e) and convexity(e) > 0]
    return pick


class Ctx:
    def __init__(self, builder, L, name, bodies, log):
        self.b, self.c, self.L, self.name, self.log = builder, builder.c, L, name, log
        self.bodies = bodies

    def refresh(self):
        self.bodies = self.b.bodies()

    def _apply(self, kind, edges, size, chain):
        col = adsk.core.ObjectCollection.create()
        for e in edges:
            col.add(e)
        if kind == "fillet":
            ff = self.c.features.filletFeatures
            inp = ff.createInput()
            inp.edgeSetInputs.addConstantRadiusEdgeSet(col, vi(size), chain)
        else:
            ff = self.c.features.chamferFeatures
            inp = ff.createInput2()
            inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(col, vi(size), chain)
        feat = ff.add(inp)
        if feat.healthState == adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState:
            msg = feat.errorOrWarningMessage
            feat.deleteMe()
            raise RuntimeError(msg)

    def round(self, label, pick, size, kind="fillet", chain=True, whole=False):
        """try the whole set, then smaller sizes, then edge by edge; report what did not work.
        whole=True: a visible outline is rounded all round (if need be with a chamfer of 0.7 x the size) or not at all"""
        edges = pick(self.bodies)
        if not edges:
            self.log.append("  %s: %s '%s' FAILED, no edge matched" % (self.name, kind, label))
            return
        points = [midpoint(e) for e in edges]
        for f in (1.0, 0.8, 0.65, 0.5):
            try:
                self._apply(kind, pick(self.bodies), size * f, chain)
                self.refresh()
                self.log.append("  %s: %s '%s' %.2f on %d edges%s" % (self.name, kind, label, size * f, len(points),
                                "" if f == 1 else " (reduced from %.2f)" % size))
                return
            except Exception:
                self.refresh()
        if whole:
            for k2, f, ch in (("fillet", 1.0, True), ("fillet", 0.65, True), ("chamfer", 0.7, False), ("chamfer", 0.7, True), ("chamfer", 0.4, False)):
                try:
                    self._apply(k2, pick(self.bodies), size * f, ch)
                    self.refresh()
                    self.log.append("  %s: %s '%s' %.2f on %d edges (instead of %s %.2f)" % (self.name, k2, label, size * f, len(points), kind, size))
                    return
                except Exception:
                    self.refresh()
            self.log.append("  %s: %s '%s' %.2f FAILED, edges left as they are" % (self.name, kind, label, size))
            return
        done, bad = 0, []
        for p in points:
            for f in (1.0, 0.5, 0.25):
                found = [e for e in pick(self.bodies) if e.pointOnEdge and midpoint(e).distanceTo(p) < 0.02]
                if not found:
                    break
                try:
                    self._apply(kind, found[:1], size * f, False)
                    self.refresh()
                    done += 1
                    break
                except Exception:
                    self.refresh()
                    if f == 0.25:
                        bad.append([round(v, 1) for v in arr(p)])
        self.log.append("  %s: %s '%s' %.2f edge by edge: %d ok, %d FAILED %s" % (self.name, kind, label, size, done, len(bad), bad[:6]))

    def cut(self, label, prims):
        tools = [t for q in prims for t in self.b.prim(q)]
        names = {t.name for t in tools}
        targets = [x for x in self.b.bodies() if x.name not in names]
        self.bodies = self.b.cut(targets, tools, self.log)
        self.log.append("  %s: %s (%d cutters)" % (self.name, label, len(prims)))

    def groove_cut(self, label, quads, y0, y1):
        """all quads [(x, z) x 4] in one sketch, cut through y0..y1 in one feature"""
        sk = self.b.sketch(1, y0)
        for q in quads:
            self.b.outline(sk, 1, y0, [list(p) for p in q])
        sk.isComputeDeferred = False
        profs = adsk.core.ObjectCollection.create()
        for p in sk.profiles:
            profs.add(p)
        ex = self.c.features.extrudeFeatures
        inp = ex.createInput(profs, adsk.fusion.FeatureOperations.CutFeatureOperation)
        sign = 1 if sk.xDirection.crossProduct(sk.yDirection).y > 0 else -1
        inp.setDistanceExtent(False, vi((y1 - y0) * sign))
        inp.participantBodies = list(self.b.bodies())
        ex.add(inp)
        sk.isLightBulbOn = False
        self.refresh()
        self.log.append("  %s: %s (%d grooves)" % (self.name, label, len(quads)))

    def add(self, label, prims):
        new = [t for q in prims for t in self.b.prim(q)]
        names = {t.name for t in new}
        self.bodies = self.b.union([x for x in self.b.bodies() if x.name not in names] + new)
        self.log.append("  %s: %s (%d added)" % (self.name, label, len(prims)))


# ------------------------------------------------------------------ one entry per printed part
# The layout already has the big roundings (rprism). Here: edges that a hand or the eye finds, and first layers.
def chassis(k):
    k.round("floor edge 45 deg", end_rim("z", -1), 0.8, "chamfer", False)


def rear_cover(k):
    # nothing is rounded at the split: cover and chassis read as one surface with a fine groove
    w, r = D.HULL_W, D.HULL_RPLAN
    k.round("groove on the split", level_rim("z", -1, D.SPLIT_Z, outside_plan([[0, -w, r], [120, -w], [120, w], [0, w, r]])), 0.35, "chamfer", False)


def battery_lid(k):
    hb = [(b.boundingBox.minPoint, b.boundingBox.maxPoint) for b in k.bodies]
    x0, x1, w = min(q[0].x for q in hb) / MM, max(q[1].x for q in hb) / MM, max(q[1].y for q in hb) / MM
    pick = brim()                                           # outer rim only, not the pocket of the strip
    k.round("visible rim", lambda bodies: [e for e in pick(bodies) for m in [arr(midpoint(e))] if min(m[0] - x0, x1 - m[0], w - abs(m[1])) < 1.2], 0.25, "chamfer", False, whole=True)


def battery_strip(k):
    k.round("visible rim", brim(), 0.3, "chamfer", False)


def head_split(k):
    """X of the plane between the head halves: the largest flat face across X that is not the face"""
    best = {}
    for s in (1, -1):
        for f in planar_faces(k.bodies, "x", s):
            x = round(arr(f.pointOnFace)[0], 2)
            if x < D.FX - 4:
                best[(x, s)] = best.get((x, s), 0) + f.area
    return max(best, key=best.get)


def head_half(k):
    at, s = head_split(k)
    k.round("split seam at X %.1f" % at, level_rim("x", s, at, lambda m: on_head(m) < 0.15), 0.3, "chamfer", False)


def face_plate(k):
    k.round("face edge", end_rim("x", 1), 0.4, "chamfer", False)


def neck_yoke(k):
    k.round("outer edges of the cheeks", flank(D.CK1), 0.5, chain=False, whole=True)


def disc(k):
    k.round("rim", end_rim("y", 1 if k.name.endswith("left") else -1), 0.3, "chamfer", False)


def deck_bar(k):
    k.round("rim", end_rim("z", 1), 0.25, "chamfer", False)


def wheel(k):
    j = k.L["joints"]["wheels"]
    x, z = j["front_axle"] if "front" in k.name else j["rear_axle"]
    s = 1 if k.name.endswith("left") else -1
    r = max(math.hypot(m[0] - x, m[2] - z) for m in (arr(midpoint(e)) for b in k.bodies for e in b.edges))
    face = extent(k.bodies, "y", s)
    at = lambda m: math.hypot(m[0] - x, m[2] - z)
    k.round("tyre seat edges", where(lambda m, e: at(m) > r - 0.05 and abs(abs(m[1]) - (D.TY0 + D.TY1) / 2) > 4.0), 0.5, "chamfer", False)
    k.round("rim and hub", where(lambda m, e: 2.6 < at(m) < r - 1.0 and abs(m[1] - face) < 0.6), 0.4, chain=False)


def track_walk(k):
    """(length of the outer face of the track, function: distance -> (x, z, angle of the outward normal from +Z towards +X))"""
    j = k.L["joints"]["wheels"]
    (xf, rf), (xr, rr) = j["front_axle"], j["rear_axle"]      # the outer radius is the height of the axle
    a = math.atan2(rf - rr, xf - xr) + math.asin((rf - rr) / math.hypot(xf - xr, rf - rr))       # slope of the upper run
    run = xf - xr                                              # both straight runs touch the same two circles: same length
    legs = [("line", run, (xr - rr * math.sin(a), rr + rr * math.cos(a)), -a), ("arc", rf * (math.pi + a), (xf, rf), rf, -a),
            ("line", run, (xf, 0.0), math.pi), ("arc", rr * (math.pi - a), (xr, rr), rr, math.pi)]

    def at(d):
        for leg in legs:
            if d <= leg[1]:
                break
            d -= leg[1]
        if leg[0] == "line":
            n = leg[3]
            return leg[2][0] + d * math.cos(n), leg[2][1] - d * math.sin(n), n
        n = leg[4] + d / leg[3]
        return leg[2][0] + leg[3] * math.sin(n), leg[2][1] + leg[3] * math.cos(n), n
    return sum(leg[1] for leg in legs), at


def track(k):
    j, t = k.L["joints"]["wheels"], k.L["interfaces"]["track"]["tread"]
    s = 1 if k.name.endswith("left") else -1
    y0, y1 = sorted([s * (j["track_y_abs"][0] - 1), s * (j["track_y_abs"][1] + 1)])
    for side in (1, -1):
        k.round("side edge %+d" % side, end_rim("y", side), 0.4, "chamfer")
    per, at = track_walk(k)
    n = int(round(per / t["lug_pitch"]))
    width, depth = per / n - t["lug_width"], t["lug_height"]
    quads = []
    for i in range(n):
        cx, cz, a = at((i + 0.5) * per / n)
        quads.append([(cx + u * math.cos(a) + w * math.sin(a), cz - u * math.sin(a) + w * math.cos(a))
                      for u, w in ((-width / 2, -depth), (width / 2, -depth), (width / 2 + 0.5, depth), (-width / 2 - 0.5, depth))])
    k.groove_cut("%d lugs %.1f wide, %.1f high, inside the outer radius" % (n, t["lug_width"], depth), quads, y0, y1)


# outer shape, rounded before anything is cut into it: done by the rounded prisms of the layout now
HULL = {}
TABLE = dict(chassis=chassis, rear_cover=rear_cover, battery_lid=battery_lid, battery_strip=battery_strip, head_front=head_half, head_rear=head_half,
             face_plate=face_plate, neck_yoke=neck_yoke, deck_bar=deck_bar)
PREFIX = dict(wheel_=wheel, track_=track, disc_=disc)


def finish(builder, L, name, bodies, log, table=None):
    fn = table.get(name) if table is not None else TABLE.get(name) or next((f for p, f in PREFIX.items() if name.startswith(p)), None)
    if not fn:
        return bodies
    k = Ctx(builder, L, name, bodies, log)
    try:
        fn(k)
    except Exception as e:
        import traceback
        log.append("  %s: finishing FAILED %s" % (name, traceback.format_exc()))
    return builder.bodies()
