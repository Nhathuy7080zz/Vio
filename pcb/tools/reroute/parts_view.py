"""Pads with net names, courtyards, both sides. usage: kicad-python parts_view.py board out.png F|B x0 y0 x1 y1 scale"""
import sys, pcbnew
from PIL import Image, ImageDraw, ImageFont
import view_col as vc
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; lay = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}[sys.argv[3]]; oth = pcbnew.B_Cu if lay == pcbnew.F_Cu else pcbnew.F_Cu
x0, y0, x1, y1, S = map(float, sys.argv[4:9]); P = lambda x, y: ((x - x0) * S, (y - y0) * S)
im = Image.new('RGB', (int((x1 - x0) * S), int((y1 - y0) * S)), 'white'); d = ImageDraw.Draw(im); f = ImageFont.truetype('arial.ttf', int(S * .27)); fb = ImageFont.truetype('arialbd.ttf', int(S * .42)); ft = ImageFont.truetype('arial.ttf', 12)
for g in range(0, 59): d.line([P(g, 0), P(g, 39)], fill=(225, 225, 225) if g % 5 else (170, 170, 170)); d.text(P(g + .03, y0), str(g), fill='red', font=ft)
for g in range(0, 40): d.line([P(0, g), P(58, g)], fill=(225, 225, 225) if g % 5 else (170, 170, 170)); d.text(P(x0, g), str(g), fill='red', font=ft)
def poly(ps, c, o):
    for i in range(ps.OutlineCount()):
        q = ps.Outline(i); d.polygon([P(mm(q.CPoint(k).x), mm(q.CPoint(k).y)) for k in range(q.PointCount())], fill=c, outline=o)
for fp in b.GetFootprints():
    me = fp.IsFlipped() == (lay == pcbnew.B_Cu); c = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
    if me: poly(c, None, (0, 0, 0))
    for p in fp.Pads():
        if p.IsOnLayer(lay):
            s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, lay, 0, 5000, pcbnew.ERROR_INSIDE); poly(s, tuple(int(140 + v * .45) for v in vc.col(p.GetNetname())), (60, 60, 60))
for fp in b.GetFootprints():
    me = fp.IsFlipped() == (lay == pcbnew.B_Cu)
    for p in fp.Pads():
        if p.IsOnLayer(lay): d.text(P(mm(p.GetPosition().x), mm(p.GetPosition().y)), p.GetNumber() + ':' + p.GetNetname().split('/')[-1].replace('unconnected-', 'NC')[:10], fill='black', font=f, anchor='mm')
    if me: c = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd).BBox(); d.text(P(mm(c.GetCenter().x), mm(c.GetCenter().y)), fp.GetReference(), fill='blue', font=fb, anchor='mm')
im.save(sys.argv[2])
