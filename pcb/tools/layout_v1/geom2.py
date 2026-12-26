"""Add the exact copper pads to geom.json. usage: kicad-python geom2.py board   (reads geom.json, writes geom2.json)"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; g = json.load(open('geom.json'))
for f in b.GetFootprints():
    f.SetOrientationDegrees(0); p0 = f.GetPosition(); L = []
    for p in f.Pads():
        cu = [l for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)]
        q = p.GetPosition(); bb = p.GetBoundingBox(); d = p.GetDrillSize()
        L.append(dict(n=p.GetNumber(), net=p.GetNetname(), x=round(mm(q.x-p0.x), 4), y=round(mm(q.y-p0.y), 4), w=round(mm(bb.GetWidth()), 4), h=round(mm(bb.GetHeight()), 4),
             lay='A' if p.HasHole() else ('T' if pcbnew.F_Cu in cu else 'B' if cu else '-'), dx=round(mm(d.x), 3), dy=round(mm(d.y), 3), np=int(p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH), shape=int(p.GetShape())))
    g[f.GetReference()]['cu'] = L
json.dump(g, open('geom2.json', 'w'))
