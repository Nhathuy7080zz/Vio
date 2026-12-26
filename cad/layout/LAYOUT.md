# Vio inner layout (Step 3, round 5: the shape of Anki Vector)

Robot frame, mm: X forward from the rear wall, Y left, Z up from the floor.

| File | Holds |
|---|---|
| `datums.py` | every number that two parts share |
| `make_layout.py` | body: hardware, wires, chassis, covers, wheels, tracks, assembly, keep-outs; writes `layout.json` (`--out <file>` for a private copy, `--no-head` without the head) |
| `parts_head.py` | head, neck, lift, camera cable; called by `make_layout.py` |
| `layout.py` | builds the solids in build123d, moves head and lift |
| `check_layout.py`, `extra_checks.py`, `fastgeo.py` | prove it, part by part (`--part`, `--only`); the last output is `check_output.txt` |

Nothing here was printed or tested on real parts. The bought parts are modelled from shop data and photos. The complete check passes on this state (`check_output.txt`, all 11 parts), and OrcaSlicer slices all 24 parts without an error.

## Shape and decisions of the body
| Item | Value |
|---|---|
| Back | As high as the head. Side view `HULL`: rear wall, two arcs r 30, roof rising forward to the lip at 131.5 deg over the head axis. **One radius, 11, for the long edges and the rear corners** (the concept had 9.5 and 17, which left a crease on both rear corners), skin 2.0 |
| Gap to the head | Socket r 21.1 about the head axis (barrel 20.5): 0.6 at every tilt. It ends at 186 deg left of the middle (camera cable and wires hang down there) and at 205 deg on the right (room for the battery plug pair) |
| Size | L 113.5 / 121.5 / 118.2 (lift low / middle / high), W 69.8, H 84.0; highest point of the head travel 85.3. About 262 g (estimate), centre of mass X 47.4, Z 37, at least 20 inside the track contact in every pose |
| Side edge | r 16.4 round the cheek disc, then r 6.3 round the arm hub, with a closed 1.6 rim behind it |
| Lower edge | Straight line parallel to the upper run of the track, 1.4 above it, to X 46; the foot of the cheek carries it on |
| Chest | Rounded front (side edges r 4.5, crest r 7, slope r 9), wall 2.0. The rounding runs back to X 72.4, under the chin. The middle is open on top for the audio module and closed by a tongue of the neck plate |
| Feet of the cheeks | End at X 80.2, a shoulder of the neck yoke runs 1.2 behind the slope of the chest with a 0.2 seam: the chest stands proud, no filler faces, no gap to look in |
| Split | Chassis / rear cover at Z 37.0, one line round the back |
| Dark strip | `battery_strip` 26 x 11.5, glued into `battery_lid`. The lid is larger than the strip, because the cell (50 wide) must pass: 16 x 53, 0.2 seam, body colour. Its black screw lies flush in the strip |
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

### Moved against the first plan
| Part | Change | Reason |
|---|---|---|
| Cell | +0.9 in Z | USB plug body below it |
| Speaker | (16.8, 61.3) instead of (15.5, 60.5) | 13.3 to the antenna, nothing in X 0..13 |
| ToF | 0.7 back, 1.8 down | the rounded chest is lower there. The 4 deg are set by two ribs in FRONT of the ears, not behind them: from behind the module could not be put in |
| Front cliff sensors | X 80.8 (was 82.3) | no thin strip at the chin |
| Dock screws | X 16.0 (was 17.0) | 0.7 to the encoder of the rear motor |
| Dock magnets | Z 19.2 (was 13.5) | lowest flat place of the rounded rear wall; no dock exists yet |
| Lip over the head | 131.5 deg (was 128) | with the larger edge radius the lip would run out to a knife edge at its ends |
| Board posts | both on the chassis | `board_tray` only clamps the lift servo and holds the audio module; the front motor now slides in from behind under the post |

## Assembly (the order the sweeps check, texts in `layout.json`)
1. Chassis: magnets from inside, dock screws with washers and ring lugs from below.
2. Rear motor lowered 10 to the middle, out to its wall. Front motor lowered 16.6 behind its place, forward under the board post, out to its wall. Screws from outside.
3. Cliff sensors from below; lift servo with horn, then the switch (glue).
4. `board_tray`, 3 screws.
5. ToF down behind the chest and forward along its slope until the ears touch the ribs, glue. Mic tube, audio module with double-sided tape on the plate of the tray.
6. Solder all wires to the board, plug J2..J5. Board nose up 5 deg and 1.5 forward, into the rear tongues, lay the nose down.
7. Extension lead into J12, power switch off.
8. Neck, head and pushrod: steps H1 to H9 below.
9. Bench: speaker into `speaker_lid` (airtight), wires out through the hole, seal it; strip into the battery lid.
10. `speaker_lid` into the rear cover from below, 2 screws.
11. Rear cover from behind and above; the last 3 mm straight forward, so that its two tongues slide under the noses of the chassis. 2 side screws. The tongues keep the lip at the head.
12. Join the cell, tape the thermistor on, plug pair and cell into the bay, foam, lid, 1 screw.
13. Wheels (driven ones with glue), lift fork (H10), tracks.

