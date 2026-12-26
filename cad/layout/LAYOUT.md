# Vio inner layout (Step 3, round 5: the shape of Anki Vector)

Robot frame, mm: X forward from the rear wall, Y left, Z up from the floor.

| File | Holds |
|---|---|
| `datums.py` | every number that two parts share |
| `make_layout.py` | body: hardware, wires, chassis, covers, wheels, tracks, assembly, keep-outs; writes `layout.json` (`--out <file>` for a private copy, `--no-head` without the head) |
| `parts_head.py` | head, neck, lift, camera cable; called by `make_layout.py` |
| `layout.py` | builds the solids in build123d, moves head and lift |
| `check_layout.py`, `extra_checks.py`, `fastgeo.py` | prove it, part by part (`--part`, `--only`); the last output is `check_output.txt` |

Nothing here was printed or tested on real parts. The bought parts are modelled from shop data and photos. The complete check passes on this state (`check_output.txt`, all 11 parts), and OrcaSlicer slices all 25 parts without an error.

## Shape and decisions of the body
| Item | Value |
|---|---|
| Back | As high as the head. Side view `HULL`: rear wall, two arcs r 30, roof rising forward to the lip at 131.5 deg over the head axis. **One radius, 11, for the long edges and the rear corners** (the concept had 9.5 and 17, which left a crease on both rear corners), skin 2.0 |
| Gap to the head | Socket r 21.1 about the head axis (barrel 20.5): 0.6 at every tilt. It ends at 186 deg left of the middle (camera cable and wires hang down there) and at 205 deg on the right (room for the battery plug pair) |
| Size | L 113.5 / 121.5 / 118.2 (lift low / middle / high), W 69.8, H 84.0; highest point of the head travel 85.3. About 261 g (estimate), centre of mass X 47.4, Z 37, at least 20 inside the track contact in every pose |
| Side edge | r 16.4 round the cheek disc, then r 6.3 round the arm hub, with a closed 1.6 rim behind it |
| Lower edge | Straight line parallel to the upper run of the track, 1.4 above it, to X 46; the foot of the cheek carries it on |
| Chest | Rounded front (side edges r 4.5, crest r 7, slope r 9), wall 2.0. The rounding runs back to X 72.4, under the chin. The middle is open on top for the audio module and closed by a tongue of the neck plate |
| Feet of the cheeks | End at X 80.2, a shoulder of the neck yoke runs 1.2 behind the slope of the chest with a 0.2 seam: the chest stands proud, no filler faces, no gap to look in |
| Split | Chassis / rear cover at Z 37.0, one line round the back |
| Dark strip | `battery_strip` 26 x 11.5, glued into `battery_lid`. The lid is larger than the strip, because the cell (50 wide) must pass: 16 x 53, 0.2 seam, body colour. Its black screw lies flush in the strip |
| Wheels | Front r 15 (track 17), rear r 11 (track 13), rim, recessed face, hub. The two free wheels turn on M3 screws; a ring of the chassis (r 3.2, 0.7 high) stops them 0.3 beside it |

### Battery
- The cell stands upright behind the head. The bay takes the largest 603450 with its protection board: **6 x 52 x 34.5** at X 27.8..33.8, Z 41.4..75.9 (the 7 mm body of a USB plug passes under its right end). 0.5 beside it, 1.0 for swelling plus 0.5 of soft foam in front, 0.3 above. A 50 long cell gets foam at its ends.
- 15.3 to the antenna in every direction (Espressif: 15). This replaces the old rule "no battery in X 0..13".
- J12 is behind the right cheek once the neck is mounted. So a **short XH 2-pin extension lead** stays plugged in J12, and an inline plug pair lies in the free room under the socket (X 37..43, Y -20..-2, Z 41.8..48).
- The front wall of the bay is open from Y -29.9 to -7, Z 43..52. A plug pair up to 20 x 8 x 6 turns through this opening (searched in a voxel model, both ways up).
- To change the cell: undo one screw, lift the lid, pull the cell up on its lead, pull the plug pair up after it and part it outside. Nothing else comes off.
- The thermistor is taped to the front face of the cell near its top right end; the socket wall has a pocket for it.

### Speaker
Glued into `speaker_lid`, which is one part: rear wall and floor of the battery bay with the sealed chamber on its back. 3.6 cm3 net behind the speaker (target 3.0). It looks backwards and 22 deg up. A duct in the cover (23 x 23, floor at 45 deg) leads to 5 slots on the rear slope, about 150 mm2 open. 13.3 to the antenna (it was 12.7), nothing of it in X 0..13.

