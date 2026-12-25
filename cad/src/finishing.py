"""Finishing of each printed part. Runs inside Fusion (loaded by fusion_lib.py).
Edges are picked by geometry (faces, direction, position, convexity), never by index.
Every feature that fails is logged with the word FAILED."""
import math
import adsk.core, adsk.fusion

MM = 0.1
AXIS = dict(x=0, y=1, z=2)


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


def side_ledge(axis_sign_z, min_abs_y):
    """outermost lengthwise edge of the flat faces (normal +-Z) of protrusions beyond min_abs_y"""
    def pick(bodies):
        out = []
        for f in planar_faces(bodies, "z", axis_sign_z):
            bb = f.boundingBox
            ymax = max(abs(bb.minPoint.y), abs(bb.maxPoint.y)) / MM
            if ymax < min_abs_y:
                continue
            for e in f.edges:
                a, b = arr(e.startVertex.geometry), arr(e.endVertex.geometry)
                if abs(abs(a[1]) - ymax) < 0.05 and abs(abs(b[1]) - ymax) < 0.05 and abs(a[0] - b[0]) > 0.5 and convexity(e) > 0:
                    out.append(e)
        return out
    return pick


def where(pred):
    """all convex edges whose (midpoint, edge) satisfy pred"""
    def pick(bodies):
        return [e for b in bodies for e in b.edges if pred(arr(midpoint(e)), e) and convexity(e) > 0]
    return pick


def straight_along(e, axis, min_len=3.0):
    if e.geometry.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
        return False
    a, b = arr(e.startVertex.geometry), arr(e.endVertex.geometry)
    d = [abs(b[i] - a[i]) for i in range(3)]
    return d[AXIS[axis]] > min_len and d[AXIS[axis]] > 0.99 * math.sqrt(sum(x * x for x in d))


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

    def round(self, label, pick, size, kind="fillet", chain=True):
        """try the whole set, then smaller sizes, then edge by edge; report what did not work"""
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
def rear_bottom_wall(k, need=1.2):
    """the cavity floor meets the rear wall on the 45 degree bottom slope: keep `need` mm of wall there"""
    p0, p1 = k.L["interfaces"]["hull"]["body_side_profile_XZ_r"][:2]
    sub = next(p for p in k.L["parts"] if p["name"] == "chassis")["sub"][0]["isect"]
    xi, zi = sub[0]["prism"]["pts"][0][:2]                       # rear floor corner of the cavity
    half = max(abs(q[0]) for q in sub[1]["prism"]["pts"][:1])
    if abs((p1[0] - p0[0]) + (p1[1] - p0[1])) > 1e-6:
        return
    d = (xi + zi - p0[0] - p0[1]) / math.sqrt(2)
    if d >= need:
        return
    a, s = 1.0, (need - d) / math.sqrt(2)
    quad = [[xi - a, zi + a], [xi + a, zi - a], [xi + a + s, zi - a + s], [xi - a + s, zi + a + s]]
    k.add("rear floor corner filled to %.1f wall (was %.2f)" % (need, d),
          [dict(prism=dict(plane="XZ", pts=quad, frm=-half, to=half))])


def chassis(k):
    rear_bottom_wall(k)
    k.round("floor edge 45 deg", end_rim("z", -1), 1.2, "chamfer", False)    # no tangent chain: it climbs the rounded chin
    k.round("front face", end_rim("x", 1), 0.6)    # also thickens the chin beside the cliff pockets
    k.round("rear face", end_rim("x", -1), 1.6)
    k.round("under the shoulders 45 deg", side_ledge(-1, 26.5), 1.6, "chamfer", False)


def rear_cover(k):
    k.round("seam on the chassis", end_rim("z", -1), 0.4, "chamfer", False)
    k.round("back edge", end_rim("x", -1), 2.6)
    k.round("shoulder tops", side_ledge(1, 26.5), 0.5, "fillet", False)


def head_front(k):
    k.round("face rim", end_rim("x", 1), 1.8)
    k.round("split seam", end_rim("x", -1), 0.4, "chamfer")


def head_rear(k):
    k.round("back of the head", end_rim("x", -1), 3.2)
    k.round("split seam", end_rim("x", 1), 0.4, "chamfer")


def face_plate(k):
    k.round("face edge", end_rim("x", 1), 0.6, "chamfer", False)


