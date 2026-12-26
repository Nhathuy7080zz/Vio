"""Hand-drawn copper: the USB pair from J1 through U14 to pads 54/55, and its ground stitching. S layer x1 y1 x2 y2 w / V x y size"""
DM, DP = '/MCU and USB/USB_D-', '/MCU and USB/USB_D+'; W = 0.23
def poly(net, lay, pts, w=W): return [('S', net, lay, *a, *b, w) for a, b in zip(pts, pts[1:])]
PRE = (poly(DM, 3, [(21.9, 7.7), (21.9, 9.9), (21.95, 9.95), (21.95, 14.85), (21.05, 15.75), (20.9, 15.75)]) + poly(DM, 3, [(22.9, 7.7), (22.9, 8.85), (21.9, 8.85)], 0.2)
     + poly(DP, 3, [(23.4, 7.7), (23.4, 9.0), (23.85, 9.45), (23.85, 13.4), (22.33, 14.92), (22.33, 15.01), (21.3, 16.04), (21.3, 16.35)]) + poly(DP, 3, [(22.4, 7.7), (22.4, 6.62), (23.4, 6.62), (23.4, 7.7)], 0.2)
     + [('V', DM, 20.9, 15.75, 0), ('V', DP, 21.3, 16.35, 0), ('V', DM, 10.8, 17.1, 0), ('V', DP, 11.6, 17.1, 0)]
     + poly(DM, 0, [(20.9, 15.75), (20.68, 15.97), (11.1, 15.97), (10.8, 16.27), (10.8, 17.1)]) + poly(DP, 0, [(21.3, 16.35), (11.85, 16.35), (11.6, 16.6), (11.6, 17.1)])
     + poly(DM, 3, [(10.8, 17.1), (10.8, 18.2)]) + poly(DP, 3, [(11.6, 17.1), (11.6, 18.2)])
     + [('V', 'GND', 10.0, 17.1, 0), ('V', 'GND', 12.4, 17.1, 0), ('V', 'GND', 20.4, 15.2, 0), ('V', 'GND', 22.9, 13.4, 0), ('S', 'GND', 3, 22.9, 12.6, 22.9, 13.4, 0.3)]
     + [('V', 'VBUS', 22.9, 11.05, 0), ('S', 'VBUS', 3, 22.9, 10.2, 22.9, 11.05, 0.3), ('S', 'VBUS', 0, 22.9, 11.05, 21.9, 11.05, 0.4)])
USB_ISLAND = (9.7, 14.92, 21.9, 17.45)   # GND on In1 under the pair
# thermal vias under U1: around the centre sub-pad of pad 41, in the 0.5 mm gaps between sub-pads, never inside one
EP = [(round(9.25 - y, 3), round(22.34 + x, 3)) for x in (-2.2, -1.5, -0.8) for y in (-0.66, 0.04, 0.74) if (x, y) != (-1.5, 0.04)]
PRE += [('V', 'GND', x, y, 0) for x, y in EP]
PRE += [('S', 'GND', 3, 9.25 - y, 22.34 + x0, 9.25 - y, 22.34 + x1, 0.4) for y in (-1.36, 0.04, 1.44) for x0, x1 in ((-2.9, -0.1),)]
PRE += [('S', 'GND', 3, 9.25 + 1.36, 22.34 + x, 9.25 - 1.44, 22.34 + x, 0.4) for x in (-2.9, -1.5, -0.1)]
import json, os
if os.environ.get('EXTRA'): PRE += [tuple(q) for q in json.load(open(os.environ['EXTRA']))]
if os.path.exists(os.environ.get('FARM', 'farm.json')): PRE += [tuple(q) for q in json.load(open(os.environ.get('FARM', 'farm.json')))]
