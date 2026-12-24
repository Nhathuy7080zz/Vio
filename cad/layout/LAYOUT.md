# Vio inner layout (Step 3, before styling)

Robot frame, mm: X forward from the rear wall, Y left, Z up from the floor. `make_layout.py` holds every number and writes `layout.json`; `layout.py` builds it in build123d; `check_layout.py` proves it (about 57 s on 22 threads, last run **PASS**, table in `check_output.txt`); `render.py` draws `renders/` (about 3 min). `layout.json` also holds the printed parts as CSG (`add`, `sub`, `add_after`, `sub_after`), screws, keep-outs, joints and, under `interfaces`, splits, bosses, tongues, windows and hull sections.

## Source
Two layouts were made independently. **B (assembly and strength first) is the base**: it has real printed parts, routed wires, screws and an assembly order. A (silhouette first) had envelopes only, so its passing check said little about printed walls.

| Taken or changed | From |
|---|---|
| Dock contacts moved out of the antenna end (B had steel screws and leads at X 5, hidden by an ignore list) | A's position idea, new stack |
| Separate rear hooks beside the antenna module and 5 mm of free air behind it | A |
| Neck side cheeks on `neck_deck`, to hide part of the neck | new |
| Head 1 mm shorter (front at X 87), cable slack 1.3 to 2.2 mm; cliff pockets and J-plug reliefs eased; magnets down to Z 13.5 | new |
| Missing wires added: speaker leads did not reach the speaker (12.7 mm short); LCD, AHT20 and IR leads stopped at the neck | new |