### USB, switch, buttons
- USB-C: tunnel 13.5 x 7.7 in the right side, split at Z 37. A 0.8 blind at the board edge hides the board; the plug body stops 1.1 from the board edge.
- Power switch in the floor at X 48.35, Y -17.05, slot 8.4 x 4.7 for its 3.9 x 3.9 lever.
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

Print the tracks **1 % shorter** than the loop round the wheels (inner length 174.4, print 172.6). A tighter track only loads the axles; rib and groove guide it. If it slips, try 2 % (170.9), if the wheels turn heavily 0 %. Tread as before: lugs 0.8 high, pitch 6. The centre rib is a V, 3.8 wide at its root and 1.8 at its tip, 1.2 high, in a V groove of the wheels: 45 degree flanks, so wheels and tracks print without support (`TREAD`; the layout draws the flanks of the rib as steps of 0.2, the lugs are added in Fusion). The driven wheels get a drop of glue on the D shaft.

### Bought parts: what the geometry accepts
| Part | Drawn | Accepts |
|---|---|---|
| Lift servo MG90S | body 22.8 x 12.4 x 22.8, turret 28.4, spline 32.5, horn face 33.4 above the base; rear ear cut off | The cradle is open along Y: the servo slides until its horn face is at Y 20.6. Horn faces 32.4 to 33.9 above the base. 1.6 for the head of the horn screw |
| Head servo SG90 | body 22.8 x 12.2 x 22.7, turret 27.1, spline 30.7, horn face 31.6; far ear cut off | `ear_spacer` under the ear sets the horn face to Y -28.0. Drawn 2.3 thick; horn faces 31.2 to 32.2 need 1.9 to 2.9: scale it in the slicer |
| N20 motors | 12 wide, 30.5 long, encoder board 4.5 out of one flat side | front motor with this board **down**, rear motor with it **up**; the socket on it is removed |
| Cell | 6 x 52 x 34.5 | everything smaller, with foam |
| LCD board | 31 x 28 | up to 32.2 x 28.2 (centre it with tape). No pin header on its back: wires at most 3 high |
| Camera | block 8 x 8, lens 7.0 | block 9 wide and 8.6 high (above it is the glass of the LCD), lens 7.4 |
| Plug pair of the cell | 18 x 8 x 6 | up to 20 x 8 x 6 |
| Screw heads | M2 4.0 x 1.6, M3 6.0 x 2.4, M1.6 3.2 x 1.3 | DIN 7985 pan heads |

### Moved against the first plan
| Part | Change | Reason |
|---|---|---|
| Cell | +0.7 in Z | USB plug body below it |
| Speaker | (16.8, 61.3) instead of (15.5, 60.5) | 13.3 to the antenna, nothing in X 0..13 |
| ToF | 0.7 back, 1.8 down | the rounded chest is lower there. The 4 deg are set by two ribs in FRONT of the ears, not behind them: from behind the module could not be put in |
| Front cliff sensors | X 80.8 (was 82.3) | no thin strip at the chin |
| Dock screws | X 16.0 (was 17.0) | clear of the encoder of the rear motor |
| Slide switch | Y -17.05 (was -14.55) | the base of the real MG90S reaches to Y -12.8 |
| Dock magnets | Z 19.2 (was 13.5) | lowest flat place of the rounded rear wall; no dock exists yet |
| Lip over the head | 131.5 deg (was 128) | with the larger edge radius the lip would run out to a knife edge at its ends |
| Board posts | both on the chassis | `board_tray` only clamps the lift servo and holds the audio module; the front motor now slides in from behind under the post |

