"""Runs inside Fusion after the build. Writes cad/export/step, cad/export/stl, the assembly, the f3d and manifest.json.

Loader:
    def run(_context: str):
        g = {"__file__": r"<W>/cad/src/export_all.py"}
        exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
        g["main"]()                      # from our own unsaved document
        # g["main"](user_document=True)  # from the user's document "Vio shell"; it is read, not saved
The STL files are turned to the print position: `print_down` of each part in layout.json lies on the bed.
"""
import json, math, os, struct, types
import adsk.core, adsk.fusion

SRC = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(SRC)


def lib():
    g = {"__file__": os.path.join(SRC, "fusion_lib.py"), "__name__": "fusion_lib"}
    exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
    return types.SimpleNamespace(**g)


def write_stl(path, body, turn):
    calc = body.meshManager.createMeshCalculator()
    calc.surfaceTolerance = 0.0006          # cm: 0.006 mm. No maxNormalDeviation: any value gives files 30 times larger
    mesh = calc.calculate()
    c = mesh.nodeCoordinatesAsDouble
    pts = [turn(c[i] * 10, c[i + 1] * 10, c[i + 2] * 10) for i in range(0, len(c), 3)]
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


def main(layout=None, user_document=False, out=None, archive=None):
    """out: folder for step/, stl/ and manifest.json (cad/export); archive: path of the f3d (cad/vio_shell.f3d)"""
    F = lib()
    bed = F.load_module("printbed.py")
    L = F.load_layout(layout)
    doc, des = F.user_document() if user_document else F.get_doc()
    if not doc:
        raise RuntimeError("the user's document is not open")
    out = out or os.path.join(CAD, "export")
    step_dir, stl_dir = os.path.join(out, "step"), os.path.join(out, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    em = des.exportManager
    names = [p["name"] for p in F.printed_parts(L)]
    downs = {p["name"]: p.get("print_down") for p in L["parts"]}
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
        down = downs[n] or bed.TRACKS.get(n)
        if not down:
            manifest["problems"].append("%s has no print_down in the layout, taken as -Z" % n)
            down = "-Z"
        body = comp.bRepBodies.item(0)
        tris = write_stl(os.path.join(stl_dir, n + ".stl"), body, bed.turner(down))
        manifest["parts"][n] = dict(down=down, triangles=tris, volume_mm3=round(body.volume * 1000, 1),
                                    bodies=comp.bRepBodies.count)
    em.execute(em.createSTEPExportOptions(os.path.join(step_dir, "vio_full_assembly.step")))
    em.execute(em.createFusionArchiveExportOptions(archive or os.path.join(CAD, "vio_shell.f3d")))
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("exported %d parts; problems: %s" % (len(manifest["parts"]), manifest["problems"] or "none"))
