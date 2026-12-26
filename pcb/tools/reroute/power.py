"""Strip the old copper, nudge a few passives, draw the power copper by hand.
usage: kicad-python power.py in.kicad_pcb out.kicad_pcb"""
import sys, pcbnew
from pcbnew import FromMM as mm, ToMM, VECTOR2I
F, I1, I2, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
b = pcbnew.LoadBoard(sys.argv[1])
for t in list(b.GetTracks()): b.Delete(t)
for z in list(b.Zones()): b.Delete(z)
NET = {n.GetNetname().split('/')[-1]: n for n in b.GetNetInfo().NetsByNetcode().values()}
V = lambda x, y: VECTOR2I(mm(round(x, 3)), mm(round(y, 3)))

# small passives only, millimetres
NUDGE = {'C10': (0, -.3), 'R58': (0, .3), 'C12': (-.1, 0), 'C45': (0, -1.12), 'R47': (0, .3), 'C37': (-.45, 0)}
for r, (dx, dy) in NUDGE.items():
    f = b.FindFootprintByReference(r); p = f.GetPosition(); f.SetPosition(VECTOR2I(p.x + mm(dx), p.y + mm(dy)))

R = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
# net, layer, shapes (joined), thermal spoke
Z = [
 # In1: horizontal power bands, everything else on this layer is the +3V3 plane
 ('VIN5', I1, [R(9.8, .45, 47.6, 1.7), R(9.8, .45, 13.95, 10.2), R(32.3, .45, 33.65, 7.4)]),
 ('VIN5', I1, [[(32.25, 15.4), (33.5, 15.4), (33.5, 25.3), (31.4, 27.4), (31.4, 29.4), (30.4, 29.4), (30.4, 26.5), (32.25, 24.65)]]),
 ('VBUS', I1, [R(17.2, 8.6, 25.6, 10.3)]),
 ('+5V_S', I1, [R(8.4, 4.7, 9.6, 11.75), R(8.4, 10.5, 25.05, 11.75)]),
 ('+5V_S', I1, [R(27.2, 15.45, 32.0, 16.4), R(27.2, 15.45, 29.65, 25.2), R(27.2, 18.95, 32.0, 19.7), R(23.0, 23.7, 29.65, 25.2), R(23.0, 23.7, 24.5, 27.4)]),
 ('VSW', I1, [R(14.15, 13.0, 55.2, 15.0), R(14.15, 11.95, 21.9, 15.0), R(52.6, 8.6, 55.2, 15.0)]),
 ('BAT+', I1, [R(35.4, 4.1, 46.6, 6.0), R(35.4, 4.1, 37.3, 8.7), R(44.4, 4.1, 46.6, 7.4)]),
 ('+5V_L', I1, [R(36.0, 21.6, 38.5, 25.4), R(36.0, 22.6, 44.6, 25.4)]),
 # F.Cu
 ('VBUS', F, [R(14.58, 8.55, 17.9, 10.35), R(14.58, 9.78, 25.55, 10.35), R(21.32, 9.78, 22.4, 11.53)]),
 ('VIN5', F, [R(9.95, 8.05, 14.0, 9.3), R(10.58, 8.05, 14.0, 10.35)]),
 ('VIN5', F, [R(45.04, .4, 47.54, 3.07)]),
 ('VIN5', F, [R(32.0, 5.36, 33.65, 9.55), R(32.65, 5.36, 33.2, 10.3)]),
 ('VIN5', F, [R(32.15, 12.15, 33.15, 18.2)]),
 ('VIN5', F, [R(28.56, 27.3, 31.35, 29.85)]),
 ('BAT+', F, [[(32.3, .42), (35.0, .42), (35.0, 6.4), (35.5, 6.9), (37.25, 6.9), (37.25, 8.7), (35.5, 8.7), (33.8, 7.0), (33.8, 2.35), (32.3, 2.35)]]),
 ('BAT+', F, [R(44.5, 6.0, 46.52, 7.96)]),
 ('BAT-', F, [R(38.0, 6.9, 39.75, 8.7), R(39.1, 7.0, 40.35, 12.65), R(39.1, 11.6, 43.1, 12.65), R(42.1, 10.95, 45.77, 12.12), R(43.25, 10.95, 44.15, 15.9), R(43.25, 14.76, 45.77, 15.9)]),
 ('PROT_D', F, [R(46.0, 10.3, 49.75, 14.65), R(44.3, 10.3, 51.5, 10.85), R(44.3, 14.1, 51.5, 14.62)]),
 ('VSYS', F, [[(49.0, 1.27), (52.3, 1.27), (52.3, 4.4), (53.4, 5.5), (55.08, 5.5), (55.08, 7.81), (52.6, 7.81), (52.3, 7.4), (46.92, 7.4), (46.92, 6.3), (48.3, 6.3), (49.0, 5.6)]]),
 ('5V_S_BOOST', F, [R(3.59, .38, 7.8, 1.68), R(5.85, .38, 6.75, 3.75)]),
 ('+5V_S', F, [R(3.59, 4.73, 9.45, 5.7), R(3.59, 4.73, 6.99, 6.12)]),
 ('+5V_S', F, [R(24.35, 10.55, 25.05, 13.4), R(21.65, 12.15, 25.05, 12.85), R(20.9, 12.94, 22.3, 13.6), R(21.65, 12.15, 22.3, 13.6), R(24.35, 12.15, 31.86, 13.4), R(29.7, 12.15, 31.86, 16.35)]),
 ('3V3_BUCK', F, [R(36.15, 12.2, 38.85, 14.83), R(36.15, 13.32, 40.36, 14.32)]),
 ('+3V3', F, [R(35.32, 15.13, 38.6, 16.9), R(36.32, 15.13, 37.49, 18.62), R(35.32, 11.95, 35.95, 16.0), R(33.4, 11.7, 35.95, 12.85)]),
 ('VSW', F, [R(18.82, 18.6, 21.6, 20.5), R(18.82, 19.77, 23.2, 20.16)]),
 ('DOCK_5V', F, [R(25.47, 32.02, 30.36, 33.62), R(28.56, 31.35, 30.36, 33.85)]),
 # B.Cu
 ('VBUS', B, [R(19.3, 8.6, 20.75, 10.35), R(19.3, 9.45, 21.45, 10.35), R(19.9, 7.0, 20.5, 10.35)]),
 ('VBUS', B, [R(24.4, 9.6, 25.6, 10.2), R(24.8, 7.0, 25.4, 10.2)]),
 ('VIN5', B, [R(10.2, 1.8, 13.05, 4.35)]),
 ('5V_S_BOOST', B, [R(3.78, 1.56, 8.43, 3.28), R(5.85, .55, 7.8, 3.7)]),
 ('+5V_S', B, [R(22.99, 25.94, 24.49, 30.9), R(22.99, 28.54, 25.62, 30.93)]),
 ('VSW', B, [R(10.76, 9.59, 17.6, 11.74), R(14.1, 9.59, 17.6, 12.65), R(8.69, 10.54, 11.0, 11.6), R(8.12, 8.43, 8.72, 11.2), R(8.12, 10.54, 9.87, 11.99)]),
 ('VSW', B, [R(19.5, 12.05, 21.5, 14.5), R(20.3, 12.05, 21.5, 19.45), R(20.3, 17.7, 21.91, 18.7)]),
 ('VSW', B, [R(52.6, 8.6, 55.16, 19.6), R(51.59, 18.62, 55.16, 20.2)]),
 ('3V3_BUCK', B, [R(36.25, 12.23, 42.59, 15.32), R(39.71, 10.63, 40.88, 13.5), R(34.74, 14.3, 37.2, 15.32), R(34.74, 14.3, 36.2, 16.38)]),
 ('+5V_L', B, [R(45.27, 19.86, 46.45, 24.51), R(44.73, 22.71, 47.23, 24.51), R(43.88, 23.45, 45.5, 25.4)]),
 ('+5V_L', B, [R(36.0, 21.54, 37.73, 25.11), R(36.0, 23.66, 38.03, 25.11), R(36.0, 21.54, 40.52, 21.94)]),
 ('U8_SW', B, [R(37.09, 17.02, 42.59, 19.17), R(40.7, 18.5, 41.72, 21.28), R(38.52, 20.88, 41.72, 21.28)]),
 ('U9_SW', B, [R(48.91, 12.03, 51.06, 17.53), R(50.8, 16.9, 51.44, 21.12), R(49.32, 20.52, 51.44, 21.12), R(49.32, 20.52, 50.65, 23.2), R(48.73, 22.71, 51.23, 24.51)]),
 ('U10_SW', B, [R(10.76, 5.74, 16.26, 7.89), R(7.17, 7.62, 11.5, 8.28), R(7.17, 6.15, 7.77, 8.28), R(3.78, 5.56, 5.58, 8.06), R(4.5, 6.15, 7.77, 7.47)]),
 ('+1V2_CAM', B, [R(36.75, 31.3, 45.05, 32.65), R(43.05, 31.3, 48.4, 32.65)]),
 ('AUD_3V3', B, [R(53.88, 25.92, 57.2, 26.95), R(53.88, 24.17, 55.1, 27.66)]),
]
VS, VL = (.45, .2), (.6, .3)
vias = []
def row(net, size, *pts): vias.extend((net, x, y, size) for x, y in pts)
row('VIN5', VL, (13.6, 8.35), (13.6, 9.0)); row('VIN5', VS, (10.2, 8.35), (10.2, 8.95))
row('VIN5', VL, (10.6, 2.15), (11.3, 2.15), (12.0, 2.15), (12.7, 2.15)); row('VIN5', VL, (45.2, .75), (45.9, .75), (46.6, .75), (47.3, .75))
row('VIN5', VL, (33.3, 5.7), (33.3, 6.35), (33.3, 7.0)); row('VIN5', VS, (32.6, 15.75), (32.6, 16.35), (32.6, 16.95), (32.6, 17.55)); row('VIN5', VL, (30.9, 27.65), (30.9, 28.35), (30.9, 29.05))
row('VIN5', VS, (17.55, 1.2), (28.1, 1.2))
row('VBUS', VS, (19.5, 10.05), (20.05, 10.05), (20.6, 10.05), (21.15, 10.05), (24.7, 9.9), (25.25, 9.9), (22.9, 11.2)); row('VBUS', VL, (17.5, 8.95), (17.5, 9.6))
row('+5V_S', VS, (8.8, 4.95), (9.25, 4.95), (8.8, 5.45), (9.25, 5.45)); row('+5V_S', VL, (24.7, 10.85), (24.7, 11.5), (30.1, 15.95), (30.8, 15.95), (31.5, 15.95))
row('VSW', VL, (14.4, 12.35), (15.1, 12.35), (15.8, 12.35), (16.5, 12.35), (17.2, 12.35)); row('VSW', VL, (19.85, 12.4), (20.5, 12.4), (21.15, 12.4), (19.85, 13.1), (19.85, 13.8))
row('VSW', VL, (20.65, 19.05), (21.3, 19.05)); row('VSW', VL, (53.32, 18.25))
row('BAT+', VL, (44.85, 6.35), (45.5, 6.35), (46.15, 6.35), (44.85, 7.0), (45.5, 7.0), (46.15, 7.0)); row('BAT+', VL, (33.5, 1.4))
row('BAT-', VS, (43.7, 11.75))
row('+5V_L', VL, (44.2, 23.8), (44.2, 24.45), (44.2, 25.1), (36.35, 21.95), (36.35, 22.6), (36.35, 23.25), (36.35, 23.9), (36.35, 24.55))
row('3V3_BUCK', VL, (36.6, 12.55), (37.25, 12.55), (37.9, 12.55), (38.55, 12.55)); row('+3V3', VL, (36.65, 16.5), (37.35, 16.5), (38.05, 16.5))
row('5V_S_BOOST', VL, (6.27, 2.05), (6.27, 2.7), (6.27, 3.35), (7.45, .9), (7.45, 1.55)); row('U8_SW', VL, (41.2, 19.55))
# ground vias of the protection switches, in one column between L1's pads
row('GND', VL, (51.95, 11.225), (51.95, 11.875), (51.95, 13.25), (51.95, 13.9), (51.95, 15.015), (51.95, 15.665))
GQ = [(50.763, y) for y in (11.225, 11.875, 15.015, 15.665)]
for n, x, y, (d, h) in vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNet(NET[n]); b.Add(v)

