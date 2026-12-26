"""Copper of each layer with fills, colored by net. usage: kicad-python layers.py board outprefix [x0 y0 x1 y1 scale]"""
import sys, pcbnew
from PIL import Image, ImageDraw, ImageFont
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; w = [float(v) for v in sys.argv[3:7]] or [-.5, -.5, 58.5, 39.5]; S = float(sys.argv[7]) if len(sys.argv) > 7 else 30
C = {'GND': (150, 150, 150), '+3V3': (225, 90, 90), 'BAT+': (240, 150, 0), 'BAT-': (90, 60, 160), 'PROT_D': (150, 90, 220), 'VSYS': (250, 200, 0), 'VSW': (250, 225, 60), 'VIN5': (0, 160, 90), 'VBUS': (0, 210, 140), '+5V_S': (0, 120, 230), '5V_S_BOOST': (90, 190, 250), '+5V_L': (0, 190, 210), '3V3_BUCK': (250, 130, 170), 'U8_SW': (200, 0, 60), 'U9_SW': (200, 0, 60), 'U10_SW': (200, 0, 60), 'USB_D+': (0, 0, 0), 'USB_D-': (0, 0, 0), '+1V2_CAM': (170, 120, 60), '+2V8_CAM': (120, 80, 30)}
col = lambda n: C.get(n.split('/')[-1], (70, 110, 180)); f1 = ImageFont.truetype('arialbd.ttf', int(S * .75)); pt = lambda x, y: ((x - w[0]) * S, (y - w[1]) * S)
for lay, nm in ((pcbnew.F_Cu, 'F'), (pcbnew.In1_Cu, 'In1'), (pcbnew.In2_Cu, 'In2'), (pcbnew.B_Cu, 'B')):
    im = Image.new('RGB', (int((w[2] - w[0]) * S), int((w[3] - w[1]) * S)), 'white'); d = ImageDraw.Draw(im)
    def poly(P, c):
        for i in range(P.OutlineCount()):
            o = P.Outline(i); d.polygon([pt(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())], fill=c)
            for h in range(P.HoleCount(i)): q = P.Hole(i, h); d.polygon([pt(mm(q.CPoint(k).x), mm(q.CPoint(k).y)) for k in range(q.PointCount())], fill='white')
    for z in b.Zones():
        if z.GetLayer() == lay and not z.GetIsRuleArea(): poly(z.GetFilledPolysList(lay), tuple(int(v + (255 - v) * .45) for v in col(z.GetNetname())))
    for t in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]:
        if t.IsOnLayer(lay): P = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(P, lay, 0, 5000, pcbnew.ERROR_INSIDE); poly(P, col(t.GetNetname()) if t.GetNetname() else (210, 210, 210))
        if t.GetClass() == 'PCB_VIA' or (t.GetClass() == 'PAD' and t.HasHole()): h = (mm(t.GetDrillValue()) if t.GetClass() == 'PCB_VIA' else mm(t.GetDrillSize().x)) / 2; x, y = mm(t.GetPosition().x), mm(t.GetPosition().y); d.ellipse([pt(x - h, y - h), pt(x + h, y + h)], fill='white')
    d.rectangle([pt(0, 0), pt(58, 39)], outline='black', width=2)
    if nm in 'FB':
        for f in b.GetFootprints():
            if f.IsFlipped() == (nm == 'B'):
                q = f.GetCourtyard(pcbnew.B_CrtYd if nm == 'B' else pcbnew.F_CrtYd).BBox(); d.text(pt((mm(q.GetLeft()) + mm(q.GetRight())) / 2, (mm(q.GetTop()) + mm(q.GetBottom())) / 2), f.GetReference(), fill=(0, 0, 120), font=f1, anchor='mm')
    im.save(f'{sys.argv[2]}_{nm}.png')
