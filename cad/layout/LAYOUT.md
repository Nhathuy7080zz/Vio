# Vio inner layout (Step 3, before styling)

Robot frame, mm: X forward from the rear wall, Y left, Z up from the floor. `make_layout.py` holds every number and writes `layout.json`; `layout.py` builds it in build123d; `check_layout.py` with `extra_checks.py` proves it (about 4 min, last run **PASS**, output in `check_output.txt`); `render.py` draws `renders/`. `layout.json` holds the printed parts as CSG, screws, keep-outs, joints, the assembly steps and, under `interfaces`, splits, bosses, windows, hull sections and radii.

## Shape and decisions
| Item | Value |
|---|---|
| Size | L 117.9 / 124.5 / 120.6 (lift low / middle / high), W 69.8, H 84.0 (81.4 head down, 83.3 head up) |
| Hull | Front and rear corners r6, rounded chin r6, rear deck sloping from Z 52.5 to 44.5. Fender bulges both sides, X 7..51, to \|Y\| 31.6 (camera cable fold inside the left one) |
| Neck | Two walls at \|Y\| 27..28.2 on the rear cover (outside the head, inside the lift arms). In front, a curved collar on the deck and a chin shroud on the head, both concentric with the head axis, over a closed pocket |
| Head | 51 W x 36.5 H x 27 D, X 58..85. Pivot (68, 46.5), -22..+45. Halves joined by side tongues and 2 screws under the ear caps |
| Camera cable | Leaves J21 lens side up, **one** flat fold turns it forward and inward, climbs over the lift crank, enters the camera from below, lens side forward, picture upright. 71.5 / 70.4 / 68.2 of 75 (slack 3.5 / 4.6 / 6.8) including 3.5 in J21 |
| Board | Faces Z 33.0 and 34.6. Right front post and audio module ride on the battery tray, so the front motor can be lowered in |
| J12 | Window in the right wall, X 46..54.9, Z 34.2..40.6: the plug goes straight out. J2..J5 are plugged before the board goes in |
| Speaker | Chamber X 18..44, Y -17.8..9.5, about 4.8 cm3 net (estimate), lid with 1 screw, 5 slots |
| Tracks | Centre rib 2.4 x 1.2 in a 3.2 wheel groove; D flat in driven bores; tread lugs 0.8 high, pitch 6, inside radius 14.5 (`TREAD`, described, not modelled) |
| Drive, lift | Unchanged: axles X 25 and 73, lift pivot (56, 43), radius 66, -26 / -2.5 / +20 deg, MG90S with 1.0 wire pushrod |

## Assembly (the order the sweeps check)
1. Chassis. Glue magnets from inside; dock screws with washers and ring lugs from below.
2. Motors: lower each one pulled 10 mm to the middle, slide out to its wall, 2 screws from outside.
3. Cliff sensors from below. Lift servo with horn, then switch, from above.
4. Battery tray: pass the left motor wires up through its slot; lower it 1.2 forward, slide back 6 above its seat, lower; 4 screws.
5. Mic tube (from inside), audio module, ToF, battery with thermistor.
6. Solder wires and servo leads to the board. Plug J2, J3, J4, J5. Lower the board nose up 5 deg and 1.5 forward, slide the tongues in, lay the nose down.
7. Lift crank into the left boss (**before** the deck), hook the pushrod.
8. Neck deck, then neck yoke; 2 screws through yoke and board, 1 screw on the deck's left (a yoke tab holds the right).
9. Head servo from above, 2 screws, then the horn.
10. Bench: AHT20 into the rear half, glue its lid. Face plate, LCD (glue), camera, IR parts into the front half.
11. Rear half down onto the yoke: 2 horn screws, pivot screw.
12. Front half from the front, 2 side screws, glue the ear caps.
13. Bench: speaker and lid into the rear cover, 1 screw.
14. Plug J8 and J21, test. Rear cover straight down, 2 side screws.
15. J12 through the side window. Wheels, lift fork (spread the arms over the journals), tracks.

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

## What the check proves
No overlap above 0.5 mm3 at head -22, 0, +45 with the lift low, middle, high. Moving parts keep 0.50; the two lift bearings are running fits. Thread engagement (3 mm in plastic, or the metal thread). Insertion sweeps in 1 mm steps and driver access at each step. Wall thickness by ray casting. Soldered wire ends on the handoff holes. Wires and fixed cable 0.5 from moving parts. Cable length, fold and lens side. Board, servo and cable hidden from front and sides at head 0 above Z 40.7. Keep-outs (antenna, USB, ToF, camera, IR, cliff, BOOT, RESET). Mass about 234 g (estimate), tip margin 21.6 or more.

**Not swept:** wires, cable, lift fork and tracks (flexible).

## Exceptions
- Horn screws hold 1.8 mm, the whole horn thickness, not 3.
- Walls under 1.2 (each listed with position in `check_output.txt`): 0.7 in front of the magnets; 0.95 behind the J2 plug; 0.5 between axle hole and motor screws; 0.25..0.7 webs between face openings and the rims around the IR receiver and camera holes; 0.95 ear caps; small slivers at the tongue ledge, chin, collar root and one head corner.
- Outer skin 1.2..2.0 where forced: fender undersides and tub walls beside the tracks, neck walls (1.2), head floor, chin and shroud. Listed in the output.

## Open and weak
1. **The camera cable is still a model.** Check before printing with a paper strip 12.5 x 75: contact side, 3.5 insertion, where the flex leaves the camera block, and about 18 deg of sideways run-out that it must take as a twist over 60 mm.
2. From above and behind, servo and cable show in the gap between rear cover and head; a sliver of the audio module shows from high in front; 2.7 mm2 of servo shows at the lift bearing from the right.
3. J12 window is an open hole under the right arm (no door).
4. Head overhang is gone (docs 01, 03 say 26 mm) and the head is 2 mm shorter than before; the IR emitter is behind the face, not on top.
5. The chin shroud prints as a bridge; neck walls, shoulders and lift bosses need 45 deg chamfers or supports.
6. Tight static gaps of 0.05..0.15 around wires, tray, deck and magnets.
7. Caliper before printing: servos and their lead exits, motors, encoder and M1.6 depth, camera, LCD, ToF, audio, AHT20, switch, plug heights, horn thickness.
