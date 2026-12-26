"""Builds the Vio shell in Fusion from layout.json. Runs inside Fusion's Python.

Loader (the whole MCP script):
    def run(_context: str):
        g = {"__file__": r"<W>/cad/src/fusion_lib.py"}
        exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
        g["main"]()                      # new unsaved document
        # g["rebuild_user_document"]()   # clears and rebuilds the user's saved "Vio shell"; does not save it

Every part is built as native features in a small scratch document (Fusion gets slower with each item in the timeline),
written to a local .f3d and imported with its whole history, as one timeline group, into the target document.
Layout coordinates are mm, the Fusion API works in cm (factor MM).
"""
import hashlib, json, math, os, tempfile, time, traceback
import adsk.core, adsk.fusion

SRC = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(SRC)
LAYOUT = os.path.join(CAD, "layout", "layout.json")
DOC_NAME = "Vio shell"
USER_DOC_ID = "urn:adsk.wipprod:dm.lineage:OU8brurdQMWrOd3ZVOxFlg"     # the saved document of the user
LOGFILE = os.path.join(CAD, "export", "build_log.txt")
PART_CACHE = os.path.join(tempfile.gettempdir(), "vio_fusion_parts")
MM = 0.1

P3 = adsk.core.Point3D.create
V3 = adsk.core.Vector3D.create
VI = adsk.core.ValueInput.createByReal
NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation


def pt(p):
    return P3(p[0] * MM, p[1] * MM, p[2] * MM)


def coll(items):
    c = adsk.core.ObjectCollection.create()
    for i in items:
        c.add(i)
    return c


def load_layout(path=None):
    with open(path or LAYOUT) as f:
        return json.load(f)


# ------------------------------------------------------------------ documents
def app():
    return adsk.core.Application.get()


def design_of(doc):
    return adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))


def tagged(doc, tag):
    des = design_of(doc)
    return bool(des and des.rootComponent.attributes.itemByName("vio", tag))


def new_document(tag):
    doc = app().documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = design_of(doc)
    des.designType = adsk.fusion.DesignTypes.ParametricDesignType
    des.rootComponent.attributes.add("vio", tag, "1")
    return doc, des


def get_doc(fresh=False):
    """our own unsaved document, found by an attribute on its root component. fresh=True closes that one (never
    saved, we made it) and starts an empty one. A saved document belongs to the user: it is neither closed nor changed here"""
    for d in [d for d in app().documents if not d.isSaved and tagged(d, "shell")]:
        if not fresh:
            d.activate()
            return d, design_of(d)
        d.close(False)
    return new_document("shell")


def user_document(doc_id=USER_DOC_ID):
    """the open document with this data file id, or None"""
    for d in app().documents:
        if d.isSaved and d.dataFile and d.dataFile.id == doc_id:
            return d, design_of(d)
    return None, None


def clear_design(des):
    """delete everything in a design: occurrences, then whatever is left in the timeline, from the end"""
    root = des.rootComponent
    for o in [root.occurrences.item(i) for i in range(root.occurrences.count)][::-1]:
        o.deleteMe()
    tl = des.timeline
    for _ in range(3):
        for g in [tl.timelineGroups.item(i) for i in range(tl.timelineGroups.count)][::-1]:
            g.deleteMe(False)                         # the group only, its items follow
        for i in range(tl.count - 1, -1, -1):
            if i < tl.count and tl.item(i).entity:
                try:
                    tl.item(i).entity.deleteMe()
                except Exception:
                    pass                              # goes away with the feature it belongs to, or in the next round
        if not tl.count:
            break
    left = dict(timeline=tl.count, occurrences=root.occurrences.count, bodies=root.bRepBodies.count, sketches=root.sketches.count)
    if any(left.values()):
        raise RuntimeError("document is not empty after clearing: %s" % left)


def scratch():
    """small document in which one part at a time is built; closed at the end of the build"""
    for d in app().documents:
        if not d.isSaved and tagged(d, "scratch"):
            return d, design_of(d)
    return new_document("scratch")


def close_scratch():
    for d in [d for d in app().documents if not d.isSaved and tagged(d, "scratch")]:
        d.close(False)


def find_occ(root, name):
    for o in root.occurrences:
        if o.component.attributes.itemByName("vio", "part") and o.component.attributes.itemByName("vio", "part").value == name:
            return o
    return None


