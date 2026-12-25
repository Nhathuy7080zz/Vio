"""Runs inside Fusion after fusion_lib.main(). Writes cad/export/step, cad/export/stl, the assembly, the f3d and manifest.json.

Loader:
    def run(_context: str):
        exec(open(r"<W>/cad/src/export_all.py").read(), g := {"__file__": r"<W>/cad/src/export_all.py"}); g["main"]()
"""
import json, math, os, struct, types
import adsk.core, adsk.fusion

SRC = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(SRC)

# direction (in the robot frame) that lies on the print bed
DOWN = dict(chassis="-Z", rear_cover="+Z", servo_hood="+Z", head_front="+X", head_rear="+X", aht_lid="-X", j12_door="-Y", face_plate="-X", neck_deck="-Z", neck_yoke="-Z",
            battery_tray="-Z", speaker_lid="-Z", lift_fork="-Z", lift_crank="-Y",
            wheel_front_left="-Y", wheel_rear_left="-Y", wheel_front_right="+Y", wheel_rear_right="+Y",
            track_left="-Y", track_right="+Y", ear_cap_left="-Y", ear_cap_right="+Y")


def lib():
    g = {"__file__": os.path.join(SRC, "fusion_lib.py"), "__name__": "fusion_lib"}
    exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
    return types.SimpleNamespace(**g)


def orient(p, down):
    """proper rotation that turns `down` into -Z"""
    x, y, z = p
    return {"-Z": (x, y, z), "+Z": (x, -y, -z), "-X": (-z, y, x), "+X": (z, y, -x),
            "-Y": (x, -z, y), "+Y": (x, z, -y)}[down]


def write_stl(path, body, down):
    calc = body.meshManager.createMeshCalculator()
    calc.surfaceTolerance = 0.0008          # cm
    calc.maxNormalDeviation = math.radians(6)
    mesh = calc.calculate()
    c = mesh.nodeCoordinatesAsDouble
    pts = [orient((c[i] * 10, c[i + 1] * 10, c[i + 2] * 10), down) for i in range(0, len(c), 3)]
    lo = [min(p[k] for p in pts) for k in range(3)]
    hi = [max(p[k] for p in pts) for k in range(3)]
    off = (110 - (lo[0] + hi[0]) / 2, 110 - (lo[1] + hi[1]) / 2, -lo[2])   # centred on a 220 bed, mm
    pts = [tuple(p[k] + off[k] for k in range(3)) for p in pts]
    idx = mesh.nodeIndices
    with open(path, "wb") as f:
        f.write(b"Vio shell, mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(idx) // 3))
        for i in range(0, len(idx), 3):
            a, b, cc = pts[idx[i]], pts[idx[i + 1]], pts[idx[i + 2]]
            u = [b[k] - a[k] for k in range(3)]
            v = [cc[k] - a[k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(sum(q * q for q in n)) or 1.0
            f.write(struct.pack("<12fH", *[q / ln for q in n], *a, *b, *cc, 0))
    return len(idx) // 3


def main(layout=None):
    F = lib()
    L = F.load_layout(layout)
    doc, des = F.get_doc()
    step_dir, stl_dir = os.path.join(CAD, "export", "step"), os.path.join(CAD, "export", "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    em = des.exportManager
    names = [p["name"] for p in F.printed_parts(L)]
    # no stale files from parts that were renamed or removed
    for d, ext in ((step_dir, ".step"), (stl_dir, ".stl")):
        for f in os.listdir(d):
            if f.endswith(ext):
                os.remove(os.path.join(d, f))
    manifest = dict(parts={}, problems=[])
    for n in names:
        occ = F.find_occ(des.rootComponent, n)
        if not occ or occ.component.bRepBodies.count == 0:
            manifest["problems"].append("not built: " + n)
            continue
        comp = occ.component
        if comp.bRepBodies.count != 1:
            manifest["problems"].append("%s has %d bodies" % (n, comp.bRepBodies.count))
        em.execute(em.createSTEPExportOptions(os.path.join(step_dir, n + ".step"), comp))
        down = DOWN.get(n, "-Z")
        body = comp.bRepBodies.item(0)
        tris = write_stl(os.path.join(stl_dir, n + ".stl"), body, down)
        manifest["parts"][n] = dict(down=down, triangles=tris, volume_mm3=round(body.volume * 1000, 1),
                                    bodies=comp.bRepBodies.count)
    em.execute(em.createSTEPExportOptions(os.path.join(step_dir, "vio_full_assembly.step")))
    em.execute(em.createFusionArchiveExportOptions(os.path.join(CAD, "vio_shell.f3d")))
    with open(os.path.join(CAD, "export", "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("exported %d parts; problems: %s" % (len(manifest["parts"]), manifest["problems"] or "none"))
