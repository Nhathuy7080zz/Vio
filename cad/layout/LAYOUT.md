# Vio inner layout (Step 3, round 5: the shape of Anki Vector)

Robot frame, mm: X forward from the rear wall, Y left, Z up from the floor.

| File | Holds |
|---|---|
| `datums.py` | every number that two parts share |
| `make_layout.py` | body: hardware, wires, chassis, covers, wheels, tracks, assembly, keep-outs; writes `layout.json` (`--out <file>` for a private copy, `--no-head` without the head) |
| `parts_head.py` | head, neck, lift, camera cable; called by `make_layout.py` |
| `layout.py` | builds the solids in build123d, moves head and lift |
| `check_layout.py`, `extra_checks.py`, `fastgeo.py` | prove it, part by part (`--part`, `--only`); the last output is `check_output.txt` |

Nothing here was tested on real parts. The bought parts are modelled from shop data and photos.

## Shape and decisions of the body
| Item | Value |
|---|---|
| Back | As high as the head. Side view `HULL`: rear wall, two arcs r 30, roof rising forward to the lip at 128 deg over the head axis. Long edges r 9.5, rear corners r 17, skin 2.0 |
| Gap to the head | Socket r 21.1 about the head axis (barrel 20.5): 0.6 at every tilt. It ends at 186 deg left of the middle (camera cable and wires hang down there) and at 205 deg on the right (room for the battery plug pair) |
| Size | L 113.5 / 121.5 / 118.2 (lift low / middle / high), W 69.8, H 84.0; highest point of the head travel 85.3. About 262 g (estimate), centre of mass X 47, Z 37, at least 20 inside the track contact in every pose |
| Side edge | r 16.4 round the cheek disc, then r 6.3 round the arm hub, with a closed 1.6 rim behind it |
| Lower edge | Straight line parallel to the upper run of the track, 1.4 above it, to X 46; the foot of the cheek carries it on |
| Chest | Rounded front (edges r 4.5, crest r 7, slope r 9), wall 2.0, open on top from X 57 to 78. The neck plate closes it, its seam lies behind the crest |
| Split | Chassis / rear cover at Z 37.0, one line round the back |
| Dark strip | `battery_strip` 26 x 11.5, glued into `battery_lid`. The lid is larger than the strip, because the cell (50 wide) must pass: 16 x 54, 0.2 seam, body colour |
| Wheels | Front r 15 (track 17), rear r 11 (track 13), rim, recessed face, hub |

### Battery
- The cell stands upright behind the head, X 27.8..33.8, Z **41.6..75.6** (0.9 higher than planned: the 7 mm body of a USB plug passes under its right end). 0.5 around it, 1.0 for swelling plus 0.5 of soft foam in front, 0.6 above.
- 15.3 to the antenna in every direction (Espressif: 15). This replaces the old rule "no battery in X 0..13".
- J12 is behind the right cheek once the neck is mounted. So a **short XH 2-pin extension lead** stays plugged in J12, and an inline plug pair lies in the free room under the socket (X 37..43, Y -20..-2, Z 41.8..48). The bay has an opening of 8 x 10 at its lower right front corner for it.
- To change the cell: undo one screw, lift the lid, pull the cell up on its lead, pull the plug pair up after it and part it outside. Nothing else comes off.
- The thermistor is taped to the front face of the cell near its top right end; the socket wall has a pocket for it.

### Speaker
Glued into `speaker_lid`, which is one part: rear wall and floor of the battery bay with the sealed chamber on its back. 3.6 cm3 net behind the speaker (target 3.0). It looks backwards and 22 deg up. A duct in the cover (23 x 23, floor at 45 deg) leads to 5 slots on the rear slope, about 150 mm2 open. 13.3 to the antenna (it was 12.7), nothing of it in X 0..13.

### USB, switch, buttons
- USB-C: tunnel 13.5 x 7.7 in the right side, split at Z 37. A 0.8 blind at the board edge hides the board; the plug body stops 1.1 from the board edge.
- Power switch in the floor, slot 8.4 long, centred on the switch (X 48.35).
- **BOOT and RESET have no holes.** Both are reached with the rear cover off (2 screws); USB can stay plugged. They are only needed for flashing and recovery.

### Drive
The left track is driven by the front wheel, the right track by the rear wheel, and the wheels have different sizes. Pitch radius = wheel radius + half the track:

| | Front wheel (left track) | Rear wheel (right track) |
|---|---:|---:|
| Pitch radius | 16.0 | 12.0 |
| Path per turn | 100.5 | 75.4 |
| Encoder counts per mm (1400 per turn) | 13.9 | 18.6 |
| Speed without load at 3.7 V (185 rpm) | 310 mm/s | 232 mm/s |
| Turns for 150 mm/s (patrol) | 90 rpm | 119 rpm |

**Step 4 must scale the two encoders separately: the right motor turns 1.333 times as fast as the left one for the same track speed.** Both sides reach the patrol speed; the common top speed falls from 280 to 232 mm/s.

Print the tracks 2.5 % shorter than the loop round the wheels (inner length 174.4, print 170.0), so that they sit with some tension. Tread as before: lugs 0.8 high, pitch 6, centre rib 2.4 x 1.2 in a 3.2 wheel groove (described in `TREAD`, not modelled). The driven wheels get a drop of glue on the D shaft.

