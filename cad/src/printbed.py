"""How a part is turned for printing. Pure Python: used inside Fusion and on the host."""
import math

TRACKS = dict(track_left="-Y", track_right="+Y")            # bought dummies in the layout, printed by us


def turner(down):
    """proper rotation that turns the direction `down` ("-Z", "+X" ... or a vector) into -Z"""
    named = {"-Z": lambda x, y, z: (x, y, z), "+Z": lambda x, y, z: (x, -y, -z), "-X": lambda x, y, z: (-z, y, x), "+X": lambda x, y, z: (z, y, -x),
             "-Y": lambda x, y, z: (x, -z, y), "+Y": lambda x, y, z: (x, z, -y)}
    if isinstance(down, str):
        return named[down]
    n = math.sqrt(sum(v * v for v in down))
    a, c = [v / n for v in down], (0.0, 0.0, -1.0)
    v = (a[1] * c[2] - a[2] * c[1], a[2] * c[0] - a[0] * c[2], a[0] * c[1] - a[1] * c[0])      # axis x sin
    cos = sum(p * q for p, q in zip(a, c))
    if cos < -0.999999:
        return named["+Z"]

    def turn(x, y, z):                                       # Rodrigues
        p, k = (x, y, z), sum(q * w for q, w in zip(v, (x, y, z))) / (1 + cos)
        cr = (v[1] * z - v[2] * y, v[2] * x - v[0] * z, v[0] * y - v[1] * x)
        return tuple(p[i] * cos + cr[i] + v[i] * k for i in range(3))
    return turn
