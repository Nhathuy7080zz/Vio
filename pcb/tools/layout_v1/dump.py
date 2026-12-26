import sys, pcbnew
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; o=open(sys.argv[2],'w',encoding='utf8'); r=lambda v: round(v,2)
o.write('Coordinates in mm, KiCad board frame: x right, y DOWN, corner at 0,0, seen from the top side (F.Cu). side=top means F.Cu (faces the battery), side=bottom means B.Cu (faces up, carries the ESP32).\nSeen from the bottom side the picture is mirrored left-right: x_seen = 58 - x.\n\nFOOTPRINTS: ref | value | footprint | side | x y | angle | body box on Fab layer\n   pad number (pin function) net @ x y [size, hole]\n')
for f in sorted(b.GetFootprints(), key=lambda f: (f.GetReference()[0], len(f.GetReference()), f.GetReference())):
    g=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer() in (pcbnew.F_Fab,pcbnew.B_Fab) and s.GetClass()!='PCB_TEXT']
    bx=[r(mm(min(q.GetLeft() for q in g))),r(mm(min(q.GetTop() for q in g))),r(mm(max(q.GetRight() for q in g))),r(mm(max(q.GetBottom() for q in g)))] if g else ''
    p=f.GetPosition(); o.write(f"{f.GetReference()} | {f.GetValue()} | {f.GetFPIDAsString()} | {'bottom' if f.IsFlipped() else 'top'} | {r(mm(p.x))} {r(mm(p.y))} | {f.GetOrientationDegrees():.0f} | {bx}\n")
    for q in f.Pads():
        c=q.GetPosition(); o.write(f"   {q.GetNumber() or 'NPTH'} ({q.GetPinFunction()}) {q.GetNetname()} @ {r(mm(c.x))} {r(mm(c.y))} [{r(mm(q.GetBoundingBox().GetWidth()))}x{r(mm(q.GetBoundingBox().GetHeight()))}{', hole '+str(r(mm(q.GetDrillSize().x))) if q.HasHole() else ''}]\n")
o.write('\nSILKSCREEN TEXT: text | side | x y | angle\n')
for t in list(b.GetDrawings())+[g for f in b.GetFootprints() for g in f.GraphicalItems()]+[f.Reference() for f in b.GetFootprints() if f.Reference().IsVisible()]:
    if t.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS) and t.GetClass() in ('PCB_TEXT','PCB_FIELD'): c=t.GetPosition(); par=t.GetParentFootprint(); o.write(f"{t.GetShownText(True)} | {'bottom' if t.GetLayer()==pcbnew.B_SilkS else 'top'} | {r(mm(c.x))} {r(mm(c.y))} | {t.GetTextAngleDegrees():.0f} | {'in '+par.GetReference() if par else 'board text'}\n")
o.write('\nVIAS: net | x y | diameter drill\n')
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA': o.write(f"{t.GetNetname()} | {r(mm(t.GetPosition().x))} {r(mm(t.GetPosition().y))} | {r(mm(t.GetWidth(pcbnew.F_Cu)))} {r(mm(t.GetDrillValue()))}\n")
o.write('\nTRACKS: net | layer | x1 y1 x2 y2 | width\n')
for t in b.GetTracks():
    if t.GetClass()!='PCB_VIA': o.write(f"{t.GetNetname()} | {b.GetLayerName(t.GetLayer())} | {r(mm(t.GetStart().x))} {r(mm(t.GetStart().y))} {r(mm(t.GetEnd().x))} {r(mm(t.GetEnd().y))} | {r(mm(t.GetWidth()))}\n")
