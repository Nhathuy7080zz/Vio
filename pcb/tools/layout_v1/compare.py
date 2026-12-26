"""Compare two boards: footprints, pads, vias, tracks, areas, board texts. usage: kicad-python compare.py a.kicad_pcb b.kicad_pcb"""
import sys, collections, pcbnew
def items(f):
    b = pcbnew.LoadBoard(f); r = lambda p: (round(p.x / 1e6, 3), round(p.y / 1e6, 3)); D = {k: collections.Counter() for k in ('parts', 'pads', 'vias', 'tracks', 'areas', 'texts')}
    for p in b.GetFootprints():
        D['parts'][p.GetReference(), p.GetValue(), p.GetFPIDAsString(), p.IsFlipped(), r(p.GetPosition()), round(p.GetOrientationDegrees() % 360, 1)] += 1
        for q in p.Pads(): D['pads'][p.GetReference(), q.GetNumber(), q.GetNetname(), r(q.GetPosition()), r(q.GetBoundingBox().GetSize()), r(q.GetDrillSize())] += 1
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA': D['vias'][t.GetNetname(), r(t.GetPosition()), t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()] += 1
        else: D['tracks'][t.GetNetname(), t.GetLayerName(), *sorted((r(t.GetStart()), r(t.GetEnd()))), t.GetWidth()] += 1
    for z in b.Zones(): D['areas'][z.GetNetname(), z.GetLayerSet().FmtHex(), z.GetAssignedPriority(), z.Outline().TotalVertices(), round(z.Outline().Area() / 1e12, 2)] += 1
    for t in b.GetDrawings():
        if t.GetClass() == 'PCB_TEXT': D['texts'][t.GetText(), t.GetLayerName(), r(t.GetPosition())] += 1
    return D
A, B = items(sys.argv[1]), items(sys.argv[2])
for k in A:
    a, b = A[k] - B[k], B[k] - A[k]; print(f'{k}: {sum(A[k].values())} / {sum(B[k].values())}, only in first {sum(a.values())}, only in second {sum(b.values())}')
    for s, c in (('  - ', a), ('  + ', b)): [print(s, x) for x in list(c)[:6]]
