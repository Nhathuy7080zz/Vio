"""Build a base board (outline, footprints, nets) from the exported netlist and a placement csv.
usage: kicad-python base.py netlist placement.csv out.kicad_pcb"""
import csv, os, re, sys
import pcbnew
from pcbnew import FromMM as mm, VECTOR2I

NET, PLACE, OUT = sys.argv[1:4]
WT = os.environ.get("VIO_PCB") or sys.exit("set VIO_PCB to the pcb folder of a checkout")
KLIB = os.path.join(os.environ.get("KICAD", "C:/Program Files/KiCad/10.0"), "share/kicad/footprints")
if not os.path.isdir(KLIB): sys.exit("KiCad footprints not found: set KICAD to the KiCad 10 install folder")


def sexpr(text):
    stack = [[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)', text):
        if m[2] == "(":
            stack.append([])
        elif m[2] == ")":
            d = stack.pop(); stack[-1].append(d)
        else:
            stack[-1].append(m[1].replace('\\"', '"') if m[1] is not None else m[3])
    return stack[0][0]


def kids(n, k): return [c for c in n if isinstance(c, list) and c and c[0] == k]
def kid(n, k, d=""):
    r = kids(n, k); return r[0][1] if r and len(r[0]) > 1 else d


def load():
    root = sexpr(open(NET, encoding="utf-8").read())
    comps = kids(kids(root, "components")[0], "comp")
    nets = {}
    for n in kids(kids(root, "nets")[0], "net"):
        for nd in kids(n, "node"):
            nets[(kid(nd, "ref"), kid(nd, "pin"))] = (kid(n, "name"), kid(nd, "pinfunction"), kid(nd, "pintype"))
    return comps, nets


def lib(name):
    return os.path.join(WT, "libs", name + ".pretty") if name in ("Vio", "Espressif") else os.path.join(KLIB, name + ".pretty")


def main():
    comps, nets = load()
    place = {r["ref"]: r for r in csv.DictReader(open(PLACE, encoding="utf-8"))}
    b = pcbnew.CreateEmptyBoard() if hasattr(pcbnew, "CreateEmptyBoard") else pcbnew.BOARD()
    b.SetCopperLayerCount(4)
    codes = {}
    for (_, _), (n, _, _) in nets.items():
        if n not in codes:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); codes[n] = ni
    missing = []
    for c in comps:
        ref, fpid = kid(c, "ref"), kid(c, "footprint")
        props = {p[1][1]: (p[2][1] if len(p) > 2 else "") for p in kids(c, "property") if len(p) > 1}
        names = [p[1][1] for p in kids(c, "property") if len(p) > 1]
        if "exclude_from_board" in names or not fpid:
            continue
        l, n = fpid.split(":")
        fp = pcbnew.FootprintLoad(lib(l), n)
        if fp is None or ref not in place:
            missing.append((ref, fpid)); continue
        fp.SetFPID(pcbnew.LIB_ID(l, n))
        fp.SetReference(ref); fp.SetValue(kid(c, "value"))
        sp = kids(c, "sheetpath")[0]
        fp.SetPath(pcbnew.KIID_PATH(kid(sp, "tstamps") + kid(c, "tstamps")))
        fp.SetSheetname(kid(sp, "names")); fp.SetSheetfile(props.get("Sheetfile", ""))
        fp.SetDNP("dnp" in names); fp.SetExcludedFromBOM("exclude_from_bom" in names)
        for f in kids(kids(c, "fields")[0], "field") if kids(c, "fields") else []:
            k = f[1][1]; v = f[2] if len(f) > 2 else ""
            if k in ("Footprint", "Reference", "Value"): continue
            fp.SetField(k, v)
            fld = next((x for x in fp.GetFields() if x.GetName() == k), None)
            if fld: fld.SetVisible(False)
        b.Add(fp)
        for p in fp.Pads():
            e = nets.get((ref, p.GetNumber()))
            if e:
                p.SetNet(codes[e[0]])
                if e[1]: p.SetPinFunction(e[1])
                if e[2]: p.SetPinType(e[2])
        r = place[ref]
        pos = VECTOR2I(mm(float(r["x_mm"])), mm(float(r["y_mm"])))
        fp.SetPosition(pos)
        if r["side"] == "bottom":
            fp.Flip(pos, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetOrientationDegrees(float(r["angle_deg"]))
    rect = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
    rect.SetStart(VECTOR2I(0, 0)); rect.SetEnd(VECTOR2I(mm(58), mm(39)))
    rect.SetLayer(pcbnew.Edge_Cuts); rect.SetWidth(mm(0.05)); rect.SetFilled(False)
    b.Add(rect)
    pcbnew.SaveBoard(OUT, b)
    print("footprints", len(b.GetFootprints()), "nets", b.GetNetCount(), "missing", missing)


if __name__ == "__main__":
    main()