def new_component(root, name, matrix=None):
    old = find_occ(root, name)
    if old:
        old.deleteMe()
    occ = root.occurrences.addNewComponent(matrix or adsk.core.Matrix3D.create())
    occ.component.name = name
    occ.component.attributes.add("vio", "part", name)
    return occ


# ------------------------------------------------------------------ primitives -> native features
class Builder:
    def __init__(self, comp):
        self.c = comp
        self.planes = {}
        self.n = 0
        self.shared, self.templates, self.notes = set(), {}, []

    def plane(self, axis, at):
        """construction plane normal to axis at coordinate `at` (mm)"""
        base = {0: self.c.yZConstructionPlane, 1: self.c.xZConstructionPlane, 2: self.c.xYConstructionPlane}[axis]
        if abs(at) < 1e-9:
            return base
        key = (axis, round(at, 5))
        if key not in self.planes:
            inp = self.c.constructionPlanes.createInput()
            sign = base.geometry.normal.asArray()[axis]
            inp.setByOffset(base, VI(at * MM * sign))
            pl = self.c.constructionPlanes.add(inp)
            pl.isLightBulbOn = False
            self.planes[key] = pl
        return self.planes[key]

    def sketch(self, axis, at):
        sk = self.c.sketches.add(self.plane(axis, at))
        sk.isComputeDeferred = True
        return sk

    def s(self, sk, p):
        q = sk.modelToSketchSpace(pt(p))
        return P3(q.x, q.y, 0)

    @staticmethod
    def p3(axis, at, u, v):
        """(u, v) in the other two axes, in xyz order"""
        p = [u, v]
        p.insert(axis, at)
        return p

    def extrude(self, sk, axis, length):
        sk.isComputeDeferred = False
        nz = sk.xDirection.crossProduct(sk.yDirection).asArray()[axis]
        prof = sk.profiles.item(0)
        if sk.profiles.count > 1:                              # an outline that crosses itself: take the real one, not the sliver
            prof = max(sk.profiles, key=lambda q: q.areaProperties().area)
            self.notes.append("  an outline crosses itself near %s: largest of %d areas taken" % ([round(v / MM, 1) for v in prof.areaProperties().centroid.asArray()], sk.profiles.count))
        f = self.c.features.extrudeFeatures.addSimple(prof, VI(length * MM * (1 if nz > 0 else -1)), NEW)
        sk.isLightBulbOn = False
        return self.named(f.bodies.item(0))

    def named(self, b):
        self.n += 1
        b.name = "t%d" % self.n
        return b

    def move(self, body, matrix):
        mf = self.c.features.moveFeatures
        inp = mf.createInput2(coll([body]))
        inp.defineAsFreeMove(matrix)
        mf.add(inp)

    def cylinder(self, p0, p1, r):
        d = [p1[i] - p0[i] for i in range(3)]
        ln = math.sqrt(sum(x * x for x in d))
        ax = [i for i in range(3) if abs(d[i]) > 1e-7]
        if len(ax) == 1:
            a = ax[0]
            start = min(p0[a], p1[a])
            sk = self.sketch(a, start)
            c = list(p0)
            c[a] = start
            sk.sketchCurves.sketchCircles.addByCenterRadius(self.s(sk, c), r * MM)
            return self.extrude(sk, a, ln)
        sk = self.sketch(2, 0)
        sk.sketchCurves.sketchCircles.addByCenterRadius(self.s(sk, (0, 0, 0)), r * MM)
        b = self.extrude(sk, 2, ln)
        u = V3(d[0] / ln, d[1] / ln, d[2] / ln)
        m = adsk.core.Matrix3D.create()
        m.setToRotateTo(V3(0, 0, 1), u)
        m.translation = V3(p0[0] * MM, p0[1] * MM, p0[2] * MM)
        self.move(b, m)
        return b

    def sphere(self, c, r):
        sk = self.sketch(2, c[2])
        a, m, b = (c[0] - r, c[1], c[2]), (c[0], c[1] + r, c[2]), (c[0] + r, c[1], c[2])
        sk.sketchCurves.sketchArcs.addByThreePoints(self.s(sk, a), self.s(sk, m), self.s(sk, b))
        line = sk.sketchCurves.sketchLines.addByTwoPoints(self.s(sk, a), self.s(sk, b))
        sk.isComputeDeferred = False
        rv = self.c.features.revolveFeatures
        inp = rv.createInput(sk.profiles.item(0), line, NEW)
        inp.setAngleExtent(False, VI(2 * math.pi))
        f = rv.add(inp)
        sk.isLightBulbOn = False
        return self.named(f.bodies.item(0))

    def outline(self, sk, axis, at, pts):
        """closed polygon [[u, v, r?]] with true arcs at rounded corners"""
        m = len(pts)
        corners = []                                      # (in, mid|None, out)
        for i, p in enumerate(pts):
            r = p[2] if len(p) > 2 else 0
            if r <= 0:
                corners.append(((p[0], p[1]), None, (p[0], p[1])))
                continue
            a, c = pts[i - 1], pts[(i + 1) % m]
            u = (a[0] - p[0], a[1] - p[1])
            v = (c[0] - p[0], c[1] - p[1])
            lu, lv = math.hypot(*u), math.hypot(*v)
            u = (u[0] / lu, u[1] / lu)
            v = (v[0] / lv, v[1] / lv)
            th = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
            t = min(r / math.tan(th / 2), lu * 0.999, lv * 0.999)
            r = t * math.tan(th / 2)
            bis = (u[0] + v[0], u[1] + v[1])
            lb = math.hypot(*bis)
            d = r / math.sin(th / 2)
            mid = (p[0] + bis[0] / lb * (d - r), p[1] + bis[1] / lb * (d - r))
            corners.append(((p[0] + u[0] * t, p[1] + u[1] * t), mid, (p[0] + v[0] * t, p[1] + v[1] * t)))
        sp = lambda q: self.s(sk, self.p3(axis, at, q[0], q[1]))
        lines, arcs = sk.sketchCurves.sketchLines, sk.sketchCurves.sketchArcs
        first = prev = None                               # sketch points, shared so the loop closes
        for i, (a, mid, b) in enumerate(corners):
            if prev is not None:
                if math.hypot(a[0] - corners[i - 1][2][0], a[1] - corners[i - 1][2][1]) > 1e-3:
                    prev = lines.addByTwoPoints(prev, sp(a)).endSketchPoint
            if mid is not None:
                arc = arcs.addByThreePoints(prev if prev is not None else sp(a), sp(mid), sp(b))
                ends = [arc.startSketchPoint, arc.endSketchPoint]
                target = sp(b)
                ends.sort(key=lambda q: q.geometry.distanceTo(target))
                if first is None:
                    first = ends[1]
                prev = ends[0]
            elif prev is None:
                first = prev = sk.sketchPoints.add(sp(a))
        if prev.geometry.distanceTo(first.geometry) > 1e-4:
            lines.addByTwoPoints(prev, first)

    def rounded_prism(self, q):
        """prism with true arcs, edges of its two end faces rounded with r (layout.rounded_prism does the same)"""
        axis = {"XY": 2, "XZ": 1, "YZ": 0}[q["plane"]]
        u, v = [k for k in range(3) if k != axis]
        a, b = sorted((q["frm"], q["to"]))
        sk = self.sketch(axis, a)
        self.outline(sk, axis, a, q["pts"])
        body = self.extrude(sk, axis, b - a)
        edges = []
        for e in body.edges:
            _, t0, t1 = e.evaluator.getParameterExtents()
            _, m = e.evaluator.getPointAtParameter((t0 + t1) / 2)
            m = [x / MM for x in m.asArray()]
            box = e.boundingBox
            flat = abs(box.minPoint.asArray()[axis] - box.maxPoint.asArray()[axis]) < 1e-5
            if flat and min(abs(m[axis] - a), abs(m[axis] - b)) < 1e-3 and ("only" not in q or any(
                    w[0] <= m[u] <= w[1] and w[2] <= m[v] <= w[3] for w in q["only"])):
                edges.append(e)
        ff = self.c.features.filletFeatures
        inp = ff.createInput()
        inp.edgeSetInputs.addConstantRadiusEdgeSet(coll(edges), VI(q["r"] * MM), False)
        f = ff.add(inp)
        if f.healthState == adsk.fusion.FeatureHealthStates.ErrorFeatureHealthState:
            raise RuntimeError("rim fillet of a rounded prism: " + f.errorOrWarningMessage)
        return body

    def common(self, items):
        """intersection of primitives. A hull that many of them share is built once and kept as a tool"""
        flat = []
        for q in items:
            flat += q["isect"] if "isect" in q and self.key(q) not in self.shared else [q]
        flat.sort(key=lambda q: self.key(q) in self.shared)           # the plain ones first: one of them becomes the result
        if self.key(flat[0]) in self.shared:
            target = self.named(self.c.features.copyPasteBodies.add(self.template(flat[0])).bodies.item(0))
        else:
            target = self.prim(flat[0])[0]
        for q in flat[1:]:
            target = self.meet(target, q)
        return [target]

    def meet(self, target, q):
        """target and primitive q. Where nearly tangent faces meet the kernel gives up: then first with the members of
        an intersection one by one, then with the target moved a hair aside"""
        keep = self.key(q) in self.shared
        tool = self.template(q) if keep else self.prim(q)[0]
        name, here, why = target.name, (0.0, 0.0), ""
        for step in ((0, 0), None, (0.004, 0), (-0.004, 0), (0, 0.004), (0, -0.004), (0.01, 0.01), (-0.01, -0.01), (0.02, 0), (0, 0.02)):
            if step is None:
                if "isect" not in q:
                    continue
                spare = self.named(self.c.features.copyPasteBodies.add(target).bodies.item(0)).name
                try:
                    out = target
                    for o in q["isect"]:
                        out = self.meet(out, o)
                    self.c.features.removeFeatures.add(self.body(spare))
                    self.notes.append("  an intersection was made member by member")
                    return out
                except Exception as e:
                    why = str(e).splitlines()[0]
                    for b in [b for b in self.bodies() if b.name == name]:
                        self.c.features.removeFeatures.add(b)
                    target = self.body(spare)
                    name = spare
                    continue
            if step != here:
                m = adsk.core.Matrix3D.create()
                m.translation = V3((step[0] - here[0]) * MM, 0, (step[1] - here[1]) * MM)
                self.move(target, m)
                here = step
            try:
                self.combine(target, [tool], "intersect", keep=keep)
                if step != (0, 0):
                    self.notes.append("  an intersection needed a shift of X %.3f Z %.3f mm" % step)
                return self.body(name)
            except Exception as e:
                why = str(e).splitlines()[0]
        raise RuntimeError("no common volume with %s: %s" % (json.dumps(q)[:300], why))

    def body(self, name):
        return next(b for b in self.bodies() if b.name == name)

    @staticmethod
    def key(q):
        return json.dumps(q, sort_keys=True)

    def share(self, p):
        """note the hulls (rounded prisms and intersections) that are used more than once inside intersections"""
        count = {}

        def walk(q):
            for o in q.get("isect", []):
                if "isect" in o or "rprism" in o:
                    count[self.key(o)] = count.get(self.key(o), 0) + 1
                walk(o)
        for k in ("add", "sub", "add_after", "sub_after"):
            for q in p.get(k) or []:
                walk(q)
        self.shared = {k for k, n in count.items() if n > 1}

    def template(self, q):
        k = self.key(q)
        if k not in self.templates:
            self.templates[k] = None                                  # its own parts are not taken from itself
            body = self.common(q["isect"]) if "isect" in q else self.prim(q)
            self.templates[k] = body[0]
            body[0].name = "hull%d" % len(self.templates)
        return self.templates[k]

    def drop_templates(self):
        for b in self.templates.values():
            self.c.features.removeFeatures.add(b)
        self.templates, self.shared = {}, set()

    # -------------------------------------------------------------- many primitives, few features
    def flat_outline(self, p):
        """(axis, start, length, points or (centre, radius), 2D box, p) of a primitive that is one straight extrusion, else None"""
        if "box" in p and not ("rot" in p and abs(p["rot"]["deg"] % 360) > 1e-6):
            x0, x1, y0, y1, z0, z1 = p["box"]
            return 2, z0, z1 - z0, [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], (x0, y0, x1, y1), p
        if "prism" in p:
            q = p["prism"]
            a, b = sorted((q["frm"], q["to"]))
            us, vs = [c[0] for c in q["pts"]], [c[1] for c in q["pts"]]
            return {"XY": 2, "XZ": 1, "YZ": 0}[q["plane"]], a, b - a, q["pts"], (min(us), min(vs), max(us), max(vs)), p
        if "cyl" in p:
            p0, p1, r = p["cyl"]
            ax = [i for i in range(3) if abs(p1[i] - p0[i]) > 1e-7]
            if len(ax) == 1:
                a = ax[0]
                u, v = [p0[i] for i in range(3) if i != a]
                return a, min(p0[a], p1[a]), abs(p1[a] - p0[a]), ((u, v), r), (u - r, v - r, u + r, v + r), p
        return None

    def prims(self, items):
        """new bodies of a list of primitives. Straight extrusions share a sketch when their outlines are apart,
        and a feature when start and length are the same too"""
        out, sheets = [], {}
        for p in items:
            o = self.flat_outline(p)
            if o is None:
                out += self.prim(p)
                continue
            axis, start, length, pts, box, _ = o
            for sheet in sheets.setdefault((axis, round(start, 5)), []):
                if all(box[0] > b[4][2] + 0.05 or b[4][0] > box[2] + 0.05 or box[1] > b[4][3] + 0.05 or b[4][1] > box[3] + 0.05 for b in sheet):
                    sheet.append(o)
                    break
            else:
                sheets[(axis, round(start, 5))].append([o])
        for (axis, _), group in sheets.items():
            for sheet in group:
                sk = self.sketch(axis, sheet[0][1])
                for _, start, _, pts, _, _ in sheet:
                    if isinstance(pts, tuple):
                        sk.sketchCurves.sketchCircles.addByCenterRadius(self.s(sk, self.p3(axis, start, *pts[0])), pts[1] * MM)
                    else:
                        self.outline(sk, axis, start, pts)
                sk.isComputeDeferred = False
                if sk.profiles.count != len(sheet):            # one of them crosses itself: each in its own sketch
                    sk.deleteMe()
                    for o in sheet:
                        out += self.prim(o[5])
                    continue
                mids = [self.s(sk, self.p3(axis, o[1], (o[4][0] + o[4][2]) / 2, (o[4][1] + o[4][3]) / 2)) for o in sheet]
                by_len = {}
                for prof in sk.profiles:
                    bb = prof.boundingBox
                    c = P3((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, 0)
                    k = min(range(len(sheet)), key=lambda i: mids[i].distanceTo(c))
                    by_len.setdefault(round(sheet[k][2], 5), []).append(prof)
                sign = 1 if sk.xDirection.crossProduct(sk.yDirection).asArray()[axis] > 0 else -1
                for length, profs in by_len.items():
                    f = self.c.features.extrudeFeatures.addSimple(coll(profs) if len(profs) > 1 else profs[0], VI(length * MM * sign), NEW)
                    out += [self.named(f.bodies.item(i)) for i in range(f.bodies.count)]
                sk.isLightBulbOn = False
        return out

    def loft(self, profiles):
        lf = self.c.features.loftFeatures
        inp = lf.createInput(NEW)
        for sk in profiles:
            sk.isComputeDeferred = False
            inp.loftSections.add(sk.profiles.item(0))
        inp.isSolid = True
        f = lf.add(inp)
        for sk in profiles:
            sk.isLightBulbOn = False
        return self.named(f.bodies.item(0))

    def prim(self, p):
        """-> list of new bodies"""
        if "box" in p:
            x0, x1, y0, y1, z0, z1 = p["box"]
            sk = self.sketch(2, z0)
            self.outline(sk, 2, z0, [[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
            b = self.extrude(sk, 2, z1 - z0)
            if "rot" in p and abs(p["rot"]["deg"] % 360) > 1e-6:
                r = p["rot"]
                m = adsk.core.Matrix3D.create()
                m.setToRotation(math.radians(r["deg"]), V3(*[1.0 if r["axis"] == a else 0.0 for a in "xyz"]), pt(r["about"]))
                self.move(b, m)
            return [b]
        if "cyl" in p:
            return [self.cylinder(*p["cyl"])]
        if "cone" in p:
            p0, p1, r0, r1 = p["cone"]
            a = [i for i in range(3) if abs(p1[i] - p0[i]) > 1e-7]
            if len(a) != 1:
                raise ValueError("cone must be axis aligned")
            sks = []
            for q, r in ((p0, r0), (p1, r1)):
                sk = self.sketch(a[0], q[a[0]])
                sk.sketchCurves.sketchCircles.addByCenterRadius(self.s(sk, q), r * MM)
                sks.append(sk)
            return [self.loft(sks)]
        if "path" in p:
            pts, r = p["path"]
            out = [self.cylinder(pts[i], pts[i + 1], r) for i in range(len(pts) - 1)]
            out += [self.sphere(q, r) for q in pts[1:-1]]
            return out
        if "prism" in p:
            q = p["prism"]
            axis = {"XY": 2, "XZ": 1, "YZ": 0}[q["plane"]]
            a, b = sorted((q["frm"], q["to"]))
            sk = self.sketch(axis, a)
            self.outline(sk, axis, a, q["pts"])
            return [self.extrude(sk, axis, b - a)]
        if "rprism" in p:
            return [self.rounded_prism(p["rprism"])]
        if "isect" in p:
            return self.common(p["isect"])
        if "pyramid" in p:
            q = p["pyramid"]
            a, L = q["apex"], q["length"]
            sks = []
            for dist in (0.2, L):
                hw = dist * math.tan(math.radians(q["half_h"])) + 0.05
                sk = self.sketch(0, a[0] + dist)
                pts = []
                for sy, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                    ang = math.radians(q["pitch"] + sz * q["half_v"])
                    pts.append([a[1] + sy * hw, a[2] + dist * math.tan(ang) + sz * 0.05])
                self.outline(sk, 0, a[0] + dist, pts)
                sks.append(sk)
            return [self.loft(sks)]
        raise ValueError("unknown primitive %s" % list(p))

    def combine(self, target, tools, op, keep=False):
        ops = dict(join=adsk.fusion.FeatureOperations.JoinFeatureOperation,
                   cut=adsk.fusion.FeatureOperations.CutFeatureOperation,
                   intersect=adsk.fusion.FeatureOperations.IntersectFeatureOperation)
        cf = self.c.features.combineFeatures
        inp = cf.createInput(target, coll(tools))
        inp.operation = ops[op]
        inp.isKeepToolBodies = keep
        return cf.add(inp)

    def bodies(self):
        return [self.c.bRepBodies.item(i) for i in range(self.c.bRepBodies.count)]

    def union(self, bodies):
        """join a list of bodies; disjoint groups stay separate"""
        todo = sorted(bodies, key=lambda b: -b.volume)
        out = []
        while todo:
            group = [todo.pop(0)]
            box = bbox(group[0])
            grew = True
            while grew:
                grew = False
                for b in list(todo):
                    if overlap(box, bbox(b)):
                        group.append(b)
                        todo.remove(b)
                        box = merge(box, bbox(b))
                        grew = True
            name = group[0].name
            if len(group) > 1:
                before = [b.name for b in self.bodies()]
                self.combine(group[0], group[1:], "join")
                gone = {b.name for b in group[1:]}
                # a join of bodies that only share a bounding box leaves extra lumps: keep them all
                out += [b for b in self.bodies() if b.name == name or b.name not in before and b.name not in gone]
            else:
                out.append(group[0])
        return out

    def cut(self, targets, tools, log):
        if not tools:
            return targets
        out, left = [], list(tools)
        for target in targets:
            name = target.name
            box = bbox(target)
            hits = [t for t in left if overlap(box, bbox(t))]
            others = {b.name for b in self.bodies() if b.name != name}
            if hits:
                keep = len(targets) > 1                       # with one target the feature may use the tools up
                names = {t.name for t in hits}
                try:
                    self.combine(target, hits, "cut", keep=keep)
                    if not keep:
                        left = [t for t in left if t not in hits]
                        others -= names
                except Exception as e:
                    log.append("batch cut failed, cutting one by one: %s" % str(e).splitlines()[0])
                    for t in hits:
                        for b in [b for b in self.bodies() if b.name not in others]:
                            if overlap(bbox(b), bbox(t)):
                                try:
                                    self.combine(b, [t], "cut", keep=True)
                                except Exception as e2:
                                    log.append("CUT FAILED %s: %s" % (bbox(t), str(e2).splitlines()[0]))
            out += [b for b in self.bodies() if b.name not in others]
        if left:
            alive = {b.name for b in self.bodies()}
            for t in left:
                if t.isValid and t.name in alive:
                    self.c.features.removeFeatures.add(t)
        return out

    def part(self, p, log, hull=None):
        """hull(bodies) -> bodies: rounds the outer shape while it is still a plain solid"""
        self.share(p)
        adds = self.prims(p["add"])
        cur = self.union(adds)
        if hull and not self.templates:                           # (it works on every body of the component)
            cur = hull(cur)
        for i, b in enumerate(cur):
            b.name = "r%d" % i
        cur = self.cut(cur, self.prims(p.get("sub") or []), log)
        if p.get("add_after"):
            new = self.prims(p["add_after"])
            cur = self.union(cur + new)
        for i, b in enumerate(cur):
            b.name = "r%d" % (100 + i)
        cur = self.cut(cur, self.prims(p.get("sub_after") or []), log)
        self.drop_templates()
        log += self.notes
        return cur


def bbox(b):
    bb = b.boundingBox
    a, c = bb.minPoint, bb.maxPoint
    return (a.x / MM, a.y / MM, a.z / MM, c.x / MM, c.y / MM, c.z / MM)


def overlap(a, b, tol=1e-4):
    return all(a[i] <= b[i + 3] + tol and b[i] <= a[i + 3] + tol for i in range(3))


def merge(a, b):
    return tuple(min(a[i], b[i]) for i in range(3)) + tuple(max(a[i], b[i]) for i in range(3, 6))


# ------------------------------------------------------------------ appearance
def paint(design, body_or_comp, rgb):
    name = "vio_%02x%02x%02x" % tuple(rgb)
    ap = design.appearances.itemByName(name)
    if not ap:
        lib = adsk.core.Application.get().materialLibraries.itemByName("Fusion Appearance Library")
        base = lib.appearances.itemByName("Plastic - Matte (Yellow)")
        ap = design.appearances.addByCopy(base, name)
        for prop in ap.appearanceProperties:
            cp = adsk.core.ColorProperty.cast(prop)
            if cp and cp.value:
                cp.value = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255)
    body_or_comp.appearance = ap


def printed_parts(L):
    return [p for p in L["parts"] if p["kind"] == "printed" or p["name"].startswith("track_")]


# ------------------------------------------------------------------ build
def load_module(fname):
    path = os.path.join(SRC, fname)
    g = {"__file__": path, "__name__": fname[:-3]}
    with open(path) as f:
        exec(compile(f.read(), path, "exec"), g)
    import types
    return types.SimpleNamespace(**g)


def color_of(name, fallback=None):
    return load_module("colors.py").color_of(name, fallback)


def build_part(des, L, p, name, log, finish=True):
    """one part as native features in a new component of des"""
    occ = new_component(des.rootComponent, name)
    b = Builder(occ.component)
    if finish:
        fin = load_module("finishing.py")
        bodies = b.part(p, log, lambda cur: fin.finish(b, L, name, cur, log, fin.HULL))
        bodies = fin.finish(b, L, name, bodies, log)
    else:
        bodies = b.part(p, log)
    bodies = sorted(bodies, key=lambda x: -x.volume)
    for i, body in enumerate(bodies):
        body.name = name if i == 0 else "%s_extra%d" % (name, i)
    if finish:
        log.append("%s: %d body(ies), volume %.1f mm3, %d timeline items%s" % (name, len(bodies), sum(x.volume for x in bodies) * 1000, des.timeline.count,
                   "" if len(bodies) == 1 else " <-- NOT ONE BODY %s" % [round(x.volume * 1000, 2) for x in bodies]))
    return occ


def part_file(L, p, name, finish):
    """cache name: changes with the geometry of the part and with everything the finishing can see"""
    text = json.dumps([{k: p.get(k) for k in ("add", "sub", "add_after", "sub_after")}, name, finish])
    if finish:
        text += json.dumps([L["joints"]["wheels"], L["interfaces"].get("track")])
        text += "".join(open(f).read() for f in (os.path.join(SRC, "finishing.py"), os.path.join(CAD, "layout", "datums.py")))
    text += open(os.path.join(SRC, "fusion_lib.py")).read()
    return os.path.join(PART_CACHE, "%s_%s.f3d" % (name, hashlib.sha1(text.encode()).hexdigest()[:12]))


def make_part(L, p, name, log, finish=True, use_cache=True):
    """build in the scratch document -> path of the .f3d"""
    os.makedirs(PART_CACHE, exist_ok=True)
    f = part_file(L, p, name, finish)
    if use_cache and os.path.exists(f):
        note = f[:-4] + ".txt"
        log += (open(note).read().splitlines() if os.path.exists(note) else []) + ["  %s: from the part cache" % name]
        return f
    doc, des = scratch()
    doc.activate()
    clear_design(des)
    mark = len(log)
    occ = build_part(des, L, p, name, log, finish)
    em = des.exportManager
    if not em.execute(em.createFusionArchiveExportOptions(f, occ.component)):
        raise RuntimeError("no archive written for " + name)
    with open(f[:-4] + ".txt", "w") as t:
        t.write("\n".join(log[mark:]))
    return f


def insert(des, f, name, rgb=None):
    """import a part with its history; replaces an occurrence of the same part"""
    old = find_occ(des.rootComponent, name)
    if old:
        old.deleteMe()
    im = app().importManager
    im.importToTarget(im.createFusionArchiveImportOptions(f), des.rootComponent)
    occ = find_occ(des.rootComponent, name)
    if not occ:
        raise RuntimeError("%s did not arrive in the document" % name)
    occ.component.name = name
    if rgb:
        for body in occ.component.bRepBodies:
            paint(des, body, rgb)
    return occ


def insert_board(des, L, log):
    """board STEP: X = x + 13, Y = -y - 19.5, Z = 34.6 - z (turned 180 deg about X)"""
    root = des.rootComponent
    step = os.path.normpath(os.path.join(CAD, "layout", L["board"]["file"]))
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(pt((L["board"]["x_offset"], L["board"]["y_offset"], L["board"]["z_upper_face"])), V3(1, 0, 0), V3(0, -1, 0), V3(0, 0, -1))
    occ = new_component(root, "ref_main_board", m)
    app().importManager.importToTarget(app().importManager.createSTEPImportOptions(step), occ.component)
    bb = occ.boundingBox
    log.append("board reference at X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f" % tuple(
        v / MM for v in (bb.minPoint.x, bb.maxPoint.x, bb.minPoint.y, bb.maxPoint.y, bb.minPoint.z, bb.maxPoint.z)))


def build_into(doc, des, L, parts=None, refs=True, use_cache=True):
    """all printed parts (or those named) and the bought parts into one design. Never saves"""
    t0, log = time.time(), []
    os.makedirs(os.path.dirname(LOGFILE), exist_ok=True)
    with open(LOGFILE, "a" if parts else "w") as f:
        f.write("== build %s into %r\n" % (time.strftime("%H:%M:%S"), doc.name))

    def flush():
        print("\n".join(log))
        with open(LOGFILE, "a") as f:
            f.write("\n".join(log) + "\n")
        log.clear()
    table = {p["name"]: p for p in L["parts"]}
    todo = [(n, table[n], True, n) for n in (parts or [p["name"] for p in printed_parts(L)])]
    if refs:
        todo += [("ref_" + p["name"], p, False, p["name"]) for p in L["parts"] if p["kind"] == "bought" and not p["name"].startswith("track_")]
    try:
        for name, p, finish, plain in todo:
            t = time.time()
            try:
                f = make_part(L, p, name, log, finish, use_cache)
                doc.activate()
                insert(des, f, name, color_of(plain, p.get("color")))
            except Exception:
                log.append("BUILD FAILED %s:\n%s" % (name, traceback.format_exc()))
            if finish or time.time() - t > 10:
                log.append("  (%s %.1f s)" % (name, time.time() - t))
            flush()
        doc.activate()
        if refs:
            insert_board(des, L, log)
    except Exception:
        log.append("BUILD FAILED:\n%s" % traceback.format_exc())
    finally:
        close_scratch()
        doc.activate()
        log.append("== done in %.0f s, %d components, document %r not saved" % (time.time() - t0, des.rootComponent.occurrences.count, doc.name))
        flush()


def main(parts=None, refs=True, layout=None, use_cache=True):
    """build into our own unsaved document. parts: list of printed part names (None = all, in a new document)"""
    L = load_layout(layout)
    doc, des = get_doc(fresh=parts is None)
    build_into(doc, des, L, parts, refs, use_cache)


def rebuild_user_document(layout=None, parts=None, refs=True, use_cache=True, even_if_modified=False):
    """clear the user's saved document "Vio shell" and build the new design into it, or replace only `parts`.
    The document must be open. It is NOT saved: closing it without saving brings the old design back.
    Unsaved work of the user in it stops the rebuild, unless even_if_modified (for a second run of our own)"""
    doc, des = user_document()
    if not doc:
        raise RuntimeError("the document %s is not open" % USER_DOC_ID)
    if doc.isModified and not even_if_modified:
        raise RuntimeError("the document has unsaved changes: ask, or pass even_if_modified=True if they are ours")
    L = load_layout(layout)
    doc.activate()
    if des.designType != adsk.fusion.DesignTypes.ParametricDesignType:
        raise RuntimeError("the document is not parametric")
    if parts is None:
        clear_design(des)
    if not des.rootComponent.attributes.itemByName("vio", "shell"):
        des.rootComponent.attributes.add("vio", "shell", "1")
    build_into(doc, des, L, parts, refs, use_cache)
