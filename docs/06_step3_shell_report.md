# Step 3 report: printable shell

Date: 2026-12-25. Geometry: commit `6775121`. Nothing has been printed or tried on real parts.

**Status: do not print the full set yet.** The model, exports and renders are complete, but an independent
check of the exported files found two major faults (F1, F2 below). They are not repaired.

## Results

| Check | Result |
|---|---|
| 22 STEP and 22 STL files | Pass: one closed solid each, STL watertight |
| Interference, head -22..+45 deg and lift -26..+20 deg, all combinations | Pass: no overlap, smallest moving gap 0.50 mm |
| LCD to head servo ear | Pass: 0.56 mm |
| USB-C, BOOT, RESET, sensors, microphone, antenna | Pass; power switch slot is doubtful (F5) |
| Assembly and screws | **Fail**: F1 and F2 |
| Walls under 1.2 mm | **Fail**: thin edges at the chin, fenders and head tunnel, cosmetic only |
| Trial slice, generic 220 x 220, 0.4 mm nozzle profile | 22 of 22 parts slice, 118.3 g with 20.3 g support |
| Size | L 117.9 / 124.6 / 120.6 (lift low / middle / high), W 69.8, H 84.0 mm |
| Balance | About 237 g (estimate), at least 21.6 mm inside the track contact |

Logs: `cad/export/verify_log.txt`, `cad/export/build_log.txt`, `cad/layout/check_output.txt`.

## Faults to repair

Major:

- **F1, `lift_fork`**: the screw of the left arm goes through the hub and clamps only the crank. The arm can
  come off sideways, and the bar has about 4.9 mm of free play each way. Repair: a closed web with a 2.4 hole
  as on the right hub, and a tighter flat. Add a check that each screw head bears on the part it holds.
- **F2, `chassis`**: the board slot at the rear is 1.70 high. The board is 1.6 +-0.16, and the trial slice
  gives a slot of exactly 1.60. The project check missed it because the board STEP is 1.52 thick. Repair:
  slot about 2.0 high (Z 33.0 to 35.0), 39.5 wide, checked with a 1.76 thick board.

Minor:

- F3: the battery has 0.15 mm of play in length and lies 0.10 from steel screw heads. Leave at least 51 mm,
  keep the screw heads away from the pouch, and add foam and an insulating sheet.
- F4: tight fits. Servo between the yoke posts 0.10, `neck_deck` 0.10, `aht_lid` 0.10, `speaker_lid` 0.05.
- F5: the switch slot is 0.55 off centre, and the stroke of the switch is not known.
- F6: the ToF module has no rear stop, so its 4 deg tilt depends on the glue.
- F7: the tracks have no tension, and the driven wheels are only a slip fit on their shafts.
- F8: `j12_door` can be pushed inwards.
- F9: `lift_fork` touches the bed with 16 mm2. Print it with a brim until it is changed.
- F10: a strip of camera cable, the servo horn and some wire are visible. With the head up, the servo shows
  from the front.

## Needs the user's approval

1. The head does not have the documented 26 mm front overhang, because the camera cable is 75 mm long.
2. The IR emitter sits behind the face plate, not on top of the head.
3. Items outside the BOM: M1.6x3 machine x4; self-tapping M2x4 x2, M2x5 x12, M2x6 x3, M2x12 x4; M3x4 pan head
   steel x2 with washers and ring lugs; about 45 mm of 1.0 mm steel wire; two 5x2 magnets; a microphone
   gasket tube; glue. The repair of F1 may change one screw.

## Before printing

- Measure with a caliper: servo ears (limit 11.8), LCD board length (limit 28.4), battery, power switch
  stroke, IR receiver, camera and cliff sensors.
- Try the camera cable route with a 12.5 x 75 mm paper strip. The drawn route has 3.3 mm to spare.
- The right lift arm must come off before the battery plug J12 can be pulled.

Assembly order, screw positions and print directions: `cad/layout/LAYOUT.md`. Rebuild steps: `cad/src/README.md`.

## Files

- `cad/vio_shell.f3d`: Fusion model
- `cad/export/step/`: 22 parts and `vio_full_assembly.step` (no wires, screws or camera cable)
- `cad/export/stl/`: 22 parts in print direction
- `cad/renders/`: 13 views
