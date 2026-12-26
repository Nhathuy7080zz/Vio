# Step 3 report: printable shell, Vector style

Date: 2026-12-26. Nothing has been printed or tried on real parts.

**Status: the design is complete and passes every check on the computer. Measure the parts named under "Open points"
before printing the parts they sit in.**

Print order: first the small test parts (one track, `lift_crank`, `ear_spacer`), the chassis last.

## What changed since the first version

The user asked for the look of Anki Vector: the back wraps round the head, and the front wheels are larger
than the rear wheels.

| Topic | Before | Now |
|---|---|---|
| Head servo | in the body | inside the head, turned about its own shaft; one servo ear is cut off |
| Battery | low in the body | upright in the raised back, comes out upwards through a lid with one screw |
| Wheels | all equal | front 34 mm, rear 26 mm with track |
| Lift | parallelogram behind the wheel | bent arms that clear the front wheel, driven by a four-bar link |
| Printed parts | 22 | 25 (23 and two TPU tracks) |

**For the firmware (Step 4):** the left track is driven by the large front wheel, the right track by the small
rear wheel. For equal track speed the right motor must turn **1.333 times** as fast as the left one, and the
encoder counts per mm differ (13.9 left, 18.6 right). Common top speed without load is 232 mm/s; the patrol
speed of 150 mm/s is still reached.

## Results

| Check | Result |
|---|---|
| Layout check, 11 parts | Pass (`cad/layout/check_output.txt`) |
| 25 STEP and 25 STL files, same check on the exported solids | Pass (`cad/export/verify_log.txt`) |
| Head -22..+45 deg and lift -26..+20 deg, all combinations | no overlap; 0.6 mm between head and back at every tilt |
| Camera cable | 3.8 mm to spare at +45 deg, calculated shape |
| Antenna | battery 15.3 mm, speaker 13.3 mm away |
| Trial slice, generic 220 x 220 bed, 0.4 nozzle | 25 of 25 slice; 159 g with 30 g of support, about 17 h |
| Size | L 113.5 / 121.5 / 118.2 (lift low / middle / high), W 69.8, H 84.0; highest point of the head travel 85.3 |
| Balance | about 262 g (estimate), at least 20 mm inside the track contact in every pose |

## Independent checks

Two reviewers attacked the layout before it was built: 25 findings, 3 of them critical. All critical and major
ones were reproduced by measurement and repaired. The worst: both servos had been modelled 3.7 to 4.3 mm too
short, the motors of the chosen shop carry another encoder board, a 52 mm long cell did not fit, and the lever
of the switch did not pass its slot. `cad/layout/LAYOUT.md` lists what sizes the geometry accepts now.

A third reviewer measured the exported STEP files with own tools and own models of the servos, motors, cell
and board: **pass**, 4 minor findings. The bed of the lift servo and a chassis edge beside plug J4 were
corrected afterwards and exported again; that last correction was checked by the project's own checks only.
The other two are notes in `LAYOUT.md`: a floor chamfer that only exists in Fusion, and the thin first turn
of the two side screws of the neck (cut the thread slowly, tighten lightly).

## Open points

- **Measure the ToF board (VL53L8CX module) before printing the chassis.** No drawing of it exists, and its seat is part
  of the longest print (4 h 16 min).
- Servo, motor and switch sizes come from shop drawings. Measure them in the order given in `LAYOUT.md`.
- Try the camera cable with a 12.5 x 75 mm paper strip first.
- The short end of the pushrod snaps into the crank. This was reasoned from the gaps, not simulated.
- `neck_yoke` touches the bed with only 40 mm2: 8 mm brim and a snap-off bar, see `LAYOUT.md`.
- BOOT and RESET can only be reached with the rear cover off (2 screws).
- Fusion refused two small edge chamfers (one floor edge of the chassis, one short piece of the seam groove of
  `head_rear`). Only the look is affected.

## Needs the user's approval

1. The IR emitter sits behind the face plate, not on top of the head.
2. Items outside the BOM: screws, 1.0 mm steel wire, two 5 x 2 magnets, an XH 2-pin extension lead with an
   inline plug pair, foam, tube, tape and glue. Quantities: `LAYOUT.md`, "Screws to buy".

## Files

- `cad/vio_shell.f3d`: Fusion model with editable features
- `cad/export/step/`: 25 parts and `vio_full_assembly.step` (no wires, plugs or screws)
- `cad/export/stl/`: 25 parts in print direction
- `cad/renders/`: 18 pictures, overview in `sheet.png`
- `cad/layout/LAYOUT.md`: assembly, screws, printing, caliper list
- `cad/src/README.md`: how to rebuild, export and check