## Screws to buy (not in the BOM)
Black, only the two at the lift hubs yellow zinc or brass: they are the gold dots of the arms.

| Screw | Qty | Where |
|---|---:|---|
| M1.6x3 machine | 4 | motors |
| M2x5 self-tapping, pan head | 10 | tray 3, `speaker_lid` 2, rear cover 2, head journal 1, horn of the head servo 1 (instead of its own screw), lift hub right 1 (gold) |
| M2x6 | 2 | battery lid 1, ear of the head servo 1 |
| M2x8 | 7 | head halves 4, neck yoke into the chest 2, lift hub left 1 (gold) |
| M2x12 | 4 | idler axles 2, neck yoke through the board 2 |
| M3x4 pan head steel | 2 | dock contacts, each with washer and ring lug |

Also: 1.0 mm steel wire for the pushrod, XH 2-pin extension lead of about 80 with an inline plug pair, 2 magnets 5x2, soft tube 4.4 outside for the microphone, foam 1 mm, double-sided tape, glue, thin wire AWG30 for the head, black tape or marker.

## Printing
Trial slice: 0.4 nozzle, 0.2 layers, 3 walls, 18 % infill, tree supports, PETG, tracks TPU. 167 g with 35 g of support, about 17 h for everything; 24 parts, no errors.

| Part | Face on the bed | Note |
|---|---|---|
| chassis | floor | support under the two fenders and in the open belly |
| rear_cover | split face Z 37 | brim (250 mm2 contact). Support inside, reached from the open bottom; about 190 mm2 of it is the ceiling of the sound duct, emptied through its 23 x 23 mouth |
| neck_yoke | front of its feet (+X down) | **brim, only 40 mm2 touch the bed**; support under the plate. This way the layers run up the cheeks |
| head_rear, head_front | split face, face | support in the hollow of the head; what sits far behind the pockets (about 290 mm2) may stay in |
| speaker_lid | floor | support under the chamber; the chamber itself bridges 5 mm |
| lift_fork | flat of hubs and front plate | support under the arch of the arms |
| battery_lid, battery_strip, deck_bar, face_plate, aht_lid, discs | flat side | none |
| board_tray | underside | a little under the step over the motor |
| wheels | inner face | none; the groove bridges 3.2 |
| head_journal, lift_crank, lift_pin | flat end | 100 % infill |
| tracks | side | TPU 95A |

## Reasons for the exceptions of the body
They stand in `exceptions` of `layout.json`; the check prints them all.

| Where | Value | Reason |
|---|---:|---|
| Skin in front of the dock magnets | 0.7 | they must be near the dock, no load |
| Web between motor shaft hole and M1.6 screw head, both motors | 0.5 | given by the motor (holes 9.0 apart) |
| Blind at the USB socket, chassis and cover | 0.8 | the plug body must come within about 1 of the board edge; no load |
| Plastic between dock screw and the hollow under the encoder | 0.65 | 1.5 high, low load |
| `battery_strip` | 1.0 at the rear edge, 0.65 beside the screw head | decoration, glued flat; the screw presses it down |
| Fit ToF | 0 | pushed against its ribs, glued |
| Fit mic tube | 0.15 | soft tube |
| Fit speaker | 0.1 behind | rests on three pegs, glued |
| Fit magnets | 0.1 | exact bought size, glued |
| Cover on chassis, `speaker_lid` in cover | 0.1 to 0.2 | lie on each other and are screwed, 0.2 seams |
| Seen from outside | up to 4 mm2 each, speaker wire 13 | behind the open USB window: socket, plug corner, black wire. In the 0.6 gap beside the head: corner of the cell and its lead, 1 to 2 mm2. Buy black wire, blacken plug J4, black tape on the cell corner |

## Head, neck and lift (`parts_head.py`)
| Item | Value |
|---|---|
| Head | Barrel r 20.5 with the face at X 75.5, width 51, edges r 4.5. Split at X 68; four M2x8 go in from the front and are hidden under the face plate (tape, not glue) |
| Head servo | SG90 in the head, body at 105 deg from the shaft, far ear cut off. Its spline goes through the right wall of the head; the horn (both arms cut to 8.5, blackened) sits in a slot of the right cheek, gold disc over it. So the servo turns with the head |
| Left pivot | `head_journal` r 6 with a square key, M2x5, turns in the left cheek, gold disc over it. Thrust rings r 5.4..9.2 on the head run 0.15 from both cheeks |
| `neck_yoke` | Plate Z 39.8..41, both cheeks (2.8), two spacers on the board, one part. 2 screws through the board, 2 from the side into the chest at X 77, Z 38, behind the arms in the low pose. Fillets and a rib follow the barrel at 0.65, a bar over the crank closes the last slit: cable and wires do not show from the front |
| `deck_bar` | Strip in body colour over the two board screws, only a fine line is left |
| Windows | Camera hole 7.6, receiver hole 6.4, both 0.3 round the lens; receiver mirrored to the camera (Y -12.9 / +12.9, Z 52.6), emitter Y 18.7, Z 68.6 |
| Lift | Four-bar, crank and horn 8 long, rod 20.6 between the bends, of 1.0 wire; the horn turns 43 deg for 46 deg of arm. Crank in the left cheek, `lift_pin` in the right one. Hubs on squares with a slope of 11 deg, drawn tight by their screws: no free play |
| Camera cable | One crease, no bend under r 2.0. Shortest length that still reaches, of 75: 69.4 / 64.6 / 71.2 at -22 / 0 / +45 deg, so 3.8 stay at +45. The slack makes one arch in the left half of the head |
| Looms | Servo, LCD, sensors side by side right of the cable through the same slot (head angles 180..226), glued under `aht_lid`. `flex.py` solves all four shapes, results cached in `flex.json` |

