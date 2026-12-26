# Handoff: Step 2 (main PCB) to Step 3 (shell)

> **Start with [HANDOFF.md](HANDOFF.md).** It holds the current state and lists what is outdated here.

Written 2026-12-25 for the finished board, after its second audit ([05_step2_layout_report.md](05_step2_layout_report.md), section 12). Every position below was measured twice, on `pcb/Vio.kicad_pcb` and on the exported 3D model. Units are mm.

## 1. Read this first

| File | Use |
|---|---|
| `pcb/3d/vio_rev_a_main_board.step` | The board with all soldered parts. Build the shell around it |
| [01_system_architecture.md](01_system_architecture.md), sections 3 to 7 and 10 | Fields of view, air pocket of the AHT20, speaker chamber, neck wiring |
| [03_component_dimensions.json](03_component_dimensions.json) | `components[]`: size of every bought part. `estimated_envelope`: front bay, speaker chamber, height stack |

The robot is locked at about 120 x 65 x 81 mm, each +-5. The board, the parts list and the arrangement below are locked too. Change them only with the user's approval.

## 2. Coordinates

**Board** (used in every table): x runs from the antenna edge to the front, y from the USB edge to the other long edge, exactly as in KiCad. The upper face carries the ESP32-S31 and faces up in the robot. The battery face looks down.

**Robot** (the frame of `estimated_envelope` in `03`): X forward from the outer face of the rear wall, Y to the robot's left, Z up from the floor, Y = 0 on the centre line.

**Mind the 13 mm between the two.** The speaker chamber at X = 18 to 44 is x = 5 to 31 on the board.

| Robot | From the board | From the STEP file |
|---|---|---|
| X | x + 13 | X + 13 |
| Y | y - 19.5 | -Y - 19.5 |
| Z, upper face | 32.6 | 32.6 - Z |
| Z, battery face | 31.0 | |

So the STEP model is turned by 180 degrees about its X axis and moved. Its origin is the corner at the antenna and USB. USB-C ends up on the robot's **right**.

The STEP board body is only 1.52 thick, and the parts on the upper face float 0.09 above it. Use 1.6 for the real board (+-0.16).

## 3. Board and mounting

| Item | Value |
|---|---|
| Board | 58.0 x 39.0 x 1.6, square corners |
| Antenna | Module sticks out to x = -6.0, between y = 13.3 and 31.3 |
| Front screw holes | 2.2 for M2, at (55.39, 2.52) and (55.51, 36.29). **They are not symmetric** |
| Largest boss or screw head around each hole, both faces | 4.9 |
| Rear tongues on the edge x = 0 | Grip x = 0 to 1.2 only, at y = 0.4 to 6.4 and y = 32.6 to 38.6 |

## 4. Heights

| Face | Limit | Highest parts |
|---|---:|---|
| Upper | 3.5 | Coils L1 to L3 3.5, USB-C 3.3, module 3.1, J5 3.0, buttons 2.5 |
| Upper, only x = 31 to 45.2 | 5.8 | J12 5.8 at x 33.8 to 41.4, y 0.2 to 7.5. J8 4.35 at x 31.8 to 35.4, y 23.6 to 33.6 |
| Battery | 3.0 | J2, J3, J4 3.0, IMU module 2.8, diodes 2.4, C1 and C2 2.1 |

- The sockets are 3.0 +-0.3 in their drawing. Plan 3.3 on the battery face and 3.8 on the upper face.
- Not in the model: the J12 pins stick 1.9 out of the battery face at (36.35, 7.8) and (38.85, 7.8) until trimmed. The IMU pins come through to the upper face at y = 26.75 and 36.91, x = 35.7 to 50.9. Cut wire ends add about 1 on either face.
- The button drawing says 2.0 high, the shop title 2.5. Design the pin or key for both.

## 5. Connectors, buttons and wire holes

