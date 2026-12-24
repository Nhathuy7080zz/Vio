"""Generate the hand-drawn footprints in pcb/libs/Vio.pretty.

Run with KiCad's bundled Python:
    "C:/Program Files/KiCad/10.0/bin/python.exe" pcb/tools/make_footprints.py
Every size comes from docs/03_component_dimensions.json (field footprint) or the
drawing it cites. Coordinates are millimetres, y grows downwards.
"""
import math
import os
import pcbnew
from pcbnew import FromMM as mm, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "libs", "Vio.pretty"))
KLIB = os.path.join(os.environ.get("KICAD10_FOOTPRINT_DIR",
                    r"C:\Program Files\KiCad\10.0\share\kicad\footprints"))


# 3D models. The boxes come from make_models.py. The two chips use KiCad's model of the same body.
MODELS = {
    "FPC_24P_P0.5mm_BottomContact": "${KIPRJMOD}/libs/3d/FPC_24P_P0.5mm.step",
    "GY-BMI160_18.4x13mm": "${KIPRJMOD}/libs/3d/GY-BMI160.step",
    "L_CD53_5.8x5.2mm": "${KIPRJMOD}/libs/3d/L_CD53.step",
    "SW_Tact_3x4mm_H2.5mm_2P": "${KIPRJMOD}/libs/3d/SW_Tact_3x4mm.step",
    "XH2.54_1x02_P2.50mm_Horizontal_7.5x7.2mm": "${KIPRJMOD}/libs/3d/XH2.54_1x02_Horizontal.step",
    "TP4056_ESOP-8_EP2.41x3.3mm_Hole1.6mm": "${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm.step",
    "DRV8833PWP_HTSSOP-16_Hole1.6mm": "${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm.step",
}


def pt(x, y):
    return VECTOR2I(mm(x), mm(y))


def new(name, descr, smd):
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("Vio", name))
    fp.SetLibDescription(descr)
    fp.SetAttributes(pcbnew.FP_SMD if smd else pcbnew.FP_THROUGH_HOLE)
    fp.Reference().SetLayer(pcbnew.F_SilkS)
    fp.Value().SetLayer(pcbnew.F_Fab)
    fp.Value().SetText(name)
    fp.Reference().SetText("REF**")
    return fp


def smd(fp, num, x, y, w, h):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
    p.SetRoundRectRadiusRatio(0.2)
    p.SetSize(pt(w, h))
    p.SetPosition(pt(x, y))
    p.SetLayerSet(p.SMDMask())
    fp.Add(p)


def tht(fp, num, x, y, d, drill, slot=None, square=False):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_RECT if square else pcbnew.PAD_SHAPE_OVAL)
    if slot:
        p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
        p.SetDrillSize(pt(slot, drill))
        p.SetSize(pt(d + slot - drill, d))
    else:
        p.SetDrillSize(pt(drill, drill))
        p.SetSize(pt(d, d))
    p.SetPosition(pt(x, y))
    p.SetLayerSet(p.PTHMask())
    fp.Add(p)


