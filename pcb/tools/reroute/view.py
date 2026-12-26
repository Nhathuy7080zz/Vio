"""Tracks, vias and pads of one copper layer as an image. usage: kicad-python view.py board out.png layer x0 y0 x1 y1 scale [names]"""
import sys, pcbnew
from PIL import Image, ImageDraw, ImageFont
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; lay = {'F': pcbnew.F_Cu, 'I1': pcbnew.In1_Cu, 'I2': pcbnew.In2_Cu, 'B': pcbnew.B_Cu}[sys.argv[3]]
x0, y0, x1, y1, S = map(float, sys.argv[4:9]); names = len(sys.argv) > 9
import colorsys, zlib
FIX = {'GND': (120, 120, 120), '+3V3': (200, 60, 60)}
def col(n):
    s = n.split('/')[-1]
    if s in FIX: return FIX[s]
    h = zlib.crc32(s.encode()) % 360 / 360; return tuple(int(255 * v) for v in colorsys.hls_to_rgb(h, .42, .85))
im = Image.new('RGB', (int((x1 - x0) * S), int((y1 - y0) * S)), 'white'); d = ImageDraw.Draw(im); P = lambda x, y: ((x - x0) * S, (y - y0) * S)
f = ImageFont.truetype('arial.ttf', int(max(9, S * .32)))
def poly(ps, c, o=None):
    for i in range(ps.OutlineCount()):
        q = ps.Outline(i); d.polygon([P(mm(q.CPoint(k).x), mm(q.CPoint(k).y)) for k in range(q.PointCount())], fill=c, outline=o)
if len(sys.argv) > 10:
    for z in b.Zones():
        if z.IsOnLayer(lay): 
            c = col(z.GetNetname()); poly(z.GetFilledPolysList(lay), tuple(int(200 + v * .2) for v in c))
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.IsOnLayer(lay):
            s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, lay, 0, 5000, pcbnew.ERROR_INSIDE); c = col(p.GetNetname()); poly(s, tuple(int(150 + v * .4) for v in c), (90, 90, 90))
for t in b.GetTracks():
    c = col(t.GetNetname())
    if t.GetClass() == 'PCB_VIA':
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y); r = mm(t.GetWidth(lay)) / 2; h = mm(t.GetDrillValue()) / 2
        d.ellipse([*P(x - r, y - r), *P(x + r, y + r)], fill=c); d.ellipse([*P(x - h, y - h), *P(x + h, y + h)], fill='white')
    elif t.GetLayer() == lay:
        a, e = t.GetStart(), t.GetEnd(); w = mm(t.GetWidth()); ax, ay, ex, ey = mm(a.x), mm(a.y), mm(e.x), mm(e.y)
        d.line([P(ax, ay), P(ex, ey)], fill=c, width=max(1, round(w * S)))
        for q in ((ax, ay), (ex, ey)): d.ellipse([*P(q[0] - w / 2, q[1] - w / 2), *P(q[0] + w / 2, q[1] + w / 2)], fill=c)
if names:
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(lay): d.text(P(mm(p.GetPosition().x), mm(p.GetPosition().y)), p.GetNetname().split('/')[-1][:9], fill='black', font=f, anchor='mm')
        if fp.IsFlipped() == (lay == pcbnew.B_Cu): d.text(P(mm(fp.GetPosition().x), mm(fp.GetPosition().y)), fp.GetReference(), fill='blue', font=f, anchor='mb')
im.save(sys.argv[2])