Changed against the first plan: `SERVO_DEG` 105 (was 125) and the servo 1.6 further inside, so that its ear clears the LCD board; camera Y 12.9 (was 12.5); neck plate screwed from the side, not from above.

### Assembly of the head
- H1. Bench: `lift_pin` into the right cheek, crank into the left one: from below, then out.
- H2. Long end of the pushrod into the lift horn. Yoke straight down over the board, 2 long and 2 side screws.
- H3. Lever level, crank 0.5 outwards, tip the rod towards the board and let its short end (1.7) snap in. Press in `deck_bar`.
- H4. Rear half: servo set to its middle, in turned 60 deg forward, turn it back, spline through the wall, ear screw through the hole in the left wall (long driver).
- H5. AHT20 and `aht_lid` into the pocket at the top, wires through.
- H6. Front half: camera and receiver, LCD, emitter, glue.
- H7. Cable and leads out through the slot, looms glued under `aht_lid`, close the halves, 4 screws, face plate.
- H8. Head between the cheeks from behind and above. From outside: horn (head at +11, servo in the middle) with its screw, journal with its screw, gold discs.
- H9. From behind: plug J8, camera cable into J21, solder the servo lead. Tilt test with the cover off.
- H10. After the rear cover: spread the fork over crank and pin, 2 screws.

### Reasons for the exceptions of the head
| Where | Value | Reason |
|---|---:|---|
| Forehead over the LCD board | 1.05 wall, 0.3 gap | the barrel ends there |
| Stop in front of the camera | 0.9 | the glued face plate lies on it |
| Between receiver window and screw | 1.0 | behind the face plate, no load |
| `face_plate` round the holes | 0.7 | glued flat, no load |
| Gold discs, `deck_bar` | 0.55 / 0.8 | covers, glued |
| `lift_pin` flange | 0.7 | only keeps the pin in |
| Post of the servo ear | 1.15 | beside the servo body |
| `neck_yoke` round the side screw heads | 0.9 | foot ends 0.7 over the track |
| Camera, receiver, emitter in head and plate | 0.2 to 0.3 | larger holes would show or cut the edge of the plate |
| Fork on crank and pin | 0 | sloped squares, drawn tight |
| AHT20 and its wires through the vents | 10 and 2.5 mm2 | air must get in |
| Servo horn in the 0.6 gap | 1.2 mm2 | blackened |

## Static fits
Printed on printed 0.2 per side, unmeasured bought parts 0.4 or more. The complete table with the gap of every pair is in `check_output.txt` under "static fits"; everything tighter is in the two tables above.

## Measure with calipers before printing
1. SG90: height over the turret (27.0 assumed, many clones have 28.5 to 29.5; then change `SV` and `s_add` in `parts_head.py`), its double horn, where its lead leaves.
2. Cell: size, where the lead leaves. Inline XH plug pair (8 x 6 x 18 assumed; the opening is 8 x 8).
3. USB plug body: height (7.0 assumed).
4. ToF board with its ears, audio module, slide switch, speaker.
5. LCD board and its plug, camera block, lens diameter, length of the camera cable.
6. MG90S with its horn, N20 motors with encoder, magnets, cliff sensors, AHT20 board.

## Open points
1. Nothing was printed. Sliced with a generic profile, the real printer is not known.
2. The camera cable is a calculated shape. Its heading turns from 17 to 0 deg along the length, which a real cable takes as a slight twist. Try it with a paper strip 12.5 x 75 first.
3. The rod end at the crank is only 1.7 long, and snapping it in was reasoned from the gaps, not simulated.
4. The audio module stands in one groove, the rest hangs on tape. It clears the motor by 0.55 and the neck plate by 0.4.
5. The hooks of the rear cover are noses 1.8 to 3 wide. They only stop the lip from lifting.
6. The looms fit only with thin wire (about 0.65 outside).
7. The tread (lugs, groove) is described in `TREAD`, not modelled here; Fusion adds it.