## Assembly (the order the sweeps check, texts in `layout.json`)
1. Chassis: magnets from inside, dock screws with washers and ring lugs from below.
2. Motors: take the socket off the encoder boards, solder six wires flat. Rear motor, encoder board up: lowered 10 to the middle, out to its wall. Front motor, encoder board down: lowered 13.6 behind its place, 0.6 above the floor forward under the board post, out to its wall, down. Screws from outside.
3. Bench: lift servo without its rear ear, set to its middle, horn on, its screw. Hook the **long end of the pushrod into the horn now**: later there is no room.
4. Cliff sensors from below, up against their two hooks (this sets the face to Z 4.0), glue. Lift servo with horn and rod: slide it until the horn stands 0.8 from the wall, hot glue at its base. Switch, glue.
5. `board_tray`, 3 screws. ToF down behind the chest and forward along its slope until the ears touch the ribs, glue. Mic tube, audio module with double-sided tape on the plate of the tray.
6. Solder all wires to the board (not the speaker), plug J2, J3, J4. Board nose up 5 deg and 1.5 forward, into the rear tongues, lay the nose down.
7. Extension lead into J12, power switch off.
8. Head, neck and pushrod: steps H1 to H10 below.
9. Bench: speaker into `speaker_lid` (airtight), its wire (**140 long**) out through the hole, seal it; strip into the battery lid.
10. `speaker_lid` into the rear cover from below, 2 screws.
11. Join the speaker wire to the lead of the SPK socket behind the robot. Its spare 60 lies coiled under the speaker (X 14..24, |Y| < 6, Z 41..46), so the cover can come off again.
12. Rear cover from behind and above; the last 3 mm straight forward, so that its two tongues slide under the noses of the chassis. 2 side screws. The tongues keep the lip at the head.
13. Join the cell, tape the thermistor on, plug pair and cell into the bay, foam, lid, 1 screw.
14. Wheels (driven ones with glue; the M3 screws of the free ones until the wheel has 0.2 to 0.3 of end play), lift fork (H11), tracks.

## Screws to buy (not in the BOM)
Black, only the two at the lift hubs yellow zinc or brass: they are the gold dots of the arms.

| Screw | Qty | Where |
|---|---:|---|
| M1.6x3 machine | 4 | motors |
| M2x5 self-tapping, pan head | 9 | tray 3, `speaker_lid` 2, rear cover 2, head journal 1, lift hub right 1 (gold) |
| screw of the lift horn | 1 | from the bag of the MG90S (drawn as M2x5) |
| M2x6 | 1 | battery lid |
| M2x8 | 8 | head halves 4, neck yoke into the chest 2, ear of the head servo 1, lift hub left 1 (gold) |
| M2x12 | 2 | neck yoke through the board |
| M3x12 | 2 | axles of the two free wheels |
| M3x4 pan head steel | 2 | dock contacts, each with washer and ring lug |

Heads as DIN 7985 (M2: 4.0 x 1.6). The horn of the head servo needs no screw: it is glued into its slot, and the cheeks hold the head sideways to 0.2, so it cannot leave the spline.

Also: 1.0 mm steel wire for the pushrod, XH 2-pin extension lead of about 80 with an inline plug pair, speaker wire 140, 2 magnets 5x2, soft tube 4.4 outside for the microphone, foam 1 mm, double-sided tape, glue, thin wire AWG30 for the head, black tape or marker.

## Printing
Trial slice: 0.4 nozzle, 0.2 layers, 3 walls, 18 % infill, tree supports, PETG, tracks TPU. 162 g with 30 g of support, about 17 h for everything; 25 parts, no errors.

| Part | Face on the bed | Note |
|---|---|---|
| chassis | floor | support under the two fenders and in the open belly |
| rear_cover | split face Z 37 | brim (250 mm2 contact). Support inside, reached from the open bottom; about 190 mm2 of it is the ceiling of the sound duct, emptied through its 23 x 23 mouth |
| neck_yoke | front of its feet (+X down) | **8 mm brim, only 40 mm2 touch the bed**; add a bar 6 wide and 0.6 high between the two feet in the slicer and snap it off afterwards; support under the plate. This way the layers run up the cheeks |
| head_rear, head_front | split face, face | support in the hollow of the head; what sits far behind the pockets (about 290 mm2) may stay in |
| speaker_lid | floor | support under the chamber; the chamber itself bridges 5 mm |
| lift_fork | flat of hubs and front plate | support under the arch of the arms |
| battery_lid, battery_strip, deck_bar, face_plate, aht_lid, discs | flat side | none |
| board_tray | underside | a little under the step over the motor |
| wheels | inner face | none, V groove |
| head_journal, lift_crank, lift_pin, ear_spacer | flat end | 100 % infill, print two of each. Pierce the rod hole of the crank with a 1.1 drill |
| tracks | side | TPU 95A, no support (45 degree rib) |

## Reasons for the exceptions of the body
They stand in `exceptions` of `layout.json`; the check prints them all.