Rejected from A: 27 mm track (doc 03 says 29, B fits it by raising the board), head overhang to X 91.5 (only possible with the camera ribbon bare beside the neck for about 12 mm), lift linkage with 46 degree transmission angle, speaker hump silhouette, pan-head dock stack at |Y| 6.5 (collides with the encoder of B's motors).

## Decisions
| Item | Value and reason |
|---|---|
| Size | L 117.9 (lift low), 124.5 (middle), 120.6 (high); W 69.8; H 84.0 (81.4 head down, 84.7 head up) |
| Board | Raised 2.0 above the handoff: faces Z 33.0 and 34.6. J2, J3, J4 plugs lie at Z 29.7..33.0, above the track top (29) |
| Width | Lower tub +-23.4, tracks abs Y 23.9..34.9, 45 degree flare to +-26 from Z 29.25, shoulders +-28.2 for J12 and the lift bearings |
| Head | 51 W x 36.5 H (Z 47.5..84) x 29 D, X 58..87. Pivot (68, 46.5), -22..+45. SG90 direct drive, horn right, M2 pivot left |
| Face | LCD centred, camera below it (Y +10, Z 53.7), IR emitter and receiver at Y +-19.5 near the top. AHT20 upper rear, 1.2 wall, 2 air gap, 4 x 2 vent |
| Camera cable | J21, back over the socket, one 45 degree fold, under the speaker lid, up past J8, through the head pivot axis. 72.5 / 72.6 / 72.8 mm at -22 / 0 / +45 including 3.5 inside J21 |
| Lift | Pivot (56, 43), arm radius 66, -26 / -2.5 / +20 degrees, one U fork at abs Y 28.8..32.8 |
| Lift drive | MG90S flat under the battery, shaft (53, 14). Parallelogram r 8, 1.0 steel wire 29.15 long at Y 21.2. Transmission 66.5 / 90 / 112.5 degrees |
| Drivetrain | Axles X 25 and 73 (48 apart), Z 14.5, track dia 29. Motors on M1.6, drive front left and rear right |
| Battery | X 14..64, Y +-17, Z 21.6..27.6 on a screwed tray, 1.0 swelling room |
| Speaker | Chamber X 18..43 in the rear cover, lid with 1 screw, 5-slot grille, about 6.8 cm3 net (estimate). Glue the lead hole and BOOT sleeve |
| Front bay | ToF X 80..85 at Z 29.8, 4 degrees up, upside down. Audio X 74.4..79.4, mic tube to Y 17, Z 24.4 |
| Cliff | Faces Z 4 at X 16 and 82.3, abs Y 15 |
| Switch | Inside the floor, lever down (tip Z 3), right side |
| Dock | M3x4 pan head steel at (17, +-5.5) from below, washer and ring lug under the head (face Z 3), thread cut in the 2 mm floor. Antenna zone X 0..13 has no screw, lead or battery; magnets (Z 13.5) are the only metal |

## Assembly
1. Chassis: glue magnets, cliff sensors, ToF, audio; fit dock screws. Slide each motor out to its wall, screw from outside.
2. Horn on the lift servo, drop it into the cradle, hook the wire. Switch into its pocket. Screw down the battery tray, tape the battery on it.
3. Solder wires to the board (from the upper face). Slide it onto the rear tongues. Lay on the neck deck, then the yoke, two M2x10 through both.
4. Slide the head servo into the yoke from the right, two M2x6, fit the horn.
5. Plug J2, J3, J4, J5, J8, J12, J21 with the cover off. Test.
6. Head: camera, LCD, IR parts in the front half; AHT20 in the rear half, leads through the pocket hole. Rear half onto the yoke (2 x M2x3 into the horn, M2x4 pivot), front half (2 x M2x4 from below), ear caps.
7. Rear cover: seat the rear lips, two M2x5 from the sides. Lift crank through the left boss, hook the wire, U fork (M2x5 left, M2x6 right). Wheels and tracks.

Screws to buy (not in the BOM): M1.6x3 x4; M2 self-tapping x3 (2), x4 (3), x5 (10), x6 (3), x10 (2), x12 (2, idler axles); M3x4 pan head x2 with washers and ring lugs; 1.0 mm steel wire about 45 mm; glue; mic gasket tube.

Printing: chassis floor down; rear cover top down; head halves split face down; neck deck, fork, crank, tray flat. The shoulder and lift-boss undersides (Z 34 and 38) need a 45 degree chamfer or small supports. Driven wheels need D bores (modelled round) and the tracks tread (modelled smooth).

## Measured
- No solid overlap above 0.5 mm3 in head -22, 0, +45 x lift low, middle, high. Rigid moving pairs keep 0.50 or more; the two lift bearings are running fits (0.15, 0.20).
- Mass about 232 g (estimate), CoM (50.6, 0.1, 28.6). Head down, lift high: 21.6 mm to the front axle, 37 degree tip angle. By hand: about 100 g on the fork tips it.
- Cones clear: ToF (100 mm, all head angles, lift low), camera and IR (head 0 and +45, lift low), cliff (all poses). Antenna air and no-metal zones, USB plug body, BOOT and RESET pin paths clear.
- The check also fails on: a missing part, a wire that does not reach both ends, a cable that leaves J21 or the camera, a floating part, a screw that misses its parts, a printed part in two pieces. Proven on temporary copies: lift servo 2 mm up, camera 8 mm aside and a deleted magnet each exit 1.

## Open and weak
1. **Head overhang is 0, not 26 mm** (docs 01 and 03): the 75 mm camera cable cannot reach. Length comes from the fork.
2. **IR emitter is behind the face, not on top of the head** (docs 01): on top it would break the 86 mm height limit.
3. **Camera cable slack is 2.2 mm on a drawn path** with an assumed 3.5 mm in J21. Measure the real cable before printing.
4. The neck is open from the front and partly from the sides: head servo, cable and board show.
5. Wall thickness is set by design, **not measured**; reliefs behind the tracks leave about 1.15.
6. Head pivot M2x4 holds by about 2 mm of thread; a longer screw would reach the camera cable. Lift boss is a 2.2 wide shelf: thicken it in CAD.
7. Tight static gaps, 0.01 to 0.15: motor and switch wires to the chassis, yoke to board parts and servo, camera cable to rear cover, motors to cliff sensors and magnet bosses 0.10. Lugs of the dock screws and solder joints are not exact.
8. At head -22 the low fork enters the IR receiver view (measured) and the lower edge of the camera view (designer B's result, not re-measured). Moving wires at the neck are fixed paths, fatigue is not modelled.
9. Pair test excludes wires against what they connect and each other, screws against the parts they join, horns, shafts, track on wheel.
10. Unmeasured, measure before printing: servos, motors and encoder, camera block and where its 75 mm starts, LCD active area position, ToF ears, audio and mic, switch, AHT20, plug heights (J8, J12), horn holes.
