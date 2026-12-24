# 05 - Step 2 report, Session 2B (PCB layout)

Written 2026-12-25. **The board is laid out and routed at the approved 58 x 39 mm. It waits for the user's approval. Nothing has been ordered.**

Side facing up, with the ESP32-S31:

![Upper side](img/layout_bottom.png)

Side facing the battery:

![Battery side](img/layout_top.png)

The module, the USB, battery and camera sockets, the coils, the buttons, the IMU module and F2 are plain boxes of the right size and height.

## 1. Result

| Check | Result |
|---|---|
| Board | 58 x 39 mm, 4 layers, 1.6 mm, 173 parts, 553 vias |
| KiCad DRC with JLCPCB limits | **0 errors, 0 unconnected, 0 schematic parity issues** |
| DRC warnings | 5, harmless (section 6) |
| `pcb/tools/verify_schematic.py` | 25 of 25. The schematic did not change |
| ERC | 0 errors, 2 known warnings (DRV8833 sense pins on ground) |
| Fixed placement rules | All met, measured by a script (section 3) |
| Independent review, two rounds | 0 critical, 0 major. 16 minor findings, 13 fixed and 3 accepted (section 5) |
| Second audit after the layout | No fault in the copper. Polarity marks and three documents corrected (section 12) |

**To look at it:** open `pcb/Vio.kicad_pro` in KiCad 10, then the PCB editor.

**To check it again:**

```
"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb drc --schematic-parity --severity-all pcb/Vio.kicad_pcb
python pcb/tools/verify_schematic.py
```

## 2. How the copper is used

| Layer | Use |
|---|---|
| F.Cu (top, faces the battery) | Signals, battery and protection copper, ground fill |
| In1 | 3.3 V plane, with separate areas for the battery and 5 V rails |
| In2 | Ground plane without any track or cut |
| B.Cu (bottom, faces up) | Converters, module, USB, ground fill |

- **Converters.** Chip, diode, coil and capacitors sit together on the bottom. The switch nodes stay on one layer and pass under the chip, away from the feedback resistors.
- **USB.** 0.23 mm tracks with a 0.15 mm gap, about 91 ohm. The two lines differ by about 1.5 mm. Ground lies under the pair on both of its layers.
- **Clearance** is 0.14 mm or more. JLCPCB allows 0.10. Every via is 0.45/0.2 or 0.6/0.3 mm, which costs nothing extra.
- **Hand soldering.** Ground pads have thermal spokes, so an iron can heat them.

### Losses in the copper

Calculated from the finished copper, vias included, at 20 C:

| Path | Resistance | Current | Drop | Most in one via |
|---|---:|---:|---:|---:|
| Battery plus, J12 to Q1 | 4.1 mohm | 2.1 A | 9 mV | 0.64 A |
| Battery minus, J12 to Q9 and Q10 | 3.4 mohm | 2.1 A | 7 mV | 0.73 A |
| VSW, switch to the servo boost | 31 mohm | 1.9 A | 58 mV | 0.57 A |
| VSW, switch to the motor driver | 25 mohm | 0.8 A | 20 mV | 0.55 A |
| Servo 5 V, fuse to the far servo | 32 mohm | 0.65 A | 21 mV | 0.65 A |
| 3.3 V, JP1 to the ESP32-S31 | 21 mohm | 0.48 A | 10 mV | 0.48 A |
| 5 V input, dock diode to the power path | 29 mohm | 1.4 A | 40 mV | 1.4 A |
| USB socket to D1 | 4.2 mohm | 1.5 A | 6 mV | 1.5 A |

From the battery to the servo boost the copper loses about 80 mV in a servo stall. That comes on top of the cell's own drop in the load test of [01](01_system_architecture.md), section 8.

## 3. Placement rules

| Rule | On the board |
|---|---|
| Battery side at most 3.0 mm high, upper side at most 3.5 mm | Met. J8 and J12 are the only taller parts |
| J8 and J12 between x = 31 and 45.2 mm | J8 32.5 to 35.5, J12 33.8 to 41.4 |
| Antenna 6 mm outside the board, no copper there | Met |
| Nothing opposite the module's inner pads, no via in a pad | Met. Eight vias sit between the parts of the middle ground pad |
| Converter loops within 5 mm | Longest distance between two pads: 3.0 mm |
| USB on the low-y long edge, 8 mm from the antenna end | Starts at x = 17.3 mm |
| Camera socket faces up, mouth at a board edge | Mouth at y = 39 mm |
| No via or foreign track under the SH1.0 metal strips | Met |
| C29 next to module pin 3 | Directly opposite it, on the other side |

