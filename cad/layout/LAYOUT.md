# Vio inner layout (Step 3)

Robot frame, mm: X forward from the rear wall, Y left, Z up from the floor. `make_layout.py` holds every number and writes `layout.json`; `layout.py` builds it in build123d; `check_layout.py` with `extra_checks.py` proves it (7 to 10 min, last run **PASS**, output in `check_output.txt`); `render.py` draws `renders/`. `layout.json` holds the printed parts as CSG, screws, keep-outs, joints, the assembly steps and, under `interfaces`, splits, bosses, windows, hull sections and radii (texts are made from the numbers).

Nothing here was tested on real parts. The bought parts are modelled from shop data and photos.

## Shape and decisions
| Item | Value |
|---|---|
| Size | L 117.9 / 124.5 / 120.6 (lift low / middle / high), W 69.8, H 84.0 (81.0 head down). Highest point of the whole head travel: 85.95 at +28 |
| Hull | Rear corners r6, chin r3.5, flat deck at Z 53.9 that runs on under the head, sloping down behind. Fender bulges X 3..50 to \|Y\| 32.2: they leave the round rear corner as a tangent, 45 deg below and above |
| Neck | Two walls at \|Y\| 27..28.2 on the rear cover, X 41..84.5 (outside the head, inside the lift arms). In front, a curved collar on the deck and a chin shroud on the head, both concentric with the head axis, over a closed pocket |
| Head | 51 W x 36.5 H x 27 D, X 58..85, sloped forehead. Pivot (67, 46.5), -22..+45. Halves joined by side tongues and 2 screws under the ear caps |
| Face | Plate recessed so that 0.8 flat land stays after a 1.8 rim fillet; LCD, IR and camera openings |
| Servo cover | Deck of the rear cover to X 57.3, then **`servo_hood`** X 57.5..71.2. The head has a tunnel with a sloped roof just above them |
| Camera cable | Leaves J21 lens side up, **one** flat fold turns it forward and inward, climbs over the lift crank, enters the camera from below, lens side forward, picture upright. 71.7 / 70.6 / 68.3 of 75 (slack 3.3 / 4.4 / 6.7) including 3.5 in J21 |
| Board | Faces Z 33.0 and 34.6. Right front post and audio module ride on the battery tray, so the front motor can be lowered in |
| J12 | Window in the right wall, X 46..54.9, Z 34.2..40.6, closed by the plate **`j12_door`** (0.1 gap). The hub of the right arm keeps the plate in. **With the right lift arm on, the plug moves only 4.4 mm: take the right arm off first** (1 screw, `arm_right`, then spring it off the stub) |
| Speaker | Chamber X 18..44, Y -17.8..9.5, about 5.6 cm3 net (estimate), lid with 1 screw, 5 slots |
| Tracks | Centre rib 2.4 x 1.2 in a 3.2 wheel groove; D flat in driven bores; tread lugs 0.8 high, pitch 6, inside radius 14.5 (`TREAD`, described, not modelled) |
| Drive, lift | Axles X 25 and 73, lift pivot (56, 43), radius 66, -26 / -2.5 / +20 deg, MG90S with 1.0 wire pushrod |

`servo_hood` is a part of its own because the rear cover goes on after the head and must pass behind it. It sits on the servo with a drop of glue.

## Changes after the recheck of b1ec0dc
| Fault | Fix |
|---|---|
| LCD board hit the servo ear | Pivot, servo and horn 1.0 back (X 67), LCD 0.7 up (bottom Z 54.0), window with it. Smallest gap in the sweep 0.57. The servo is not cut |
| Head cable, cable in walls | Tunnel wider on the left, cover boss, fender and side wall relieved, yoke post round on top. The drawn cable now ends at its crease line, as a real fold does |
| Camera behind LCD | Order is camera, LCD, IR parts; the sweep counts bench parts as obstacles |
| Slivers at X 45 | Shoulder cut starts at 43.6 and merges with the fender inside |
| Rear floor corner 0.00, chin 1.16 | 1.34 and 1.5 |
| Open neck, audio module in the front gap | Hood, deck, sloped end walls, higher neck walls; audio module 1.9 back with a lip of the neck deck in front |
| Nubs on the head corners, plate over the rim, fender notch | Guides cut to the hull, plate smaller, IR parts moved in and down, fender run-out |
| Print findings | Collars level with the floor, cover flat on its deck, no ribs under the tray, 45 deg undersides on chassis bosses, M2 holes 2.4, crank hole 1.3, M1.6 holes 2.0 |

