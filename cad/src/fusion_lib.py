"""Builds the Vio shell in Fusion from layout.json. Runs inside Fusion's Python.

Loader (the whole MCP script):
    def run(_context: str):
        exec(open(r"<W>/cad/src/fusion_lib.py").read(), g := {"__file__": r"<W>/cad/src/fusion_lib.py"}); g["main"](parts=None)

Layout coordinates are mm, the Fusion API works in cm (factor MM).
"""
import json, math, os, time, traceback
import adsk.core, adsk.fusion

SRC = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(SRC)
LAYOUT = os.path.join(CAD, "layout", "layout.json")
DOC_NAME = "Vio shell"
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


# ------------------------------------------------------------------ document
def get_doc(fresh=False):
    """our own document only, found by an attribute on its root component.
    fresh=True closes that one (never saved, we made it) and starts an empty timeline.
    A tagged document that somebody has saved is theirs: it is neither closed nor changed."""
    app = adsk.core.Application.get()
    for d in app.documents:
        if d.isSaved:
            continue
        des = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType"))
        if des and des.rootComponent.attributes.itemByName("vio", "shell"):
            if fresh:
                d.close(False)
                break
            d.activate()
            return d, adsk.fusion.Design.cast(app.activeProduct)
    d = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(app.activeProduct)
    des.designType = adsk.fusion.DesignTypes.ParametricDesignType
    des.rootComponent.attributes.add("vio", "shell", "1")
    try:
        d.name = DOC_NAME
    except Exception as e:
        print("note: document name cannot be set before saving:", e)
    return d, des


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
        if "isect" in p:
            cur = self.union(self.prim(p["isect"][0]))
            for q in p["isect"][1:]:
                other = self.union(self.prim(q))
                self.combine(cur[0], other, "intersect")
            return cur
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
        out = []
        for target in targets:
            name = target.name
            hits = [t for t in tools if overlap(bbox(target), bbox(t))]
            others = {b.name for b in self.bodies() if b.name != name}
            if hits:
                try:
                    self.combine(target, hits, "cut", keep=True)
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
        for t in tools:
            self.c.features.removeFeatures.add(t)
        return out

    def part(self, p, log, hull=None):
        """hull(bodies) -> bodies: rounds the outer shape while it is still a plain solid"""
        adds = [b for q in p["add"] for b in self.prim(q)]
        cur = self.union(adds)
        if hull:
            cur = hull(cur)
        for i, b in enumerate(cur):
            b.name = "r%d" % i
        cur = self.cut(cur, [b for q in p.get("sub", []) for b in self.prim(q)], log)
        if p.get("add_after"):
            new = [b for q in p["add_after"] for b in self.prim(q)]
            cur = self.union(cur + new)
        for i, b in enumerate(cur):
            b.name = "r%d" % (100 + i)
        cur = self.cut(cur, [b for q in p.get("sub_after", []) for b in self.prim(q)], log)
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


COLORS = dict(chassis=(58, 62, 70), rear_cover=(68, 72, 82), head_front=(68, 72, 82), head_rear=(68, 72, 82),
              servo_hood=(68, 72, 82), j12_door=(58, 62, 70), neck_deck=(58, 62, 70), neck_yoke=(58, 62, 70), face_plate=(12, 12, 16), lift_fork=(205, 208, 214),
              ear_cap_left=(214, 170, 70), ear_cap_right=(214, 170, 70), track_left=(28, 28, 30), track_right=(28, 28, 30))


def printed_parts(L):
    return [p for p in L["parts"] if p["kind"] == "printed" or p["name"].startswith("track_")]