**For the shell (Step 3):** the two rear tongues may grip the edge x = 0 to 1.2 mm only at **y = 0.4 to 6.4** and **y = 32.6 to 38.6 mm**. Next to the module, the reset button SW3 and some capacitors are in the way.

The positions in `pcb/floorplan_58x39.csv` were only the starting point. `pcb/Vio.kicad_pcb` is now the only source.

## 4. Freerouting comparison

Same placement, 25 minutes, analytics off, result checked with KiCad's DRC:

| | Own router | Freerouting 2.6.0 |
|---|---:|---:|
| Open connections | **0** | 19 |
| VSW (2 A) drawn at 0.15 mm | 0 mm | 89 mm |

The own router's result was kept.

## 5. Independent review

Reviewers who did not make the layout worked from the pad coordinates, the drawings and the data sheets. In round 1, a further reviewer tried to disprove every finding.

- **Connectors and polarity: no fault.** J21, J12, J1, J2 to J5, J8, the module, all six diodes, the four tantalum capacitors, all chips and all wire names were derived again from the coordinates.
- **Fixed after round 1:** the battery and converter currents ran through single vias, C40 and the camera ground had too few vias, unfitted resistors looked like normal parts on the assembly drawing, some test pads had no name, and the tongue positions were not written down.
- **Fixed in [01](01_system_architecture.md):** the first power-up could not work as written. The switch wires came only after the voltage check, so both readings would have been 0 V.
- **Fixed after round 2:** three part numbers stood closer to a neighbour, AUDIO ran into a wire name, the power-up step did not say to remove power before closing JP1, and the assembly drawing now warns that the stripe on the tantalum capacitors C1 to C4 is **plus**, the opposite of aluminium capacitors.
- **Accepted, with the reason:**
  - The dock's 5 V line squeezes between two motor holes of M2 on 0.6 mm of 0.2 mm track. At 1.4 A it loses about 3 mW and warms by well under 1 C, because wide copper starts on both sides.
  - The 5 V input still passes some layer changes through one 0.3 mm via, at up to 1.5 A. That is a loss of about 3 mW each. There was no room for a second one.
  - The outline lines of KiCad's stock footprints are 0.12 mm wide, below JLCPCB's 0.15 mm for legends. They may print faintly. All text is 1.0 mm high with 0.15 mm lines.

## 6. DRC warnings

All five say that an outline is cut by the board edge. Two belong to the USB socket, which reaches the edge on purpose. Three belong to the module's antenna, which hangs outside.

## 7. 3D model for the shell

The shell session starts from [HANDOFF_STEP2_TO_STEP3.md](HANDOFF_STEP2_TO_STEP3.md), which has all positions.

`pcb/3d/vio_rev_a_main_board.step`. Units are mm. The origin is the board corner at the antenna end and the USB side. x runs to the front, y is negative across the board, and **+z is the battery side**, so turn it over to see the robot from above.

Heights were measured on the exported model, from the board surface:

| Side | Highest parts |
|---|---|
| Battery side, limit 3.0 mm | J2 to J4 3.0, IMU module 2.8, diodes 2.3, 100 uF capacitors 2.1 |
| Upper side, limit 3.5 mm | Coils 3.5, USB socket 3.3, module 3.1, J5 3.0. In the tall strip: J12 5.8, J8 4.35 |

- **No spare height.** J2 to J4 and the coils use the whole limit. Leave a gap for tolerances in the shell.
- **Not in the model:** solder joints, wires and wire ends, plugs in the sockets, and the modules that hang on wires.
- The SH1.0 sockets are 3.0 +-0.3 mm in their drawing, so plan 3.3 mm on the battery side.
- Every height agrees with [03](03_component_dimensions.json) within 0.25 mm. The heights of the IMU module, the camera socket and F2 are estimates there, so measure the real parts.

## 8. Choices made during the layout

- Own router instead of Freerouting (section 4).
- 0.45/0.2 mm vias, because JLCPCB charges nothing extra for them.
- Part numbers that would be ambiguous are not printed. The assembly drawing has them all.
- Names on the test pads are short: 5VL is +5V_L, 5VS is +5V_S, 3VB is the buck output before JP1.
- The 3D path in Espressif's footprint now points to the box model. The pads and outlines in that file did not change.