Small closure changes made during the Fusion build (all numbers in `make_layout.py`, check run again):

| Seen | Change |
|---|---|
| Battery plug and wires through the J12 window | New flat plate `j12_door`, pressed in before the lift fork |
| Servo side from the rear right | Upright on the neck deck beside the servo, X 57.5..61.6, 0.5 under the path of the horn screws |
| Neck wires at both ends of the chin shroud | Shroud 1.5 wider on each side, \|Y\| 22.1 |
| White servo horn from the rear left | Horn is blackened with a marker (assembly step 9) |
| Zero-width face where the fender starts | Fender plan now repeats the r6 corner arc, a true tangent |
| Cover wall touched itself along a line at (47.9, 25, 50.6), so the STL was not manifold | Cut 0.1 longer |
| Step where the deck plate under the head starts on the rounded body edge | Plate starts in the slant of the end walls; the space under it starts 0.5 later, so the roof keeps 1.2 there |
| Cover boss would break through the rounded fender | Boss ends 0.8 inside the skin |

## Assembly (the order the sweeps check)
1. Chassis. Glue magnets from inside; dock screws with washers and ring lugs from below.
2. Motors: lower each one pulled 10 mm to the middle, slide out to its wall, 2 screws from outside.
3. Cliff sensors from below. Lift servo with horn from above, then the switch with a drop of glue.
4. Battery tray: pass the left motor wires up through its slot; lower it 1.2 forward, slide back 6 above its seat, lower; 4 screws.
5. Mic tube (from inside), audio module, ToF, battery with thermistor.
6. Solder wires and servo leads to the board. Plug J2, J3, J4, J5. Lower the board nose up 5 deg and 1.5 forward, slide the tongues in, lay the nose down.
7. Lift crank into the left boss (**before** the deck), hook the pushrod.
8. Neck deck, then neck yoke; 2 screws through yoke and board, 1 screw on the deck's left (a yoke tab holds the right).
9. Head servo from above, 2 screws, the horn (blackened with a marker), then `servo_hood` astride the servo.
10. Bench, rear half: AHT20, glue its lid. Front half: face plate, **camera, then LCD (glue), then IR parts**.
11. Rear half down onto the yoke: 2 horn screws, pivot screw.
12. Front half from the front, 2 side screws, glue the ear caps.
13. Bench: speaker and lid into the rear cover, 1 screw.
14. Plug J8 and J21, test. Rear cover straight down behind the head, 2 side screws.
15. J12 through the side window, press in `j12_door` (sand it if it is tight, a dot of glue if it is loose). Wheels, lift fork (spread the arms over the journals), tracks.

## Screws to buy (not in the BOM)
| Screw | Qty | Where |
|---|---:|---|
| M1.6x3 machine | 4 | motors |
| M2x4 self-tapping | 2 | head horn |
| M2x5 | 12 | tray 4, head join 2, rear cover 2, pivot 1, lid 1, deck 1, arm left 1 |
| M2x6 | 3 | head servo 2, arm right 1 |
| M2x12 | 4 | board and yoke 2, idler axles 2 |
| M3x4 pan head steel | 2 | dock contacts, each with washer and ring lug |

Also: 1.0 mm steel wire about 45 mm, 2 magnets 5x2, mic gasket tube, glue.

## Printing
Trial slices of the layout solids (OrcaSlicer, PETG, 0.2 layers, before the Fusion finishing; nothing was printed):

