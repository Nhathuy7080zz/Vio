"""Dump copper polygons of the power nets. usage: kicad-python irdump.py board out.json"""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; NETS = 'BAT+ BAT- VSYS VSW +5V_S 5V_S_BOOST +5V_L 3V3_BUCK +3V3 VIN5 VBUS'.split(); out = {}
for k in NETS:
    d = dict(poly={}, vias=[], pads={})
    for i, lay in enumerate((pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)):
        P = pcbnew.SHAPE_POLY_SET()
        for z in b.Zones():
            if z.GetNetname().split('/')[-1] == k and z.IsOnLayer(lay): P.BooleanAdd(z.GetFilledPolysList(lay))
        for t in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads()]:
            if t.GetNetname().split('/')[-1] == k and t.IsOnLayer(lay): Q = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(Q, lay, 0, 5000, pcbnew.ERROR_INSIDE); P.BooleanAdd(Q)
        L = []
        for o in range(P.OutlineCount()):
            c = lambda s: [(mm(s.CPoint(j).x), mm(s.CPoint(j).y)) for j in range(s.PointCount())]
            L.append([c(P.Outline(o))] + [c(P.Hole(o, h)) for h in range(P.HoleCount(o))])
        d['poly'][i] = L
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' and t.GetNetname().split('/')[-1] == k: d['vias'].append((mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetDrillValue())))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname().split('/')[-1] == k:
                q = p.GetPosition(); d['pads'].setdefault(f.GetReference() + '.' + p.GetNumber(), []).append((mm(q.x), mm(q.y), 9 if p.HasHole() else 0 if p.IsOnLayer(pcbnew.F_Cu) else 3))
                if p.HasHole(): d['vias'].append((mm(q.x), mm(q.y), mm(p.GetDrillSize().x)))
    out[k] = d
json.dump(out, open(sys.argv[2], 'w'))
