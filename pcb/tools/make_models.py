"""Generate the simple 3D models in pcb/libs/3d.

    python pcb/tools/make_models.py

These are boxes for the shell design, not true shapes. Outlines are the body drawn on the footprint's
Fab layer, heights are height_mm in docs/03_component_dimensions.json. Units are millimetres.
Footprint coordinates have y pointing down, model coordinates have y pointing up, so y changes sign here.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "libs", "3d"))
DIMS = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "03_component_dimensions.json"))

BLACK, GREY, STEEL, WHITE, GREEN = (.12, .12, .12), (.45, .45, .45), (.75, .75, .77), (.92, .92, .88), (.05, .35, .2)


def models(h):
    """name -> list of boxes (x0, y0, x1, y1 in footprint coordinates, z0, z1, colour)"""
    u1, j1, j12, sw = h["U1"], h["J1"], h["J12"], h["SW2,SW3"]
    return {
        # module board with the antenna end at -y, and the metal can
        "ESP32-S31-WROOM-1": [(-9, -15.25, 9, 10.25, 0, .8, GREEN), (-8.5, -9.25, 8.5, 9.9, .8, u1, STEEL)],
        # USB-C shell and tongue, mouth at -y
        "USB_C_TYPE-C-31-M-12": [(-4.47, -3.65, 4.47, 3.65, 0, .3, STEEL), (-4.47, -3.65, 4.47, 3.65, j1 - .3, j1, STEEL),
                                 (-4.47, -3.65, -4.17, 3.65, .3, j1 - .3, STEEL), (4.17, -3.65, 4.47, 3.65, .3, j1 - .3, STEEL),
                                 (-4.17, 3.35, 4.17, 3.65, .3, j1 - .3, STEEL), (-3.35, -3.0, 3.35, 3.35, j1 / 2 - .35, j1 / 2 + .35, BLACK)],
        # XH housing and pins, mouth at +y
        "XH2.54_1x02_Horizontal": [(-3.75, .35, 3.75, 7.55, 0, .8, WHITE), (-3.75, .35, 3.75, 7.55, j12 - .8, j12, WHITE),
                                   (-3.75, .35, -2.95, 7.55, .8, j12 - .8, WHITE), (2.95, .35, 3.75, 7.55, .8, j12 - .8, WHITE),
                                   (-2.95, .35, 2.95, 1.35, .8, j12 - .8, WHITE), (-1.57, 1.35, -.93, 6.6, j12 / 2 - .32, j12 / 2 + .32, STEEL),
                                   (.93, 1.35, 1.57, 6.6, j12 / 2 - .32, j12 / 2 + .32, STEEL)],
        "FPC_24P_P0.5mm": [(-9.6, 0, 9.6, 5.2, 0, h["J21"], WHITE)],  # cable enters at +y
        "GY-BMI160": [(-9.2, -6.5, 9.2, 6.5, 0, 1.6, GREEN), (-8, -3.6, 8, 3.6, 1.6, h["MOD2"], BLACK)],
        "L_CD53": [(-2.8, -2.6, 2.8, 2.6, 0, h["L1-L3"], BLACK)],
        "SW_Tact_3x4mm": [(-2, -1.45, 2, 1.45, 0, sw - .6, STEEL), (-1, -.7, 1, .7, sw - .6, sw, WHITE)],
        "Fuse_1812": [(-2.25, -1.6, 2.25, 1.6, 0, h["F2"], GREY)],
    }


def step(name, boxes):
    """One STEP (AP214) file with one coloured solid per box."""
    rows = []

    def add(text):
        rows.append(text)
        return f"#{len(rows)}"

    def vec(kind, v):
        return add(kind + "('',(%s))" % ",".join(f"{c:.4f}" for c in v))

    def ref(kind, *args):
        return add(f"{kind}({','.join(args)})")

    def group(items):
        return "(" + ",".join(items) + ")"

    e = "''"
    app = ref("APPLICATION_CONTEXT", "'automotive design'")
    ref("APPLICATION_PROTOCOL_DEFINITION", "'international standard'", "'automotive_design'", "2000", app)
    prod = ref("PRODUCT", f"'{name}'", f"'{name}'", e, group([ref("PRODUCT_CONTEXT", e, app, "'mechanical'")]))
    ref("PRODUCT_RELATED_PRODUCT_CATEGORY", "'part'", "$", group([prod]))
    form = ref("PRODUCT_DEFINITION_FORMATION", e, e, prod)
    pd = ref("PRODUCT_DEFINITION", "'design'", e, form, ref("PRODUCT_DEFINITION_CONTEXT", "'part definition'", app, "'design'"))
    pds = ref("PRODUCT_DEFINITION_SHAPE", e, e, pd)
    mm = add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad = add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    sr = add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    unc = ref("UNCERTAINTY_MEASURE_WITH_UNIT", "LENGTH_MEASURE(1.E-05)", mm, "'distance_accuracy_value'", e)
    ctx = add(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc}))"
              f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr}))REPRESENTATION_CONTEXT('',''))")
    solids, styles = [], []
    for x0, y0, x1, y1, z0, z1, colour in boxes:
        y0, y1 = -y1, -y0
        corner = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        vert = [ref("VERTEX_POINT", e, vec("CARTESIAN_POINT", p)) for p in corner]
        edge = {}
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)):
            d = [q - p for p, q in zip(corner[a], corner[b])]
            n = max(abs(v) for v in d)
            line = ref("LINE", e, vec("CARTESIAN_POINT", corner[a]), ref("VECTOR", e, vec("DIRECTION", [v / n for v in d]), "1."))
            edge[a, b] = ref("EDGE_CURVE", e, vert[a], vert[b], line, ".T.")
        faces = []
        for loop, normal, x_axis in (((0, 3, 2, 1), (0, 0, -1), (1, 0, 0)), ((4, 5, 6, 7), (0, 0, 1), (1, 0, 0)), ((0, 1, 5, 4), (0, -1, 0), (1, 0, 0)),
                                     ((1, 2, 6, 5), (1, 0, 0), (0, 1, 0)), ((2, 3, 7, 6), (0, 1, 0), (1, 0, 0)), ((3, 0, 4, 7), (-1, 0, 0), (0, 1, 0))):
            use = [ref("ORIENTED_EDGE", e, "*", "*", edge.get((a, b)) or edge[b, a], ".T." if (a, b) in edge else ".F.")
                   for a, b in zip(loop, loop[1:] + loop[:1])]
            bound = ref("FACE_OUTER_BOUND", e, ref("EDGE_LOOP", e, group(use)), ".T.")
            axis = ref("AXIS2_PLACEMENT_3D", e, vec("CARTESIAN_POINT", corner[loop[0]]), vec("DIRECTION", normal), vec("DIRECTION", x_axis))
            faces.append(ref("ADVANCED_FACE", e, group([bound]), ref("PLANE", e, axis), ".T."))
        solids.append(ref("MANIFOLD_SOLID_BREP", e, ref("CLOSED_SHELL", e, group(faces))))
        rgb = add("COLOUR_RGB('',%.3f,%.3f,%.3f)" % colour)
        fill = ref("SURFACE_STYLE_FILL_AREA", ref("FILL_AREA_STYLE", e, group([ref("FILL_AREA_STYLE_COLOUR", e, rgb)])))
        usage = ref("SURFACE_STYLE_USAGE", ".BOTH.", ref("SURFACE_SIDE_STYLE", e, group([fill])))
        styles.append(ref("STYLED_ITEM", "'color'", group([ref("PRESENTATION_STYLE_ASSIGNMENT", group([usage]))]), solids[-1]))
    origin = ref("AXIS2_PLACEMENT_3D", e, vec("CARTESIAN_POINT", (0, 0, 0)), vec("DIRECTION", (0, 0, 1)), vec("DIRECTION", (1, 0, 0)))
    shape = ref("ADVANCED_BREP_SHAPE_REPRESENTATION", e, group([origin] + solids), ctx)
    ref("SHAPE_DEFINITION_REPRESENTATION", pds, shape)
    ref("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION", e, group(styles), ctx)
    head = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('box model'),'2;1');\n"
            f"FILE_NAME('{name}.step','2026-12-25T00:00:00',(''),(''),'make_models.py','','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n")
    return head + "".join(f"#{i} = {r};\n" for i, r in enumerate(rows, 1)) + "ENDSEC;\nEND-ISO-10303-21;\n"


def main():
    parts = json.load(open(DIMS, encoding="utf-8"))["components"]
    os.makedirs(OUT, exist_ok=True)
    for name, boxes in models({c["designators"]: c["height_mm"] for c in parts}).items():
        with open(os.path.join(OUT, name + ".step"), "w", encoding="ascii", newline="\n") as f:
            f.write(step(name, boxes))
        print(f"{name}.step  {max(b[5] for b in boxes):.2f} mm high")


if __name__ == "__main__":
    main()
