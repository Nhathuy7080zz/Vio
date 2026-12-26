"""Dump footprint geometry (courtyards, pads, nets) in local top-view coordinates at angle 0 for its side. usage: kicad-python geom.py board geom.json"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); out = {}
mm = pcbnew.ToMM
for f in b.GetFootprints():
    f.SetOrientationDegrees(0); p0 = f.GetPosition()
    side = 'B' if f.IsFlipped() else 'T'
    f.BuildCourtyardCaches() if hasattr(f, 'BuildCourtyardCaches') else None
    cy = {}
    for l, n in ((pcbnew.F_CrtYd, 'T'), (pcbnew.B_CrtYd, 'B')):
        ps = f.GetCourtyard(l)
        rs = []
        for i in range(ps.OutlineCount()):
            bb = ps.Outline(i).BBox()
            rs.append([round(mm(v), 3) for v in (bb.GetLeft()-p0.x, bb.GetTop()-p0.y, bb.GetRight()-p0.x, bb.GetBottom()-p0.y)])
        cy[n] = rs
    pads = []
    for p in f.Pads():
        q = p.GetPosition(); bb = p.GetBoundingBox()
        pads.append([p.GetNumber(), p.GetNetname(), round(mm(q.x-p0.x), 3), round(mm(q.y-p0.y), 3), round(mm(bb.GetWidth()), 3), round(mm(bb.GetHeight()), 3), 1 if p.HasHole() else 0])
    out[f.GetReference()] = dict(side=side, court=cy, pads=pads, fp=str(f.GetFPID().GetLibItemName()), value=f.GetValue())
json.dump(out, open(sys.argv[2], 'w'))