def tr(net, lay, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(mm(w)); t.SetLayer(lay); t.SetNet(NET[net]); b.Add(t)
# 5 V input from the dock: 0.2 mm neck between two motor wire pads, wide on both sides
tr('VIN5', F, .2, (32.99, 9.9), (32.99, 12.4))
tr('VIN5', F, .3, (20.747, 2.23), (20.747, 1.5), (20.447, 1.2), (17.55, 1.2)); tr('VIN5', F, .3, (25.02, 2.58), (25.02, 1.5), (25.32, 1.2), (28.1, 1.2), (28.775, 1.2))   # no via under the USB shell
tr('VBUS', F, .4, (22.9, 10.05), (22.9, 11.2)); tr('VBUS', B, .4, (22.9, 10.062), (22.9, 11.2))
tr('BAT+', B, .4, (32.523, 1.4), (33.5, 1.4)); tr('VSW', F, .6, (52.04, 18.44), (53.13, 18.44), (53.32, 18.25))
tr('U8_SW', F, .4, (39.84, 19.983), (40.767, 19.983), (41.2, 19.55))
for x, y in GQ: tr('GND', F, .3, (x, y), (51.95, y))
# battery protection gates
tr('PROT_OC', F, .15, (50.763, 12.525), (52.5, 12.525), (52.8, 12.825), (52.8, 16.015), (52.5, 16.315), (50.763, 16.315)); tr('PROT_OC', F, .15, (50.763, 16.315), (49.785, 16.315), (49.2, 16.9), (47.5, 16.9))
tr('PROT_OC', B, .15, (47.5, 16.9), (47.5, 14.62), (47.2, 14.32), (46.428, 14.32)); tr('PROT_OD', F, .15, (45.038, 16.315), (48.1, 16.315))
tr('PROT_OD', B, .15, (48.1, 16.315), (48.1, 12.72), (47.8, 12.42), (46.428, 12.42)); tr('PROT_OD', F, .15, (45.038, 12.525), (46.0, 12.525), (46.45, 12.075), (46.45, 11.75)); tr('PROT_OD', B, .15, (46.45, 11.75), (46.45, 12.42))
for n, x, y in (('PROT_OC', 47.5, 16.9), ('PROT_OD', 48.1, 16.315), ('PROT_OD', 46.45, 11.75)):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(.45)); v.SetDrill(mm(.2)); v.SetNet(NET[n]); b.Add(v)
# USB pair: 0.23 mm wide, 0.15 mm gap, over an In1 ground island where it runs on F.Cu
DM, DP, W = 'USB_D-', 'USB_D+', .23
tr(DM, B, W, (21.9, 7.695), (21.9, 10.0), (21.95, 10.05), (21.95, 13.36), (22.6, 14.02), (22.6, 14.9)); tr(DM, B, .2, (22.9, 7.695), (22.9, 8.65), (22.7, 8.85), (21.9, 8.85))
tr(DP, B, W, (23.4, 7.695), (23.4, 9.2), (23.85, 9.65), (23.85, 13.36), (23.2, 14.02), (23.2, 14.9)); tr(DP, B, .2, (22.4, 7.695), (22.4, 6.8), (22.6, 6.6), (23.2, 6.6), (23.4, 6.8), (23.4, 7.695))
tr(DM, F, W, (22.6, 14.9), (22.6, 15.1), (21.86, 15.85), (11.65, 15.85), (10.8, 16.7), (10.8, 17.1)); tr(DP, F, W, (23.2, 14.9), (23.2, 15.06), (22.02, 16.23), (11.85, 16.23), (11.6, 16.48), (11.6, 17.1))
tr(DM, B, W, (10.8, 17.1), (10.8, 18.24)); tr(DP, B, W, (11.6, 17.1), (11.6, 18.24))
for n, x, y in ((DM, 22.6, 14.9), (DP, 23.2, 14.9), (DM, 10.8, 17.1), (DP, 11.6, 17.1), ('GND', 10.0, 17.1), ('GND', 12.4, 17.1)):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(.45)); v.SetDrill(mm(.2)); v.SetNet(NET[n]); b.Add(v)
ISLAND = R(9.65, 15.2, 22.4, 17.45)
# thermal vias and copper cross under U1: between the sub-pads of pad 41, never inside one
for x in (-2.2, -1.5, -.8):
    for y in (-.66, .04, .74):
        if (x, y) != (-1.5, .04): v = pcbnew.PCB_VIA(b); v.SetPosition(V(9.25 - y, 22.34 + x)); v.SetWidth(mm(.45)); v.SetDrill(mm(.2)); v.SetNet(NET['GND']); b.Add(v)