## 9. Not certain

| Point | Why |
|---|---|
| USB impedance | About 91 ohm is calculated, not measured. The order settings do not ask JLCPCB for impedance control |
| Copper losses | Calculated for nominal copper at 20 C. Real copper may be thinner |
| Converter noise and 3.3 V ripple | Only the first board can show it |
| Wi-Fi range | The antenna is clear of copper, but it was not simulated |
| Camera socket, IMU module and battery socket footprints | Drawn from shop drawings, partly scaled. The paper check decides |
| Hidden pads under the module | No via lies in a pad, but hand soldering without a stencil is the largest risk of the build |

## 10. Open before the PCB is ordered

| Item | Who |
|---|---|
| **Approve this layout** | User |
| **Paper check:** print `pcb/print/vio_rev_a_papercheck_1to1.pdf` at 100%. The rulers must measure 50 mm. Lay on the real BMI160, one SH1.0 socket, J21 and J12 | User |
| **Camera cable, one meter check:** contacts facing you, end down. Contacts 2 and 15 from the right should beep together | User |
| ESP32-S31 module in hand | User |
| Stencil: yes or no (+81.654 VND, recommended for the hidden pads) | User |
| JLC coupon expires 2027-01-21 | User |

### Order settings

4 layers, 58 x 39 mm, 5 pieces, 1.6 mm, stackup JLC04161H-7628, HASL **with lead**, outer copper 1 oz, inner 0.5 oz, vias tented, smallest via 0.2 mm hole with 0.45 mm pad. No panel, no assembly.

### Open after the order

The six measurements in [04](04_step2_gate_report.md), section 6, still apply to the first board.

## 11. Files

| Path | Content |
|---|---|
| `pcb/Vio.kicad_pcb` | The board |
| `pcb/Vio.kicad_pro`, `pcb/Vio.kicad_dru` | Net classes and JLCPCB limits, read on 2026-12-25 from their [capabilities page](https://jlcpcb.com/capabilities/pcb-capabilities) |
| `pcb/3d/vio_rev_a_main_board.step` | 3D model for the shell |
| `docs/HANDOFF_STEP2_TO_STEP3.md` | Positions, heights and tight spots for the shell |
| `pcb/libs/3d`, `pcb/tools/make_models.py` | The box models and the script that writes them |
| `pcb/print/vio_rev_a_papercheck_1to1.pdf` | 1:1 print for the paper check |
| `pcb/print/vio_rev_a_assembly.pdf` | Every part with reference and value, and a list of the test pads. The board has room for only 51 of the part numbers, so solder with this drawing |

## 12. Second audit, 2026-12-25

A different session checked the finished board again with its own script, three reviewers with separate topics (circuit, fabrication and soldering, parts and 3D) and a fourth who tried to disprove their findings.

**Passed**

- ERC 0 errors, DRC 0 errors, 0 unconnected, 0 parity issues, run on a clean export of the commit. No rule was silenced and no exclusion is stored.
- All 568 pads carry the reviewed net. BOM quantities, part names and the 56 rows of the pin map agree.
- Pads 42 to 61: all present, sizes as in the data sheet, no via in or touching a pad, nothing opposite. The nearest via hole is 0.20 mm away, on the same net and covered by solder mask.
- Antenna: no copper, part or screw at x < 0 on any layer.
- Fabrication files: one closed 58 x 39 mm outline, no panel and no cut line. Smallest hole 0.2 mm, smallest mask web 0.20 mm.
- Copper resistances of section 2 were calculated again with a separate program and agree.

**Corrected**

| Finding | Change |
|---|---|
| The polarity mark of the tantalum capacitors C1 to C4 looked like the cathode mark of a diode. Reversed, they can burn | A + is printed at the positive end. For C2 it is under the part, because there is no room beside it |
| `main_board_count` in [03](03_component_dimensions.json) was wrong for 15 groups, and the side table in [01](01_system_architecture.md) was old | Both now follow the board |
| [01](01_system_architecture.md) and [02](02_bom.md) still asked for a camera cable check "before layout" | Replaced by the meter check of section 10 |
| The sockets need more room at the board edges than the planned 40 mm body gives | Written into the Step 3 handoff. The board stays as it is |

**Left as it is:** C45 is 100 nF where the DRV8833 data sheet asks for 10 nF. [04](04_step2_gate_report.md) already accepts this and asks for a start-up check on the first board. The pads fit a 10 nF part if you want to follow the data sheet.