| Where | Value | Reason |
|---|---:|---|
| Skin in front of the dock magnets | 0.7 | they must be near the dock, no load |
| Web between motor shaft hole and M1.6 screw head, both motors | 0.5 | given by the motor (holes 9.0 apart) |
| Blind at the USB socket, chassis and cover | 0.8 | the plug body must come within about 1 of the board edge; no load |
| `battery_strip` | 1.0 at the rear edge, 0.65 beside the screw head | decoration, glued flat; the screw presses it down |
| Fit ToF | 0 | pushed against its ribs, glued |
| Fit mic tube | 0.15 | soft tube |
| Fit speaker | 0.1 behind | rests on three pegs, glued |
| Fit magnets | 0.1 | exact bought size, glued |
| Cover on chassis, `speaker_lid` in cover | 0.1 to 0.2 | lie on each other and are screwed, 0.2 seams |
| Seen from outside | up to 4 mm2 each, speaker wire 13 | behind the open USB window: socket, plug corner, black wire. In the 0.6 gap beside the head: corner of the cell (drawn at its largest size) and its lead, up to 3 mm2, and up to 2 mm2 of the camera cable. Buy black wire, blacken plug J4, black tape on the cell corner and on the outer face of the camera cable |

## Head, neck and lift (`parts_head.py`)
| Item | Value |
|---|---|
| Head | Barrel r 20.5 with the face at X 75.5, width 51, edges r 4.5. Split at X 68; four M2x8 go in from the front and are hidden under the face plate (tape, not glue) |
| Head servo | SG90 in the head, body at 105 deg from the shaft, far ear cut off, base at Y +3.6. Its turret sits in a pocket 1.0 deep of the right head wall, its spline goes through a hole r 4.1; the horn (both arms cut to 8.5, blackened) sits in a slot of the right cheek, glued, gold disc over it. So the servo turns with the head. `ear_spacer` under the near ear sets its height |
| Left pivot | `head_journal` r 6 with a square key, M2x5, turns in the left cheek, gold disc over it. Thrust rings on the head (r up to 9) run 0.15 from the left and 0.2 from the right cheek |
| `neck_yoke` | Plate Z 39.8..41, both cheeks (2.8), two spacers on the board, one part. 2 screws through the board, 2 from the side into the chest at X 77, Z 38, behind the arms in the low pose. Fillets and a rib follow the barrel at 0.65, a bar over the crank closes the last slit: cable and wires do not show from the front. A groove 1.5 deep inside the right cheek lets the spline in from behind and above; 1.3 of the cheek stay |
| `deck_bar` | Strip in body colour over the two board screws, only a fine line is left |
| Windows | Camera hole 7.6, receiver hole 6.4, both 0.3 round the lens; receiver mirrored to the camera (Y -12.9 / +12.9, Z 52.6), emitter Y 18.7, Z 68.6 |
| Lift | Four-bar, crank and horn 8 long, rod 20.6 between the bends, of 1.0 wire, long end 3.3 into the horn, short end 2.4 into the crank (both from the axis of the rod); the horn turns 43 deg for 46 deg of arm. Crank in the left cheek, `lift_pin` in the right one. Hubs on squares with a slope of 11 deg, drawn tight by their screws. 0.6 of air behind the squares: they seat even when the sockets come out 0.1 per side too wide |
| Camera cable | One crease, no bend under r 2.0. Shortest length that still reaches, of 75: 69.4 / 64.6 / 71.2 at -22 / 0 / +45 deg, so 3.8 stay at +45. The slack makes one arch in the left half of the head |
| Looms | Servo, LCD, sensors side by side right of the cable through the same slot (head angles 180..226), up behind the servo, then to the left past its base (Y 5.4 / 7.5 / 9.6), glued under `aht_lid`. `flex.py` solves all four shapes, results cached in `flex.json` |

Changed against the first plan: `SERVO_DEG` 105 (was 125), so that its ear clears the LCD board, and the servo 4.4 further inside, because the real SG90 is 30.7 high up to its spline; camera Y 12.9 (was 12.5); neck plate screwed from the side, not from above.