def lift_fork(k):
    ax = k.L["joints"]["lift"]["axis_point"]
    far = lambda e: math.hypot(arr(midpoint(e))[0] - ax[0], arr(midpoint(e))[2] - ax[2]) > 6.0
    k.round("arm edges", where(lambda m, e: straight_along(e, "x", 8.0) and far(e)), 1.2)


def wheel(k):
    name, j = k.name, k.L["joints"]["wheels"]
    x, z = j["front_axle"] if "front" in name else j["rear_axle"]
    s = 1 if name.endswith("left") else -1
    y0, y1 = j["track_y_abs"]
    cyl = lambda a, b, r: dict(cyl=[[x, s * a, z], [x, s * b, z], r])
    face = extent(k.bodies, "y", s) * s
    ring = []
    for q in (cyl(face - 1.4, face + 1, 9.6),):
        ring.append(q)
    k.round("tyre seat edges", where(lambda m, e: math.hypot(m[0] - x, m[2] - z) > 11.5), 0.6, "chamfer", False)
    groove = k.b.prim(ring[0])[0]
    hub = k.b.prim(cyl(face - 2.0, face + 1.5, 5.0))[0]
    k.b.combine(groove, [hub], "cut")
    targets = [b for b in k.b.bodies() if b.name != groove.name]
    k.bodies = k.b.cut(targets, [groove], k.log)
    k.log.append("  %s: hub ring recess 1.4 deep on the outer face" % name)
    if "d_bore" not in j and name.split("wheel_")[1] in j["driven"]:    # else the layout already has the D
        # D flat in the round bore, 1.05 above the axis (3 mm N20 shaft, flat to be checked with calipers)
        k.add("D flat in the motor bore", [dict(box=[x - 1.2, x + 1.2] + sorted([s * (y0 + 0.0), s * 31.4]) + [z + 1.05, z + 1.75])])


def track(k):
    j = k.L["joints"]["wheels"]
    (xf, z), (xr, _), R = j["front_axle"], j["rear_axle"], j["tread_radius"]
    s = 1 if k.name.endswith("left") else -1
    y0, y1 = sorted([s * (j["track_y_abs"][0] - 1), s * (j["track_y_abs"][1] + 1)])
    for side in (1, -1):
        k.round("side edge %+d" % side, end_rim("y", side), 0.5, "chamfer")
    span, depth, width = xf - xr, 0.8, 1.6
    per = 2 * span + 2 * math.pi * R
    n = int(per / 4.2)
    quads = []
    for i in range(n):
        d = (i + 0.5) * per / n
        if d < span:
            cx, cz, a = xr + d, z + R, 0.0
        elif d < span + math.pi * R:
            a = (d - span) / R
            cx, cz = xf + R * math.sin(a), z + R * math.cos(a)
        elif d < 2 * span + math.pi * R:
            cx, cz, a = xf - (d - span - math.pi * R), z - R, math.pi
        else:
            a = math.pi + (d - 2 * span - math.pi * R) / R
            cx, cz = xr + R * math.sin(a), z + R * math.cos(a)
        quads.append([(cx + u * math.cos(a) + w * math.sin(a), cz - u * math.sin(a) + w * math.cos(a))
                      for u, w in ((-width / 2, -depth), (width / 2, -depth), (width / 2, depth), (-width / 2, depth))])
    k.groove_cut("tread grooves %.1f wide, %.1f deep" % (width, depth), quads, y0, y1)


def ear_cap(k):
    s = 1 if k.name.endswith("left") else -1
    k.round("rim", end_rim("y", s), 0.25, "chamfer")


TABLE = dict(chassis=chassis, rear_cover=rear_cover, head_front=head_front, head_rear=head_rear, face_plate=face_plate,
             lift_fork=lift_fork)
PREFIX = dict(wheel_=wheel, track_=track, ear_cap=ear_cap)


def finish(builder, L, name, bodies, log):
    fn = TABLE.get(name) or next((f for p, f in PREFIX.items() if name.startswith(p)), None)
    if not fn:
        return bodies
    k = Ctx(builder, L, name, bodies, log)
    try:
        fn(k)
    except Exception as e:
        import traceback
        log.append("  %s: finishing FAILED %s" % (name, traceback.format_exc()))
    return builder.bodies()
