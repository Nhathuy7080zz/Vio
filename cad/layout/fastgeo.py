"""Fast geometry for the checks. Nothing here decides anything; it only measures.

- solids are built once and kept with their meshes in a cache folder (temp), keyed by the text of the part and of layout.py
- a pose is a placement, never a copy
- a distance is exact: the mesh (0.03 off at most) only picks the faces that can be the nearest ones
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import functools, hashlib, inspect, json, math, pathlib, tempfile, uuid
import numpy as np
from build123d import Compound, Shape, import_step
from nanocct.BinTools import BinTools
from nanocct.BRep import BRep_Builder
from nanocct.BRepAlgoAPI import BRepAlgoAPI_Common
from nanocct.BRepBndLib import BRepBndLib
from nanocct.BRepClass3d import BRepClass3d_SolidClassifier
from nanocct.BRepExtrema import BRepExtrema_DistShapeShape, BRepExtrema_ShapeProximity
from nanocct.BRepGProp import BRepGProp
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.Bnd import Bnd_Box
from nanocct.GProp import GProp_GProps
from nanocct.StlAPI import StlAPI_Writer
from nanocct.TopAbs import TopAbs_FACE, TopAbs_IN, TopAbs_SOLID, TopAbs_VERTEX
from nanocct.TopExp import TopExp_Explorer
from nanocct.TopLoc import TopLoc_Location
from nanocct.TopoDS import TopoDS_Compound, TopoDS_Shape, Face as as_face, Vertex as as_vertex
from nanocct.BRep import BRep_Tool
from nanocct.gp import gp_Trsf
import layout as G

DEFL, ANG = 0.03, 0.2                   # mesh: largest distance to the true surface, mm; angle, rad
CACHE = pathlib.Path(tempfile.gettempdir()) / "vio_layout_cache"
EXPORT = pathlib.Path(os.environ.get("VIO_EXPORT_DIR") or pathlib.Path(__file__).resolve().parent.parent / "export" / "step")


def load(path=None):
    path = path or os.environ.get("VIO_LAYOUT")
    return json.loads(pathlib.Path(path).read_text()) if path else G.load()

# ---------------------------------------------------------------- cache
@functools.lru_cache(maxsize=1)
def _code():
    """building code only: a change of the kinematics in layout.py must not throw the solids away"""
    names = ("V", "poly_face", "round_poly", "cylinder", "fuse", "rounded_prism", "prim", "as_shape", "solids_of", "cut", "build_part", "screw_shape")
    return "".join(inspect.getsource(getattr(G, n)) for n in names)

def _mesh(raw):
    BRepMesh_IncrementalMesh(raw, DEFL, False, ANG, False)
    return raw

def ready(raw):
    """a shape without a mesh would count as far away from everything: give it one"""
    e = TopExp_Explorer(raw, TopAbs_FACE)
    if e.More() and BRep_Tool.Triangulation_s(as_face(e.Current()), TopLoc_Location()) is None: _mesh(raw)
    return raw

def triangles(raw):
    """(n, 3, 3) outward oriented triangles of a meshed shape"""
    f = os.path.join(tempfile.gettempdir(), f"vio_{uuid.uuid4().hex}.stl")
    w = StlAPI_Writer(); w.SetASCIIMode(False)
    try:
        w.Write(raw, f)
        data = open(f, "rb").read()
    finally:
        if os.path.exists(f): os.remove(f)
    n = int(np.frombuffer(data, "<u4", 1, 80)[0])
    return np.frombuffer(data, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].astype(np.float64)

class Item:
    """one part: exact shape with mesh, triangles, volume, centre"""
    __slots__ = ("raw", "tri", "vol", "com", "count")
    def __init__(self, raw, tri, vol, com, count):
        self.raw, self.tri, self.vol, self.com, self.count = raw, tri, vol, com, count

def explore(raw, kind):
    out, e = [], TopExp_Explorer(raw, kind)
    while e.More():
        out.append(e.Current()); e.Next()
    return out

def solids(raw): return explore(raw, TopAbs_SOLID)

def make_item(raw):
    _mesh(raw)
    v, m = 0.0, np.zeros(3)
    ss = solids(raw)
    for s in ss:
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g)
        c = g.CentreOfMass(); v += g.Mass(); m += g.Mass() * np.array([c.X(), c.Y(), c.Z()])
    n = sum(1 for s in ss)
    return Item(raw, triangles(raw), v, m / v if v else m, n)

def cached(key, make):
    CACHE.mkdir(exist_ok=True)
    h = hashlib.sha1(key.encode()).hexdigest()
    fb, fn = CACHE / f"{h}.bin", CACHE / f"{h}.npz"
    if fb.exists() and fn.exists():
        try:
            raw = TopoDS_Shape(); BinTools.Read_s(raw, str(fb))
            z = np.load(fn)
            if not raw.IsNull():
                os.utime(fb); os.utime(fn)
                return Item(raw, z["tri"], float(z["vol"]), z["com"], int(z["count"]))
        except Exception: pass
    it = make_item(make())
    tmp = CACHE / f"{h}.{uuid.uuid4().hex[:8]}"
    BinTools.Write_s(it.raw, str(tmp) + ".bin")
    np.savez(str(tmp) + ".npz", tri=it.tri, vol=it.vol, com=it.com, count=it.count)
    for a, b in ((str(tmp) + ".bin", fb), (str(tmp) + ".npz", fn)):
        try: os.replace(a, b)
        except OSError: os.remove(a)                  # another process has just written and opened the same one
    return it

def clean_cache(days=2):
    import time
    if not CACHE.exists(): return
    for f in CACHE.iterdir():
        try:
            if time.time() - f.stat().st_mtime > days * 86400: f.unlink()
        except OSError: pass

def is_printed(p): return p["kind"] == "printed" or p["name"].startswith("track_")

def part_item(L, p):
    """exact solid of one part. With VIO_EXPORTED=1 printed parts come from cad/export/step"""
    if p["kind"] == "board":
        f = (G.HERE / L["board"]["file"]).resolve(); st = f.stat()
        return cached(f"board {f} {st.st_size} {st.st_mtime_ns} {inspect.getsource(G.board_shape)}", lambda: G.board_shape(L["board"]["file"]).wrapped)
    if os.environ.get("VIO_EXPORTED") and is_printed(p):
        f = EXPORT / f"{p['name']}.step"
        if f.exists():
            st = f.stat()
            return cached(f"step {f} {st.st_size} {st.st_mtime_ns}", lambda: Compound(list(import_step(str(f)).solids())).wrapped)
    key = json.dumps({k: p.get(k) for k in ("add", "sub", "add_after", "sub_after")}, sort_keys=True)
    def make():
        s = G.build_part(p)
        if s is None: raise ValueError(f"{p['name']} is empty")
        return s.wrapped
    return cached("part " + key + _code(), make)

def build(L, names=None):
    """{name: Item} of every part but the ribbon, and of the screws, at head 0 / arm 0"""
    out = {}
    for p in L["parts"]:
        if p["kind"] == "ribbon" or not (names is None or p["name"] in names): continue
        if "poses" in p: out[p["name"]] = cached("flex " + json.dumps(p["poses"], sort_keys=True), lambda: G.pose_part(L, {}, p, 0.0, 0.0).wrapped)
        else: out[p["name"]] = part_item(L, p)
    for s in L["screws"]:
        n = "screw_" + s["name"]
        if names is None or n in names:
            out[n] = cached("screw " + json.dumps([s, L["screw_dims"]], sort_keys=True) + _code(), lambda: G.screw_shape(s, L["screw_dims"]).wrapped)
    return out

def b3d(raw):
    """build123d object of a raw shape, for the functions that want one"""
    return Compound([Shape.cast(x) for x in solids(raw)])

# ---------------------------------------------------------------- placement
def matrix(L, group, head, lift):
    """4x4 motion of a group, taken from layout.pose_part itself, so that there is one kinematics only"""
    return _matrix(json.dumps([L["joints"], L["poses"]], sort_keys=True), group, float(head), float(lift))

@functools.lru_cache(maxsize=None)
def _matrix(text, group, head, lift):
    if group not in ("head", "lift", "pushrod"): return np.eye(4)
    j, poses = json.loads(text)
    probe = G.prim(dict(box=[0, 100, 0, 1, 0, 1]))
    pts = lambda s: np.array([(v.X, v.Y, v.Z) for v in s.vertices()])
    out = G.pose_part(dict(joints=j, poses=poses, parts=[], screws=[]), {"probe": probe}, dict(name="probe", group=group, kind="bought"), head, lift)
    a, b = pts(probe), pts(out)
    ca, cb = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - ca).T @ (b - cb))
    r = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
    m = np.eye(4); m[:3, :3] = r; m[:3, 3] = cb - r @ ca
    return m

def turn_y(pivot, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, -s, s, c
    p = np.array([pivot[0], 0, pivot[1]]); m[:3, 3] = p - m[:3, :3] @ p
    return m

def shift(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m

def place(raw, m):
    if np.allclose(m, np.eye(4), atol=1e-12): return raw
    t = gp_Trsf(); t.SetValues(*[float(v) for v in m[:3].ravel()])
    return raw.Moved(TopLoc_Location(t))

def move(tri, m): return tri @ m[:3, :3].T + m[:3, 3]

# ---------------------------------------------------------------- distances and volumes
def box_of(raw):
    b = Bnd_Box(); BRepBndLib.Add_s(raw, b, True)
    if b.IsVoid(): return (1e9,) * 3 + (-1e9,) * 3
    c0, c1 = b.CornerMin(), b.CornerMax()
    return (c0.X(), c0.Y(), c0.Z(), c1.X(), c1.Y(), c1.Z())

def tri_box(tri): return tuple(tri.min((0, 1))) + tuple(tri.max((0, 1)))
def gap(a, b): return math.sqrt(sum(max(a[i] - b[i + 3], b[i] - a[i + 3], 0) ** 2 for i in range(3)))

def _faces(p, first):
    m = p.OverlapSubShapes1() if first else p.OverlapSubShapes2()
    get = p.GetSubShape1 if first else p.GetSubShape2
    c = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(c)
    for i, _ in m.items(): b.Add(c, get(i))
    return c, m.Extent()

def dist(a, b, lim, where=False):
    """exact distance of two surfaces if it is at most lim, else None. Contact and overlap give 0.
    where=True: (distance, [x, y, z] of the point on a)"""
    ready(a); ready(b)
    for tol in [t for t in (0.25, 0.7) if t < lim * 0.8] + [lim + 0.15]:
        p = BRepExtrema_ShapeProximity(a, b, tol); p.Perform()
        fa, n = _faces(p, True)
        if not n: continue
        fb, _ = _faces(p, False)
        d = BRepExtrema_DistShapeShape(fa, fb)
        if not d.IsDone(): raise RuntimeError("distance failed")
        v = d.Value()
        if where and v <= tol - 0.1:
            q = d.PointOnShape1(1); return v, [round(q.X(), 1), round(q.Y(), 1), round(q.Z(), 1)]
        if v <= tol - 0.1: return v if v <= lim else None      # 0.1 > the error of both meshes: no other face can be nearer
    return None

def without(raw, axis, r, y):
    """a shape without what stands out beyond |Y| = y inside a radius r about an axis along Y through (x, z)"""
    s = b3d(raw)
    for k in (1, -1): s = G.as_shape(s.cut(G.cylinder((axis[0], k * (y + 0.001), axis[1]), (axis[0], k * (y + 5), axis[1]), r)))
    return _mesh(s.wrapped)

def nearest(a, b, far=60.0):
    lim = 1.5
    while lim < far:
        d = dist(a, b, lim)
        if d is not None: return d
        lim *= 3
    return far

def inside(a, b):
    """is the first vertex of a inside a solid of b (only sensible when no faces meet)"""
    v = explore(a, TopAbs_VERTEX)
    if not v: return False
    p = BRep_Tool.Pnt_s(as_vertex(v[0]))
    return any(BRepClass3d_SolidClassifier(s, p, 1e-6).State() == TopAbs_IN for s in solids(b))

def raw_volume(raw):
    t = 0.0
    for s in solids(raw):
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); t += abs(g.Mass())
    return t

def common_volume(a, b):
    """volume of a and b in mm3, solid by solid"""
    tot = 0.0
    sb = [(y, box_of(y)) for y in solids(b)]
    for x in solids(a):
        bx = box_of(x)
        for y, by in sb:
            if gap(bx, by) > 0: continue
            for nudge in (None, (0.0011, 0.0013, 0.0009)):     # OCC returns nothing for some exactly coinciding faces: once more 0.002 aside
                k = BRepAlgoAPI_Common(place(x, shift(*nudge)) if nudge else x, y)
                if k.IsDone() and not k.HasErrors(): tot += raw_volume(k.Shape()); break
            else: raise RuntimeError("boolean failed twice")
    return tot

def contact(a, b, lim):
    """(overlap volume, distance or None if more than lim)"""
    ba, bb = box_of(a), box_of(b)
    if gap(ba, bb) > lim: return 0.0, None
    d = dist(a, b, lim)
    if d is not None and d < 1e-6: return common_volume(a, b), 0.0
    nested = lambda p, q: all(p[i] >= q[i] - 1e-6 and p[i + 3] <= q[i + 3] + 1e-6 for i in range(3))
    if (nested(ba, bb) and inside(a, b)) or (nested(bb, ba) and inside(b, a)): return common_volume(a, b), 0.0
    return 0.0, d

def free(a, b):
    """True if the two do not touch at the place given or 0.01 beside it: a sliding contact is no obstacle"""
    p = BRepExtrema_ShapeProximity(ready(a), ready(b), 0.07); p.Perform()
    fa, n = _faces(p, True)
    if not n: return True
    fb, _ = _faces(p, False)
    d = BRepExtrema_DistShapeShape(fa, fb)
    return bool(d.IsDone() and d.Value() > 1e-6)

NUDGES = [(0, 0, 0.01), (0, 0, -0.01), (0, 0.01, 0), (0, -0.01, 0), (0.01, 0, 0), (-0.01, 0, 0)]
NUDGES += [(x * 0.01, y * 0.01, z * 0.01) for x in (0, 1, -1) for y in (0, 1, -1) for z in (0, 1, -1) if abs(x) + abs(y) + abs(z) > 1]
def slides(a, b):
    """like free, but a may also sit up to 0.017 aside (parts that slide on each other)"""
    if free(a, b): return True
    return any(free(place(a, shift(*n)), b) for n in NUDGES)

# ---------------------------------------------------------------- rays on a mesh
class Rays:
    """bounding volume tree over triangles; first hits of many rays at once"""
    LEAF = 12
    def __init__(self, tri):
        nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ln = np.linalg.norm(nrm, axis=1)
        keep = ln > 2e-7
        tri = tri[keep]; self.nrm = nrm[keep] / ln[keep, None]; self.area = ln[keep] / 2
        lo, hi, mid = tri.min(1), tri.max(1), tri.mean(1)
        order = np.arange(len(tri)); nodes = []
        stack = [(0, len(tri), -1, 0)]
        while stack:
            a, b, parent, side = stack.pop()
            k = len(nodes); idx = order[a:b]
            nodes.append([*lo[idx].min(0), *hi[idx].max(0), a, b, -1, -1])
            if parent >= 0: nodes[parent][8 + side] = k
            if b - a > self.LEAF:
                c = mid[idx]; ax = int(np.argmax(c.max(0) - c.min(0))); m = (b - a) // 2
                order[a:b] = idx[np.argpartition(c[:, ax], m)]
                stack += [(a, a + m, k, 0), (a + m, b, k, 1)]
        n = np.array(nodes) if nodes else np.zeros((0, 10))
        self.lo, self.hi, self.span, self.kids = n[:, :3] - 1e-6, n[:, 3:6] + 1e-6, n[:, 6:8].astype(int), n[:, 8:].astype(int)
        self.order = order; self.tri = tri; self.t = tri[order]; self.tn = self.nrm[order]
        self.e1, self.e2 = self.t[:, 1] - self.t[:, 0], self.t[:, 2] - self.t[:, 0]

    def hits(self, o, d, tmax, tmin=1e-4):
        """yields (ray index, t, triangle index in self.t) of all hits, in blocks"""
        o, d = np.asarray(o, float), np.asarray(d, float)
        tmax = np.broadcast_to(np.asarray(tmax, float), (len(o),))
        if not len(self.lo) or not len(o): return
        inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
        for s in range(0, len(o), 4000):
            ray = np.arange(s, min(s + 4000, len(o))); node = np.zeros(len(ray), int)
            while len(ray):
                t0 = (self.lo[node] - o[ray]) * inv[ray]; t1 = (self.hi[node] - o[ray]) * inv[ray]
                near, far = np.minimum(t0, t1).max(1), np.maximum(t0, t1).min(1)
                ok = (far >= np.maximum(near, tmin)) & (near <= tmax[ray])
                ray, node = ray[ok], node[ok]
                leaf = self.kids[node, 0] < 0
                lr, ln = ray[leaf], node[leaf]
                if len(lr):
                    cnt = self.span[ln, 1] - self.span[ln, 0]
                    r = np.repeat(lr, cnt); k = np.repeat(self.span[ln, 0], cnt) + (np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt))
                    p = np.cross(d[r], self.e2[k]); det = np.einsum("ij,ij->i", p, self.e1[k])
                    good = np.abs(det) > 1e-10; r, k, p, det = r[good], k[good], p[good], det[good]
                    w = o[r] - self.t[k, 0]
                    u = np.einsum("ij,ij->i", w, p) / det; q = np.cross(w, self.e1[k])
                    v = np.einsum("ij,ij->i", d[r], q) / det; t = np.einsum("ij,ij->i", self.e2[k], q) / det
                    m = (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > tmin) & (t <= tmax[r])
                    if m.any(): yield r[m], t[m], k[m]
                ray, node = ray[~leaf], node[~leaf]
                ray, node = np.concatenate([ray, ray]), np.concatenate([self.kids[node, 0], self.kids[node, 1]])

    def first(self, o, d, tmax=np.inf, tmin=1e-4):
        """distance (inf if none) and normal of the first hit"""
        best, face = np.full(len(o), np.inf), np.zeros((len(o), 3))
        for r, t, k in self.hits(o, d, tmax, tmin):
            s = np.lexsort((t, r)); r, t, k = r[s], t[s], k[s]
            f = np.r_[True, r[1:] != r[:-1]]; r, t, k = r[f], t[f], k[f]
            m = t < best[r]
            best[r[m]] = t[m]; face[r[m]] = self.tn[k[m]]
        return best, face

    def inside(self, p):
        """parity of hits along a slanted ray"""
        n = np.zeros(len(p), int)
        for r, _, _ in self.hits(p, np.tile((0.5236, 0.3127, 0.7925), (len(p), 1)), np.inf, 0.0): np.add.at(n, r, 1)
        return n % 2 == 1

    def sample(self, spacing, limit=200000, seed=1):
        """random points on the surface: (points, normals, area per point)"""
        rng = np.random.default_rng(seed); tot = self.area.sum()
        n = int(min(limit, max(200, tot / spacing ** 2)))
        i = rng.choice(len(self.tri), n, p=self.area / tot)
        a, b = np.sqrt(rng.random(n)), rng.random(n)
        t = self.tri[i]
        return (1 - a)[:, None] * t[:, 0] + (a * (1 - b))[:, None] * t[:, 1] + (a * b)[:, None] * t[:, 2], self.nrm[i], tot / n

# ---------------------------------------------------------------- pictures without a picture: who is seen where
def ids(items, view, scale=6, up=None):
    """orthographic id buffer. items = [(triangles, id > 0)] of closed solids (faces that look away are skipped),
    view = direction of sight -> (image of ids, depth, frame)"""
    d = np.array(view, float); d /= np.linalg.norm(d)
    u = np.array(up if up is not None else ((0.0, 0, 1) if abs(d[2]) < 0.99 else (1.0, 0, 0))); u -= d * u.dot(d); u /= np.linalg.norm(u); r = np.cross(d, u)
    tri = np.concatenate([t for t, _ in items]); k = np.concatenate([np.full(len(t), i, np.int32) for t, i in items])
    X, Y, Z = tri @ r, tri @ u, tri @ d
    x0, y1 = X.min(), Y.max()
    X, Y = (X - x0) * scale, (y1 - Y) * scale
    W, H = int(X.max()) + 2, int(Y.max()) + 2
    zb, img = np.full(W * H, 1e9), np.zeros(W * H, np.int32)
    det = (Y[:, 1] - Y[:, 2]) * (X[:, 0] - X[:, 2]) + (X[:, 2] - X[:, 1]) * (Y[:, 0] - Y[:, 2])
    ax, ay = np.floor(X.min(1)).astype(int), np.floor(Y.min(1)).astype(int)
    nx, ny = np.ceil(X.max(1)).astype(int) + 1 - ax, np.ceil(Y.max(1)).astype(int) + 1 - ay
    sel = np.nonzero(det < -1e-9)[0]                       # looks at us (the y axis of the image points down)
    cnt = (nx * ny)[sel]; cut = np.cumsum(cnt) // 2000000
    for c in range(int(cut[-1]) + 1 if len(cut) else 0):
        s = sel[cut == c]; n = nx[s] * ny[s]
        if not len(s): continue
        i = np.repeat(s, n); j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        px, py = ax[i] + j % nx[i], ay[i] + j // nx[i]
        gx, gy = px + 0.5 - X[i, 2], py + 0.5 - Y[i, 2]
        a = ((Y[i, 1] - Y[i, 2]) * gx + (X[i, 2] - X[i, 1]) * gy) / det[i]
        b = ((Y[i, 2] - Y[i, 0]) * gx + (X[i, 0] - X[i, 2]) * gy) / det[i]
        m = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6) & (px < W) & (py < H)
        i, a, b = i[m], a[m], b[m]; pix = py[m] * W + px[m]
        z = a * Z[i, 0] + b * Z[i, 1] + (1 - a - b) * Z[i, 2]
        np.minimum.at(zb, pix, z)
        w = z == zb[pix]; img[pix[w]] = k[i[w]]
    return img.reshape(H, W), zb.reshape(H, W), (r, u, d, x0, y1, scale)