| Part | Face on the bed | Contact mm2 | Support g |
|---|---|---:|---:|
| chassis | floor | 3504 (was 13) | 4.2, on open faces |
| rear_cover | deck | 1601 (was 33) | 2.7, under fender tops and rear slope |
| servo_hood | top | 490 | 0 |
| battery_tray | underside | 2277 (was 16) | 0 |
| head_front | **face** (+X) | 383 before the rim fillet | 1.3, in the plate recess and under the joining tongues |
| head_rear | split face | 270 | 3.0, in the AHT20 pocket, reached from the open front |
| neck_deck, neck_yoke | underside | 325, 29 | 1.5, 1.2, open from below; brim for the yoke |

The exported STL files (after the finishing) slice the same way: 22 parts, none failed, 118 g in all, 20 g of it support. lift_fork touches the bed with only 16 mm2 (hubs hang lower than the arms): print it with a brim. aht_lid and j12_door lie flat. All supports can be reached from an open side.

## What the check proves
Head in 25 positions (3 deg or less) and lift in 12 (5 deg or less), every pair that comes near, wires and cable included: no overlap above 0.5 mm3, moving parts keep 0.50, wires and the fixed cable keep 0.50 from what moves past them. The flat cable must stay 0.2 from every part it is not plugged into; contact is a fault. The two lift bearings are running fits. Thread engagement, insertion sweeps in 1 mm steps with driver access, wall thickness by ray casting, wire ends on the handoff holes, cable length, fold and lens side, keep-outs (antenna, USB, ToF, camera, IR, cliff, BOOT, RESET), face plate land, highest point of the head. Closure: visible area of every part that is not printed, from above, behind and in both iso views. Mass about 237 g (estimate), tip margin 21.6 or more.

**Not swept:** wires, cable, lift fork and tracks during assembly (flexible).

## Exceptions
- Horn screws hold 1.8 mm, the whole horn thickness, not 3.
- Walls under 1.2, each listed with position in `check_output.txt`: 0.7 in front of the magnets; 0.95 behind the J2 plug; 0.5 between axle hole and motor screws; 0.5..0.7 webs around the camera hole; 0.6 rims of the face plate beside the IR windows; 0.95 ear caps; 1.0 at the tongue ledge; 0.3 feather edge at the collar root.
- Outer skin 1.2..2.0 where forced: hood, fender undersides and tub walls beside the tracks, neck walls, head floor, tunnel roof, chin and shroud. Listed in the output.

## Open and weak
1. **The camera cable is still a model**, with only 3.3 to spare at -22. Check before printing with a paper strip 12.5 x 75: contact side, 3.5 insertion, where the flex leaves the camera block, and about 17 deg of sideways run-out that it must take as a twist over 60 mm.
2. The LCD board passes the servo ear with 0.57. A servo ear wider than 11.8 or an LCD board longer than 28.4 uses that up: measure both first.
3. What still shows at head 0: beside the hood on the left a strip of the camera cable (about 10 mm2 from above, 21 from the rear left); from the rear left the blackened servo horn inside the tunnel (about 20 mm2); a 0.2 seam and a slit with a little of the servo and the lower LCD edge; the board through the BOOT and RESET holes; from the front left, yoke and neck wires in the gap between head corner and neck wall (cable 9 mm2, wires 2). Head up, the servo shows from the front.
4. `j12_door` is held by a light press fit and by the arm hub in front of one corner, nothing else. J5 is reached only with tweezers through the neck deck.
5. Behind and below, the head has a wide recess for the hood; its lower rear corner is r11.5.
6. The audio module leaves 1.5 to the board edge for its wires.
7. Tight static gaps of 0.05..0.15 around wires, tray, deck and magnets.
8. Caliper before printing: servos and their lead exits, motors, encoder and M1.6 depth, camera, LCD, ToF, audio, AHT20, switch, plug heights, horn thickness.
