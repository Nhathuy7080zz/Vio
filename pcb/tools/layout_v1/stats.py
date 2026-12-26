import sys, collections, pcbnew
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; T=list(b.GetTracks()); V=[t for t in T if t.GetClass()=='PCB_VIA']; S=[t for t in T if t.GetClass()!='PCB_VIA']
print('footprints',len(b.GetFootprints()),'nets',b.GetNetCount()-1,'zones',len(b.Zones()),'vias',len(V),collections.Counter((round(mm(v.GetWidth(pcbnew.F_Cu)),2),round(mm(v.GetDrillValue()),2)) for v in V))
print('GND vias',sum(v.GetNetname()=='GND' for v in V),'3V3 vias',sum(v.GetNetname()=='+3V3' for v in V))
L=collections.Counter()
for s in S: L[b.GetLayerName(s.GetLayer())]+=mm(s.GetLength())
print('track mm',{k:round(v) for k,v in L.items()},round(sum(L.values())),'min width',min(mm(s.GetWidth()) for s in S))
for n in ('/MCU and USB/USB_D+','/MCU and USB/USB_D-'):
    c=collections.Counter()
    for s in S:
        if s.GetNetname()==n: c[b.GetLayerName(s.GetLayer()),round(mm(s.GetWidth()),2)]+=mm(s.GetLength())
    print(n,{str(k):round(v,2) for k,v in c.items()},round(sum(c.values()),2))
fp=collections.Counter('bottom' if f.IsFlipped() else 'top' for f in b.GetFootprints()); print(fp)
h=collections.Counter()
for f in b.GetFootprints():
    for p in f.Pads():
        if p.HasHole(): h[round(mm(p.GetDrillSize().x),2),round(mm(p.GetDrillSize().y),2),'NPTH' if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH else 'PTH']+=1
print(dict(h))