### Moved against ROUND5.md
| Part | Change | Reason |
|---|---|---|
| Cell | +0.9 in Z | USB plug body below it |
| Speaker | (16.8, 61.3) instead of (15.5, 60.5) | 13.3 to the antenna, nothing in X 0..13 |
| ToF | 0.7 back, 1.8 down | the rounded chest is lower there. The 4 deg are set by two ribs in FRONT of the ears, not behind them: from behind the module could not be put in |
| Front cliff sensors | X 80.8 (was 82.3) | no thin strip at the chin |
| Dock screws | X 16.0 (was 17.0) | 0.7 to the encoder of the rear motor |
| Dock magnets | Z 19.2 (was 13.5) | lowest flat place of the rounded rear wall; no dock exists yet |
| Board posts | both on the chassis | `board_tray` only clamps the lift servo and holds the audio module; the front motor now slides in from behind under the post |

## Assembly (the order the sweeps check, texts in `layout.json`)
1. Chassis: magnets from inside, dock screws with washers and ring lugs from below.
2. Rear motor lowered 10 to the middle, out to its wall. Front motor lowered 16.6 behind its place, forward under the board post, out to its wall. Screws from outside.
3. Cliff sensors from below; lift servo with horn, then the switch (glue).
4. `board_tray`, 3 screws.
5. ToF down behind the chest and forward along its slope until the ears touch the ribs, glue. Mic tube, audio module with double-sided tape on the plate of the tray.
6. Solder all wires to the board, plug J2..J5. Board nose up 5 deg and 1.5 forward, into the rear tongues, lay the nose down.
7. Extension lead into J12, power switch off.
8. Neck, head and pushrod: see the section of the head.
9. Bench: speaker into `speaker_lid` (airtight), wires out through the hole, seal it; strip into the battery lid.
10. `speaker_lid` into the rear cover from below, 2 screws.
11. Rear cover from behind and above; the last 3 mm straight forward, so that its two tongues slide under the noses of the chassis. 2 side screws. The tongues keep the lip at the head.
12. Join the cell, tape the thermistor on, plug pair and cell into the bay, foam, lid, 1 screw.
13. Wheels, lift fork, tracks.

## Screws of the body to buy (not in the BOM, black)
| Screw | Qty | Where |
|---|---:|---|
| M1.6x3 machine | 4 | motors |
| M2x5 self-tapping | 8 | tray 3, `speaker_lid` 2, rear cover 2, battery lid 1 |
| M2x12 | 2 | idler axles |
| M3x4 pan head steel | 2 | dock contacts, each with washer and ring lug |

Also: XH 2-pin extension lead of about 80 (or two XH plugs and wire), 2 magnets 5x2, soft tube 4.4 outside for the microphone, foam 1 mm, double-sided tape, glue.

## Printing
| Part | Face on the bed | Note |
|---|---|---|
| chassis | floor | support under the two fenders and in the open belly |
| rear_cover | split face Z 37 | brim (245 mm2 contact); support inside, reached from the open bottom; the duct is emptied through its 23 x 23 mouth |
| speaker_lid | floor | support under the chamber; the chamber itself bridges 5 mm |
| battery_lid, battery_strip | flat underside | none |
| board_tray | underside | a little under the step over the motor |
| wheels | inner face | none; the groove bridges 3.2 |
| tracks | side | TPU 95A |

## Reasons for the exceptions of the body
They stand in `exceptions` of `layout.json`; the check prints them all.

| Where | Value | Reason |
|---|---:|---|
| Skin in front of the dock magnets | 0.7 | they must be near the dock, no load |
| Web between motor shaft hole and M1.6 screw head, both motors | 0.5 | given by the motor (holes 9.0 apart) |
| Blind at the USB socket, chassis and cover | 0.8 | the plug body must come within about 1 of the board edge; no load |
| Plastic between dock screw and the hollow under the encoder | 0.65 | 1.5 high, low load |
| Above the pilot hole of the neck yoke screw | 0.75 | the neck plate lies on it |
| `battery_strip` | 1.0 at the rear edge, 0.65 beside the screw head | decoration, glued flat |
| Fit ToF | 0 | pushed against its ribs, glued |
| Fit mic tube | 0.15 | soft tube |
| Fit speaker | 0.1 behind | rests on three pegs, glued |
| Fit magnets | 0.1 | exact bought size, glued |
| Cover on chassis, `speaker_lid` in cover, neck plate at the chest | 0.1 to 0.2 | lie on each other and are screwed, 0.2 seams |
| Seen from outside | up to 4 mm2 each, speaker wire 14 | USB socket, plug corner and black wire behind the open USB window; black wires and one corner of the cell in the 2 mm gap over the neck plate. Buy black wire, blacken the plugs J4 and J12, black tape on the cell corner |

## State of the checks (body parts, private copy of the joint layout, 2026-12-26 morning)
Pass for chassis, board_tray, rear_cover, battery_lid, battery_strip, speaker_lid, wheels and tracks: interference, clearance over the whole head and lift travel, fits, wall thickness, screws, wire ends, keep-outs, insertion sweeps with driver access, 1.76 thick board, cell out from above. Not run by the owner of the body: the complete run in one go with `check_output.txt` (the file still shows the old layout), slicing.

## Open in the body
1. Nothing was printed or sliced yet in this shape. The cover touches the bed with only 251 mm2 (rim) and about 200 mm2 of overhang lies in the duct and in the narrow shoulders beside the lid; both are small bridges (3 to 5 mm) or reached through the duct mouth.
2. The left edge of the audio module stands only in a groove, the rest hangs on tape. It clears the motor by 0.55 and the neck plate by 0.4.
3. The three doubtful bought sizes for this layout: side lead exit of the cell, height of the USB plug body (7.0 assumed), ToF board with its ears. Measure them first, then the servos, motors, audio module, switch and speaker.
4. The inline battery plug pair is a guess of 8 x 6 x 18. A bigger pair does not pass the 8 x 8 corner opening.
5. The hooks of the rear cover are 1.8 to 3 wide PETG noses. They only stop the lip from lifting; do not pull there.

<!-- HEAD: section "Head, neck and lift" goes below this line -->
