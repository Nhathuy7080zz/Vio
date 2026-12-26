import colorsys, zlib
FIX = {'GND': (120, 120, 120), '+3V3': (200, 60, 60)}
def col(n):
    s = n.split('/')[-1]
    if s in FIX: return FIX[s]
    h = zlib.crc32(s.encode()) % 360 / 360; return tuple(int(255 * v) for v in colorsys.hls_to_rgb(h, .42, .85))