def rect(fp, layer, x1, y1, x2, y2, w):
    s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT)
    s.SetStart(pt(x1, y1))
    s.SetEnd(pt(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    s.SetFilled(False)
    fp.Add(s)


def label(fp, text, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(fp)
    t.SetText(text)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pt(size, size))
    t.SetTextThickness(mm(0.15))
    t.SetTextAngleDegrees(rot)
    fp.Add(t)


def frame(fp, body, court, both=False):
    rect(fp, pcbnew.F_Fab, *body, 0.1)
    rect(fp, pcbnew.F_CrtYd, *court, 0.05)
    if both:
        rect(fp, pcbnew.B_CrtYd, *court, 0.05)
    fp.Reference().SetPosition(pt((court[0] + court[2]) / 2, court[1] - 0.8))
    fp.Value().SetPosition(pt((court[0] + court[2]) / 2, court[3] + 0.8))
    for f in (fp.Reference(), fp.Value()):
        f.SetTextSize(pt(0.8, 0.8))
        f.SetTextThickness(mm(0.12))


def save(fp):
    path = MODELS.get(str(fp.GetFPID().GetLibItemName()))
    if path:
        model = pcbnew.FP_3DMODEL()
        model.m_Filename = path
        fp.Models().clear()
        fp.Models().push_back(model)
    pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(OUT, fp)


def tact():
    fp = new("SW_Tact_3x4mm_H2.5mm_2P", "Tact switch 3x4 mm, thegioiic 3020: pads 1.15x1.7, "
             "5.5 mm outside to outside, 3.2 mm inside", True)
    smd(fp, 1, -2.175, 0, 1.15, 1.7)
    smd(fp, 2, 2.175, 0, 1.15, 1.7)
    frame(fp, (-2.0, -1.45, 2.0, 1.45), (-3.0, -1.7, 3.0, 1.7))
    rect(fp, pcbnew.F_SilkS, -1.4, -1.55, 1.4, 1.55, 0.12)
    save(fp)


def inductor():
    fp = new("L_CD53_5.8x5.2mm", "CD53 5852 power inductor, thegioiic 19892: two pads 5.5x2.15, "
             "6.0 mm outside to outside, 1.7 mm gap", True)
    smd(fp, 1, 0, -1.925, 5.5, 2.15)
    smd(fp, 2, 0, 1.925, 5.5, 2.15)
    frame(fp, (-2.8, -2.6, 2.8, 2.6), (-3.1, -3.25, 3.1, 3.25))
    save(fp)


def fpc():
    # Numbered as the OV2640 cable, not from the left as usual. With its contacts facing the PCB and
    # the end pushed in from +y, cable pin 1 is on the RIGHT, seen from the component side.
    fp = new("FPC_24P_P0.5mm_BottomContact", "FPC socket 24P 0.5 mm bottom contact, icdayroi drawing: "
             "pads 0.30x1.25, 11.5 mm first to last, tabs 2.4 mm wide, 18.8 mm outside to outside. "
             "Tab length 2.7 mm is scaled, check 1:1 on paper", True)
    for i in range(24):
        smd(fp, i + 1, 5.75 - 0.5 * i, 0, 0.30, 1.25)
    for s in (-1, 1):
        smd(fp, "MP", s * 8.2, 0.625 + 1.35, 2.4, 2.7)
    frame(fp, (-9.6, 0.0, 9.6, 5.2), (-9.85, -0.9, 9.85, 5.45))
    label(fp, "1", 6.6, -0.2, 1.0)
    save(fp)


def xh():
    # Leads leave the back of the housing. The plug enters at +y.
    fp = new("XH2.54_1x02_P2.50mm_Horizontal_7.5x7.2mm", "XH 2P right-angle header YX-XH-2, thegioiic 4576: "
             "2.5 mm pitch, body 7.5x7.2x5.8", False)
    tht(fp, 1, -1.25, 0, 1.8, 1.0, square=True)
    tht(fp, 2, 1.25, 0, 1.8, 1.0)
    frame(fp, (-3.75, 0.35, 3.75, 7.55), (-4.0, -1.15, 4.0, 7.8))
    rect(fp, pcbnew.B_CrtYd, -2.4, -1.15, 2.4, 1.15, 0.05)
    label(fp, "+", -1.25, -1.8)
    label(fp, "-", 1.25, -1.8)
    fp.Reference().SetPosition(pt(0, -3.1))
    save(fp)


def bmi160():
    # Component side of the module, which is also what you see when it lies on its back.
    fp = new("GY-BMI160_18.4x13mm", "GY-BMI160 module lying flat, component side view: rows of 7 and 5 holes "
             "at 2.54 mm, 10.16 mm apart. The 5-hole row has 1.2 mm holes, because it can sit 0.2 mm off grid", False)
    names = ["SAO", "CS", "SDA", "SCL", "GND", "3V3", "VIN"]
    x0 = -7.62
    for i, n in enumerate(names):
        tht(fp, i + 1, x0 + 2.54 * i, -5.08, 1.7, 1.0, square=(i == 0))
        label(fp, n, x0 + 2.54 * i, -2.6, rot=90)
    for i, n in enumerate(["SDX", "SCX", "INT1", "INT2", "OCS"]):
        tht(fp, i + 8, x0 + 2.54 * (i + 1), 5.08, 1.9, 1.2)
        label(fp, n, x0 + 2.54 * (i + 1), 2.2, rot=90)
    frame(fp, (-9.2, -6.5, 9.2, 6.5), (-9.45, -6.75, 9.45, 6.75))
    rect(fp, pcbnew.B_CrtYd, x0 - 1.1, -6.18, -x0 + 1.1, -3.98, 0.05)
    rect(fp, pcbnew.B_CrtYd, x0 + 2.54 - 1.3, 3.98, -x0 - 2.54 + 1.3, 6.18, 0.05)
    save(fp)


def wires(name, n, pitch, pad, drill, labels, descr):
    fp = new(name, descr, False)
    x0 = -pitch * (n - 1) / 2
    for i in range(n):
        tht(fp, i + 1, x0 + pitch * i, 0, pad, drill, square=(i == 0))
        if labels:
            label(fp, labels[i], x0 + pitch * i, pad / 2 + 0.6 + 0.45 * len(labels[i]), rot=90)
    m = 0.35  # keeps the pads 0.3 mm from a board edge touching the courtyard
    c = (x0 - pad / 2 - m, -pad / 2 - m, -x0 + pad / 2 + m, pad / 2 + m)
    frame(fp, c, c, both=True)
    save(fp)


def m2_hole():
    """KiCad's M2 hole plus a 4.9 mm circle without parts, tracks, vias or copper on both outer layers."""
    fp = pcbnew.FootprintLoad(os.path.join(KLIB, "MountingHole.pretty"), "MountingHole_2.2mm_M2")
    name = "MountingHole_2.2mm_M2_Clear4.9mm"
    fp.SetFPID(pcbnew.LIB_ID("Vio", name))
    fp.SetLibDescription("M2 screw hole, 2.2 mm, 4.9 mm circle kept clear on both sides")
    fp.Value().SetText(name)
    for g in [g for g in fp.GraphicalItems() if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd)]:
        fp.Remove(g)
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
        c.SetCenter(pt(0, 0))
        c.SetEnd(pt(2.45, 0))
        c.SetLayer(layer)
        c.SetWidth(mm(0.05))
        fp.Add(c)
    zone = pcbnew.ZONE(fp)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    layers = pcbnew.LSET()
    layers.AddLayer(pcbnew.F_Cu)
    layers.AddLayer(pcbnew.B_Cu)
    zone.SetLayerSet(layers)
    zone.SetZoneName("screw head")
    outline = zone.Outline()
    outline.NewOutline()
    for k in range(32):
        outline.Append(pt(2.45 * math.cos(math.pi * k / 16), 2.45 * math.sin(math.pi * k / 16)))
    fp.Add(zone)
    save(fp)


def thermal(src_lib, src, name, ep, pad, drill, descr):
    """Stock package plus one large plated hole in the exposed pad, soldered from the far side."""
    fp = pcbnew.FootprintLoad(os.path.join(KLIB, src_lib + ".pretty"), src)
    fp.SetFPID(pcbnew.LIB_ID("Vio", name))
    fp.SetLibDescription(descr)
    fp.Value().SetText(name)
    tht(fp, ep, 0, 0, pad, drill)
    c = pad / 2 + 0.25
    rect(fp, pcbnew.B_CrtYd, -c, -c, c, c, 0.05)
    save(fp)


def main():
    os.makedirs(OUT, exist_ok=True)
    tact()
    inductor()
    fpc()
    xh()
    bmi160()
    m2_hole()
    wires("WirePads_Servo_1x03_P2.0mm_D0.9mm", 3, 2.0, 1.5, 0.9, ["GND", "5V", "SIG"], "Three plated holes for a soldered servo lead")
    wires("WirePads_Motor_1x06_P2.0mm_D0.9mm", 6, 2.0, 1.5, 0.9, ["M+", "3V3", "A", "B", "GND", "M-"], "Six plated holes for the 6-wire N20 motor cable")
    wires("WirePads_Audio_1x11_P2.0mm_D0.9mm", 11, 2.0, 1.5, 0.9,
          ["SDA", "SCL", "MCK", "BCK", "DI", "WS", "DO", "3V3", "VCC", "GND", "EN"], "Eleven plated holes for the audio module wires")
    wires("WirePads_Dock_1x02_P2.54mm_D0.9mm", 2, 2.54, 1.6, 0.9, ["5V", "GND"], "Two plated holes for the dock contacts")
    wires("WirePads_1x02_P2.54mm_D0.9mm", 2, 2.54, 1.6, 0.9, None, "Two plated holes for the thermistor")
    wires("WirePads_1x02_P3.0mm_D1.2mm_22AWG", 2, 3.0, 2.2, 1.2, None, "Two plated holes for the 22 AWG switch wires")
    thermal("Package_SO", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm", "TP4056_ESOP-8_EP2.41x3.3mm_Hole1.6mm",
            9, 2.4, 1.6, "TP4056 ESOP-8, exposed pad 2.413x3.302 (TOPPOWER datasheet p.14), one 1.6 mm plated hole")
    thermal("Package_SO", "HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.46x2.31mm", "DRV8833PWP_HTSSOP-16_Hole1.6mm",
            17, 2.2, 1.6, "DRV8833PWP HTSSOP-16 PowerPAD, one 1.6 mm plated hole soldered from the far side")
    print("\n".join(sorted(os.listdir(OUT))))


if __name__ == "__main__":
    main()