| Ref | For | Face | Body x | Body y | Opens towards | Height of the opening above the face |
|---|---|---|---|---|---|---|
| J1 | USB-C | Upper | 18.2 to 27.1, centre 22.65 | 0.0 to 7.3 | y = 0, right side of the robot | Centre 1.6 |
| J12 | Battery, XH 2-pin | Upper | 33.8 to 41.4 | 0.2 to 7.5 | y = 0, right | Full height 5.8 |
| J5 | Head sensors, 6 wires | Upper | 43.3 to 51.3 | 0.6 to 5.6 | y = 0, right | 0 to 3 |
| J8 | LCD, 8 wires | Upper | 31.8 to 35.4 | 23.6 to 33.6 | **Up** | Plug adds height, see section 7 |
| J21 | Camera, 24-way flat cable | Upper | 1.8 to 21.1 | 33.3 to 38.5 | y = 39, left | 0 to 2 |
| J2 | ToF, 6 wires | Battery | 35.6 to 43.6 | 0.6 to 5.6 | y = 0, right | 0 to 3 |
| J4 | Cliff sensors right | Battery | 8.4 to 16.4 | 0.6 to 5.6 | y = 0, right | 0 to 3 |
| J3 | Cliff sensors left | Battery | 12.4 to 20.4 | 33.4 to 38.4 | y = 39, left | 0 to 3 |
| SW2 | BOOT | Upper | Centre 28.85 | Centre 28.28 | Pressed from above | Top 2.5 |
| SW3 | RESET | Upper | Centre 3.05 | Centre 10.55 | Pressed from above | Top 2.5 |

The holes go through, so a wire can leave on either face.

| Soldered wires | Row, first to last hole |
|---|---|
| M1 left motor, 6 | y = 37.85, x 22.7 to 32.7 |
| M2 right motor, 6 | y = 11.20, x 26.0 to 36.0 |
| SV1 head servo, 3 | y = 26.69, x 21.7 to 25.7 |
| SV2 lift servo, 3 | x = 31.25, y 17.3 to 21.3 |
| SW1 power switch, 2 thick wires | x = 53.98, y 6.7 and 9.7 |
| MOD1 audio module, 11 | x = 56.82, y 12.4 to 32.4 |
| J6 dock contacts, 2 | y = 32.82, x 23.7 and 26.3 |
| RT1 battery thermistor, 2 | y = 16.10, x 23.9 and 26.4 |

## 6. What the shell must keep clear

- **Antenna:** 5 of air behind the module end, plastic only. No metal, battery, speaker, wire bundle, screw or conductive filament in x = -13 to 0 over the whole width, above or below. Magnets and dock contacts stay as low and as far away as the design allows.
- **USB-C:** opening about 13.5 x 8 for the plug body, centred on x = 22.65 and Z = 34.2. The socket ends flush with the board edge, so the plug body needs a pocket that brings its face to within about 1 of the board edge.
- **BOOT and RESET** need a pin hole or a flexible key. They are only used for flashing and recovery.

## 7. Solve these first

These are the tight spots. The board cannot change, so the shell has to answer them.

1. **The sockets open sideways, and a 40 wide inner body leaves only 0.5 beside the board.** Their mouths lie 0.2 to 0.6 inside the board edge. Plan at least 3 beyond the edge for the SH1.0 plugs and the camera cable, and 5 for the battery plug J12 *(est., no mated drawing exists)*. On the right side that is x = 8 to 17 and x = 33 to 52, on the left side x = 1 to 22.
   - J12, J5 and J21 are on the upper face, above Z = 32.6. The hull can simply be wider there, over the tracks.
   - **J2, J3 and J4 are the hard ones.** They are on the battery face: their plugs lie at Z = 28.0 to 31.0, right above or beside the track top at Z = 29. A floor must separate wire and track. Move the tracks out or the board up by 1 to 2 if needed, within the +-5.
2. **J8 opens upwards.** Plug and wire bend need more than the 4.35 of the socket. It sits in the 14.2 strip between speaker chamber and head servo, together with J12.
3. **The front screw posts pass the battery.** The holes are at Y = -17.0 and 16.8, and the battery is 34 wide (Y = -17 to 17) and 50 long. The battery must end behind x = 52, and must not reach under the antenna.
4. **Camera cable:** 75 long, from J21 at the left rear, up through the neck, to the camera in the head. Check its length at head -22 and +45 degrees.
5. **Many bought modules were sized from photos** (`needs_caliper_check: true` in `03`): ToF, audio, LCD, camera, servos, motors, battery, switch. Give their pockets 0.4 to 0.5 per side and an adjustable or glued fixing. State every assumption in the log, so the user can measure before printing.

## 8. Open on the PCB side, not blocking the shell

- The layout waits for the user's approval. Nothing is ordered.
- The paper check of J21, J12, the IMU module and an SH1.0 socket, and the meter check of the camera cable, are still to be done by the user.
