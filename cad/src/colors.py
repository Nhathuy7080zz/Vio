"""One colour per printed part, used by Fusion and by every render (no imports, so that it runs in both)."""
BODY, DARK, HEAD = (74, 79, 90), (52, 56, 65), (88, 93, 105)
GOLD, BLACK, STRIP, TRACK = (232, 180, 62), (10, 11, 14), (18, 19, 23), (28, 28, 31)
WHEEL, LIFT, INNER = (196, 200, 208), (206, 209, 216), (62, 66, 76)

PRINTED = dict(chassis=DARK, board_tray=INNER, rear_cover=BODY, battery_lid=BODY, speaker_lid=INNER, neck_yoke=BODY, deck_bar=BODY,
               battery_strip=STRIP, head_front=HEAD, head_rear=HEAD, face_plate=BLACK, aht_lid=INNER, head_journal=INNER,
               disc_left=GOLD, disc_right=GOLD, lift_fork=LIFT, lift_crank=INNER, lift_pin=INNER)
BOUGHT = dict(main_board=(24, 120, 70), lcd=(6, 8, 12), camera=(16, 16, 20), tof=(30, 26, 44), audio=(38, 66, 58), ir_led=(40, 30, 56),
              ir_rx=(34, 22, 26), battery=(96, 104, 120), speaker=(24, 24, 27), mic_gasket=(20, 20, 22))


def color_of(name, fallback=None):
    if name in PRINTED:
        return PRINTED[name]
    if name in BOUGHT:
        return BOUGHT[name]
    if name.startswith("wheel_"):
        return WHEEL
    if name.startswith("track_"):
        return TRACK
    return tuple(fallback or (150, 150, 158))
