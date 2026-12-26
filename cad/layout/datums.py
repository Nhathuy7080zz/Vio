"""Shared numbers of the Vector-style Vio shell (robot frame, mm) and small helpers for layout.json primitives.
Every module of the layout imports this file: a number that two parts share is written here once."""
import math

# ---------------------------------------------------------------- head
PX, PZ = 59.0, 63.5                   # head pivot, axis along Y, in the middle of the barrel
RB, RS = 20.5, 21.1                   # radius of the head barrel; radius of the socket in the back (gap 0.6 at every tilt)
FX = 75.5                             # face plane X at tilt 0
HW = 25.5                             # half width of the head
HEAD = [-22.0, 0.0, 45.0]
SERVO_DEG = 105.0                     # head servo: direction of the body seen from the shaft (0 = +X, 90 = up)
LIP_DEG = 131.5                       # the back ends here on the barrel (side view angle)
# ---------------------------------------------------------------- layers beside the head, |Y|
CK0, CK1 = 26.1, 28.9                 # cheeks: side walls of the neck, carry head pivot and lift pivot
AR0, AR1 = 29.5, 32.2                 # lift arms
HULL_W = 32.2                         # outer skin of the back; flush with the arms
CK_R, COVER_R = 16.1, 16.4            # cheek disc about the head pivot; edge of the cover round it
DISC_R = 9.0                          # gold disc, ends at |Y| 29.0
# ---------------------------------------------------------------- hull of the back
HULL = [[0, 24], [0, 55, 30], [16, 77.0, 30], [46, 81.2], [70, 84.4], [70, 24]]      # side view, before cuts
HULL_RSIDE = HULL_RPLAN = 11.0          # one radius for the long upper edges and the rear corners: a single smooth surface without a crease
SPLIT_Z = 37.0                        # chassis / rear cover for X 0..45
# ---------------------------------------------------------------- board, battery, speaker
BZ0, BZ1 = 33.0, 34.6                 # board battery face / upper face
CELL = [27.8, 33.8, -25.0, 25.0, 41.6, 75.6]                                          # upright cell 6 x 50 x 34; stays above the USB plug body (Z 39.7)
SPK_C, SPK_TILT = (16.8, 61.3), 22.0  # centre of the speaker front (x, z), it looks backwards and this much upwards
# ---------------------------------------------------------------- drive
FRONT, REAR = (73.0, 17.0), (27.0, 13.0)      # axle x, z; the outer track radius equals the axle height
TY0, TY1 = 24.4, 34.9                 # track |Y|
TT = 2.0                              # track thickness with lugs
# ---------------------------------------------------------------- lift
LP = (50.0, 38.3)                     # lift pivot
R_ARM = 68.0                          # pivot to the middle of the front plate
LIFT = dict(low=-26.0, mid=-2.5, high=20.0)
HORN = (53.0, 14.0)                   # lift servo shaft
R_CRANK, R_HORN = 8.0, 8.0
CRANK_AT_MID, HORN_AT_MID = 208.5, 180.0      # degrees at arm -2.5; four-bar, not a parallelogram
# ---------------------------------------------------------------- neck plate and front bay
DECK_Z0, DECK_Z1 = 39.8, 41.0         # plate under the head, X 57..80
AUDIO_DZ = 1.2                        # audio module and microphone hole raised by this (front motor is 2.5 higher)
DECK_SCREW = (76.6, 21.3)             # |Y| 21.3: screw from the neck plate into a chassis boss, both sides if they fit

def belt(grow=0.0, n=24):
    """outline of the track (closed polyline, side view), moved outwards by grow"""
    (x1, r1), (x0, r0) = FRONT, REAR
    a = math.atan2(r1 - r0, x1 - x0) + math.asin((r1 - r0) / math.hypot(x1 - x0, r1 - r0))       # slope of the upper run
    f = [[x1 + (r1 + grow) * math.cos(t), r1 + (r1 + grow) * math.sin(t)] for t in [math.pi / 2 + a - (math.pi + a) * i / n for i in range(n + 1)]]
    b = [[x0 + (r0 + grow) * math.cos(t), r0 + (r0 + grow) * math.sin(t)] for t in [-math.pi / 2 - (math.pi - a) * i / n for i in range(n + 1)]]
    return f + b
def belt_top(x):
    """height of the upper run of the track at x, between the axles"""
    a = math.atan2(FRONT[1] - REAR[1], FRONT[0] - REAR[0]) + math.asin((FRONT[1] - REAR[1]) / math.hypot(FRONT[0] - REAR[0], FRONT[1] - REAR[1]))
    x0, z0 = REAR[0] - REAR[1] * math.sin(a), REAR[1] + REAR[1] * math.cos(a)
    return z0 + (x - x0) * math.tan(a)
def polar(r, deg): return [PX + r * math.cos(math.radians(deg)), PZ + r * math.sin(math.radians(deg))]