# ------------------------------------------------------------------ build
def build_printed(des, L, name, log):
    import types
    p = next(q for q in L["parts"] if q["name"] == name)
    if p["kind"] != "printed":                              # tracks are listed as bought dummies; we print them
        p = dict(p)
    occ = new_component(des.rootComponent, name)
    comp = occ.component
    b = Builder(comp)
    fin = load_module("finishing.py")
    bodies = b.part(p, log, lambda cur: fin.finish(b, L, name, cur, log, fin.HULL))
    bodies = fin.finish(b, L, name, bodies, log)
    bodies = sorted(bodies, key=lambda x: -x.volume)
    for i, body in enumerate(bodies):
        body.name = name if i == 0 else "%s_extra%d" % (name, i)
        paint(des, body, COLORS.get(name, (120, 122, 130)))
    log.append("%s: %d body(ies), volume %.1f mm3%s" % (name, len(bodies), sum(x.volume for x in bodies) * 1000,
               "" if len(bodies) == 1 else " <-- NOT ONE BODY %s" % [round(x.volume * 1000, 2) for x in bodies]))
    return occ


def load_module(fname):
    path = os.path.join(SRC, fname)
    g = {"__file__": path, "__name__": fname[:-3]}
    with open(path) as f:
        exec(compile(f.read(), path, "exec"), g)
    import types
    return types.SimpleNamespace(**g)


def build_refs(des, L, log):
    app = adsk.core.Application.get()
    root = des.rootComponent
    # board STEP: X = x + 13, Y = -y - 19.5, Z = 34.6 - z (turned 180 deg about X)
    step = os.path.normpath(os.path.join(CAD, "layout", L["board"]["file"]))
    if not find_occ(root, "ref_main_board"):
        m = adsk.core.Matrix3D.create()
        m.setWithCoordinateSystem(pt((L["board"]["x_offset"], L["board"]["y_offset"], L["board"]["z_upper_face"])),
                                  V3(1, 0, 0), V3(0, -1, 0), V3(0, 0, -1))
        occ = new_component(root, "ref_main_board", m)
        app.importManager.importToTarget(app.importManager.createSTEPImportOptions(step), occ.component)
        bb = occ.boundingBox
        log.append("board reference at X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f" % tuple(
            v / MM for v in (bb.minPoint.x, bb.maxPoint.x, bb.minPoint.y, bb.maxPoint.y, bb.minPoint.z, bb.maxPoint.z)))
    for p in L["parts"]:
        if p["kind"] != "bought" or p["name"].startswith("track_"):
            continue
        name = "ref_" + p["name"]
        occ = new_component(root, name)
        b = Builder(occ.component)
        bodies = b.part(p, log)
        for body in bodies:
            body.name = name
            paint(des, body, p.get("color") or [120, 120, 200])


def main(parts=None, refs=True, layout=None):
    """parts: list of printed part names (None = all)"""
    t0 = time.time()
    L = load_layout(layout)
    doc, des = get_doc(fresh=parts is None)
    log = []
    os.makedirs(os.path.join(CAD, "export"), exist_ok=True)
    logfile = os.path.join(CAD, "export", "build_log.txt")
    open(logfile, "a" if parts else "w").write("== build %s\n" % time.strftime("%H:%M:%S"))

    def flush():
        text = "\n".join(log)
        print(text)
        with open(logfile, "a") as f:
            f.write(text + "\n")
        log.clear()
    # large shells first: every feature recomputes slower as the timeline grows
    first = ["chassis", "rear_cover", "head_rear", "head_front"]
    names = sorted((p["name"] for p in printed_parts(L)), key=lambda n: first.index(n) if n in first else len(first)) if parts is None else parts
    for n in names:
        t = time.time()
        try:
            build_printed(des, L, n, log)
        except Exception:
            log.append("BUILD FAILED %s:\n%s" % (n, traceback.format_exc()))
        log.append("  (%.1f s)" % (time.time() - t))
        flush()
    if refs:
        build_refs(des, L, log)
        flush()
    with open(logfile, "a") as f:
        f.write("== done in %.0f s\n" % (time.time() - t0))
    print("total %.1f s, document %r" % (time.time() - t0, doc.name))