### Assembly of the head
The head is finished on the bench first, because J5 cannot be reached under the neck plate.
- H1. Rear half: servo set to its middle, in turned 60 deg forward and 4.9 to the left, spline into its hole, turn it back, push it home. `ear_spacer` under the ear. Hold the horn on: its face must be 2.5 outside the side of the head, else another spacer. Open the hole of the ear to a slot if needed. Ear screw through the hole in the left wall (long driver).
- H2. AHT20 and `aht_lid` into the pocket at the top, wires through.
- H3. Front half: camera and receiver, LCD, emitter, glue.
- H4. Cable and leads out through the slot, looms glued under `aht_lid`, close the halves, 4 screws, face plate.
- H5. `lift_pin` into the right cheek of the yoke, crank into the left one: from below, then out.
- H6. Lay the head on the rear of the chassis, face to the rear, and **plug J5**. Its loom needs 80 between plug and slot (110 in all); the spare 30 is folded on the board under the battery bay at the end (X 14..34, Y -12..0).
- H7. Yoke straight down over the board, the loom of J5 leaves behind the rear edge of its plate, the pushrod leans on the edge of the board. 2 long and 2 side screws.
- H8. Lever level, crank 0.9 outwards, tip the rod 3 deg towards the board and let its short end snap in. Press in `deck_bar`.
- H9. Head between the cheeks from behind and above. From outside: horn (head at +11, servo in the middle) with a drop of glue in the slot, journal with its screw, gold discs.
- H10. Black tape on the outer face of the camera cable where it hangs below the head. From behind: plug J8, camera cable into J21, solder the servo lead. Tilt test with the cover off.
- H11. After the rear cover: spread the fork over crank and pin, 2 screws.

### Reasons for the exceptions of the head
| Where | Value | Reason |
|---|---:|---|
| Forehead over the LCD board | 1.05 wall, 0.3 gap | the barrel ends there |
| Stop in front of the camera | 0.9 | the glued face plate lies on it |
| Between receiver window and screw | 1.0 | behind the face plate, no load |
| `face_plate` round the holes | 0.7 | glued flat, no load |
| Gold discs, `deck_bar` | 0.55 / 0.8 | covers, glued |
| `lift_pin` flange | 0.7 | only keeps the pin in |
| `neck_yoke` round the side screw heads | 0.9 | foot ends 0.7 over the track |
| Camera, receiver, emitter in head and plate | 0.2 to 0.3 | larger holes would show or cut the edge of the plate |
| Fork on crank and pin | 0 | sloped squares, drawn tight |
| AHT20 and its wires through the vents | 10 and 2.5 mm2 | air must get in |
| Servo horn in the 0.6 gap | 1.2 mm2 | blackened |

## Static fits
Printed on printed 0.2 per side, unmeasured bought parts 0.4 or more. The complete table with the gap of every pair is in `check_output.txt` under "static fits"; everything tighter is in the two tables above.

## Measure with calipers before printing
What must match is in the table "Bought parts: what the geometry accepts". Measure in this order:
1. ToF board with its ears (34.9 over the ears, 23.4 board). No drawing exists, and its seat is part of the chassis, the longest print. Do this before the chassis.
2. MG90S and SG90, each with its horn on: base to outer face of the horn, base to ear, thickness of the horn arm (1.6 assumed), where the lead leaves.
3. N20 motors: length with encoder (30.5), how far the encoder board stands out (4.5) and on which side of the screw holes.
4. Cell: size, where the lead leaves. Plug pair. USB plug body: height (7.0 assumed).
5. LCD board, camera block and lens, length and width of the camera cable (12.5 assumed over its whole length).
6. Audio module (5.0 thick), slide switch, speaker, magnets, cliff sensors, AHT20 board.

## Open points
1. Nothing was printed. Sliced with a generic profile, the real printer is not known.
2. The camera cable is a calculated shape. Its heading turns from 17 to 0 deg along the length, which a real cable takes as a slight twist. Try it with a paper strip 12.5 x 75 first.
3. Heights of both servos, of the motors and of the switch come from shop drawings, not from the parts themselves.
4. The snap of the short rod end into the crank was reasoned from the gaps (rod leaning 3 deg, crank 0.9 outwards), not simulated.
5. The audio module stands in one groove, the rest hangs on tape. It clears the motor by 0.55 and the neck plate by 0.4.
6. The hooks of the rear cover are noses 1.8 to 3 wide. They only stop the lip from lifting.
7. The looms fit only with thin wire (about 0.65 outside).
8. The load of a stretched track on the M3 axles was estimated by hand (TPU data sheets differ by a factor of 6). Print one track first.
9. Fusion adds the lugs of the tread (described in `TREAD`), a 0.8 chamfer along the floor of the chassis and the small edge treatment listed in `cad/src/README.md`. They are not in `layout.json`.
10. The two side screws of the neck yoke (M2x8 into the chest) have 3 mm of full thread, but the wall above the first turn runs out to nothing at the rounded edge of the chest; it is 1.0 or more over the inner 2 mm. Cut the thread slowly and tighten lightly; the two M2x12 through the board carry the load.