for y in (-1.36, .04, 1.44): tr('GND', B, .4, (9.25 - y, 22.34 - 2.9), (9.25 - y, 22.34 - .1))
for x in (-2.9, -1.5, -.1): tr('GND', B, .4, (9.25 + 1.36, 22.34 + x), (9.25 - 1.44, 22.34 + x))

def union(shapes):
    P = pcbnew.SHAPE_POLY_SET()
    for s in shapes:
        Q = pcbnew.SHAPE_POLY_SET(); Q.NewOutline(); [Q.Append(mm(x), mm(y)) for x, y in s]; P.BooleanAdd(Q)
    P.Simplify(); return P
def zone(net, lay, P, prio, clr=.15, spoke=.3, gap=.2, minw=.2, i=0, chamfer=.3, name=None):
    z = pcbnew.ZONE(b); z.SetLayer(lay); z.SetNet(NET[net]); z.SetAssignedPriority(prio); o = z.Outline(); o.NewOutline(); c = P.Outline(i)
    for k in range(c.PointCount()): o.Append(c.CPoint(k).x, c.CPoint(k).y)
    z.SetLocalClearance(mm(clr)); z.SetMinThickness(mm(minw)); z.SetThermalReliefGap(mm(gap)); z.SetThermalReliefSpokeWidth(mm(spoke)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    if chamfer: z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_CHAMFER); z.SetCornerRadius(mm(chamfer))
    z.SetZoneName(name or f'{net} {b.GetLayerName(lay)}'); b.Add(z)
FULL = union([R(.3, .3, 57.7, 38.7)])
zone('GND', I2, FULL, 0, minw=.25, name='GND plane'); zone('+3V3', I1, FULL, 0, minw=.25, name='+3V3 plane'); zone('GND', F, FULL, 0, clr=.2, name='GND pour F.Cu'); zone('GND', B, FULL, 0, clr=.2, name='GND pour B.Cu')
zone('GND', I1, union([ISLAND]), 90, name='GND under USB pair')
for k, (net, lay, shapes) in enumerate(Z):
    P = union(shapes)
    if P.OutlineCount() != 1: print('split', net, lay, P.OutlineCount())
    for i in range(P.OutlineCount()): zone(net, lay, P, 20 + k, spoke=.6 if net not in ('+1V2_CAM', 'AUD_3V3') else .4, i=i, chamfer=.25)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b); print('vias', sum(t.GetClass() == 'PCB_VIA' for t in b.GetTracks()), 'zones', len(b.Zones()))
