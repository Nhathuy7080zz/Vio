# 04 - Step 2 report, Session 2A (schematic)

> Update 2026-12-25: the PCB is laid out and waits for approval. See [05_step2_layout_report.md](05_step2_layout_report.md).

Written 2026-12-24. **The schematic is finished and checked offline. The PCB is not started.** The first placement test failed at 54 x 39 mm. The user then approved option B: a 58 x 39 mm board with soldered servo leads.

## 1. Status

| Item | Result |
|---|---|
| Board | 58 x 39 mm, 4 layers. The robot becomes about 120 mm long |
| Schematic gaps 13 to 17 | Closed, with sources (section 2) |
| Schematic | KiCad 10, root sheet and 4 sub-sheets. 173 parts on the board, 119 nets |
| ERC | 0 errors, 2 warnings (explained in section 5) |
| Match with `01`, `02` and `03` | `pcb/tools/verify_schematic.py`: 25 of 25 checks pass |
| Missing footprints | 0. 34 different footprints, all in KiCad 10 or `pcb/libs` |
| Placement at 58 x 39 mm | Fits with the final part list, but tightly (section 4) |
| Landed cost | 2.202.467 VND, 1.254 less than before |

**To continue:** open `pcb/Vio.kicad_pro` in KiCad 10, then start Session 2B with "Update PCB from Schematic".

## 2. Schematic gaps, closed

### Gap 13: camera pin order

| Pin | Signal | Pin | Signal | Pin | Signal | Pin | Signal |
|---:|---|---:|---|---:|---|---:|---|
| 1 | STROBE (leave open) | 7 | VSYNC | 13 | XCLK | 19 | Y2 |
| 2 | AGND | 8 | PWDN | 14 | Y8 | 20 | Y5 |
| 3 | SIO_D | 9 | HREF | 15 | DGND | 21 | Y3 |
| 4 | AVDD 2.8 V | 10 | DVDD 1.2 V | 16 | Y7 | 22 | Y4 |
| 5 | SIO_C | 11 | DOVDD | 17 | PCLK | 23 | Y1 (leave open) |
| 6 | RESETB | 12 | Y9 | 18 | Y6 | 24 | Y0 (leave open) |

Three independent sources agree:

- [Arducam OV2640 pin table](https://www.arducam.com/blog/ov2640-vs-ov7670-detailed-comparisons-and-resources/), all 24 pins.
- [ESP32-S31-Korvo-1 schematic](https://dl.espressif.com/schematics/esp32-s31-korvo-1-schematics.pdf), page 3, connector J4, pins 2 to 22.
- [ESP32-CAM V1.6 schematic](https://raw.githubusercontent.com/SeeedDocument/forum_doc/master/reg/ESP32_CAM_V1.6.pdf), connector Cam1. **It numbers the socket from the other end:** its pin n is camera pin 25 - n.

**Which end is pin 1:** on the right, with the bare contacts facing you and the cable end down. The J21 footprint is drawn for that. The user's cable has no printed numbers, but its contacts are on the side away from the lens, and it looks the same as [this photo from the Armbian forum](https://forum.armbian.com/uploads/monthly_05_2016/post-1273-0-36896200-1464252773.jpg). There:

- Ground is on contacts 10 and 23, counted from the left. That is 15 and 2 from the right: DGND and AGND.
- The two leftmost contacts have no track. They are pins 24 and 23, Y0 and Y1, which an 8-bit module leaves open.

Counting from the left instead would put ground on DVDD and Y1, which is impossible. The numbers written on that photo run from the left, so they are **not** the camera's pin numbers.

**Not measured yet:** the cable itself. See section 7.

### Gap 14: data bits, RESETB and PWDN

- CAM_D0 to CAM_D7 (GPIO46 to 53) connect to Y2 to Y9, in that order. Korvo-1 page 3 wires DVP_Y2 to GPIO46 through DVP_Y9 to GPIO53, and PCLK, VSYNC and HREF to GPIO54, 56 and 57. That is the same as the pin map in `01`.
- PWDN is active high with an internal pull-down. Tie it to ground.
- RESETB is active low with an internal pull-up. Use 10 k to DOVDD and 1 uF to ground.
- Source: [OV2640 datasheet v1.6](https://www.uctronics.com/download/cam_module/OV2640DS.pdf), table 3, pins B6 and C6.

### Gap 15: camera I/O voltage

**Feed DOVDD and the I2C0 pull-ups from 3.26 V. Keep 2.8 V for AVDD only.**

| | DOVDD = 2.8 V | DOVDD = 3.26 V |
|---|---:|---:|
| Camera high level, 0.9 x DOVDD | 2.52 V | 2.93 V |
| S31 threshold, 0.75 x 3.26 V | 2.445 V | 2.445 V |
| Margin | 75 mV | **489 mV** |

- The datasheet allows DOVDD from 1.71 to 3.3 V (table 6). The 0.9 factor is scaled from its 1.8 V figures. The absolute maximum is 4.5 V (table 5).
- With worst-case parts the rail could reach 3.36 V, 60 mV above the recommended limit. The ESP32-CAM also runs DOVDD directly from its 3.3 V rail.
- S31 threshold: [SoC datasheet v0.6](https://documentation.espressif.com/esp32-s31_datasheet_en.pdf), table 5-4.

### Gap 16: sixth ToF wire

- The six wires are 3.3 V, GND, SDA, SCL, LPn and **INT**. INT goes to a test pad. Firmware polls the sensor.
- On the module, bridge **both** SPI_I2C_N and NCS to GND. They are neighbouring pins. The datasheet says NCS is not used in I2C mode and should be pulled to ground.
- Boards of this type pull all these pins high by default, which would select SPI. See the [Pololu 3419 pin table](https://www.pololu.com/product/3419).
- Source: ST DS14161 rev 7, table 3 ([copy](https://datasheet.lcsc.com/datasheet/pdf/7f4bc14e797e6799c474b8931a563702.pdf)).

### Gap 17: BMI160 supply

- Join VIN and 3V3 on the module and feed both from 3.26 V.
- The regulator in a [clear seller photo](https://electropeak.com/gy-bmi160-module-6dof-6-axis-angular-velocity) is marked 662K, the usual mark of a 3.3 V XC6206. It cannot regulate from 3.26 V, so bypass it.
- The chip accepts 1.71 to 3.6 V on VDD and 1.2 to 3.6 V on VDDIO. CS to 3.3 V selects I2C, and SDO to GND gives address 0x68. Leave INT2, SDX, SCX and OCS open.
- Source: [BMI160 datasheet rev 1.0](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi160-ds000.pdf), section 3.2.1 and table 30.

### Module pins

A script compared the 58 signal and supply pins one by one: [WROOM-1 datasheet v0.5](https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf) table 3-1, the Espressif symbol, and the pin map in `01`. No mismatch. Pins 1, 40 and 41 are ground in all of them. The footprint has all 61 pad numbers.

## 3. Other problems found and fixed

None of these adds a BOM line. Extra resistors come from the spares already ordered.

| Part | Problem | In the schematic |
|---|---|---|
| J21 camera socket | The first footprint was numbered from the wrong end. The 1.2 V supply would have reached the camera's ground pin and probably destroyed the camera | Pin 1 is now on the right, seen from the component side. Two published boards agree |
| U8 MP2315, brand | The old datasheet link was for a JSMSEMI copy that lists its output as VIN - 3 V at most, which would rule out 5 V to 3.3 V. The [MPS part](https://docs.rs-online.com/28eb/A700000013717006.pdf) allows 95% duty | Link corrected. Check the marking on arrival: MPS parts read AGC. Test the buck before closing JP1. If the copy arrives, short R24 and R25 first |
| U8 MP2315, support parts | MPS asks for a resistor in series with FB, 20 ohm at BST, and about 0.4 V on AAM | 50 k to FB (R24, R25), 22 ohm (R20), 50 k from AAM to ground for 0.31 V (R19, R59) |
| VIN5_SENSE | Two equal 100 k resistors give about 2.35 V, below the S31's 2.445 V threshold. The robot would not notice the dock | 100 k over 200 k: 2.9 to 3.5 V |
| Q1 power path | With 100 k from its gate to ground, diode leakage could hold Q1 half open, and it would close slowly after unplugging | 1 k (R5) |
| U33 1.2 V regulator | The AMS1117 is specified with a tantalum output capacitor. A 22 uF ceramic alone can make it oscillate | C4 (100 uF tantalum) moved here, C14 (22 uF) moved to 3.3 V |
| Servo signals | The servo rail stays near battery voltage when it is "off", and the signal wires were floating during reset | 10 k pull-downs, R57 and R58 |
| LCD backlight | The module lights up when the pin is open, so 10 k would not keep it dark | R56 = 1 k |
| Cliff sensors | A 10 k load clips on light floors | R43 and R44 = 2.2 k |
| J2 to J5 | Four identical sockets. A cliff lead in the wrong one would have burned an LED | J3 and J4 wires reordered |
| U12 DRV8833 | The datasheet asks for 2.2 uF on VINT and 10 nF on VCP. Neither value is in the BOM | Two 1 uF in parallel, and 100 nF. The second is ten times the datasheet value: check start-up on the first board |


## 4. Placement

### What was tested

A search program placed every part on both sides, using courtyards read from the real footprints. The result was rebuilt as a throw-away board and checked with `kicad-cli pcb drc`.

Rules applied:

- Antenna overhang of 6 mm, and no parts opposite the module's inner pads, which need that area for vias.
- Through holes block both sides.
- Parts taller than 3.0 mm only on the bottom. J8 and J12 only in the tall strip.
- Each boost and the buck: chip, inductor, diode, input and output capacitors on the bottom, next to each other.
- The camera socket faces up, with its mouth towards a board edge, because the flat cable comes down from the head.
- USB-C, sensor sockets and battery socket on a long edge. USB-C at least 8 mm from the antenna edge.
- Two M2 screws, two rear tongues, 22 test pads and JP1.
- A free lane of 0.2 mm between courtyards. Two neighbouring 0603 parts are then 0.8 mm apart, enough for one 0.5 mm via.

### Result

| Board | Servo leads | Fill | Result |
|---|---|---:|---|
| 54 x 39 mm (first plan) | Headers J9, J10 | 83% | Fails: BMI160 1.1 mm off the board, J8 1.1 mm outside the tall strip |
| 54 x 39 mm | Soldered | 79% | Fits only with courtyards touching, so there is no room for vias |
| **58 x 39 mm (approved)** | Soldered | 75% | **Fits with the final part list.** Every rule is met except the full lane width: 13 lanes are 0.10 to 0.19 mm instead of 0.2 mm. KiCad reports no overlap and no hole conflict |

Fill is the average of both sides and includes through holes. The headers were dropped because a servo plug needs 14 mm plus a wire bend, and only about 12 mm is free beside the board.

**This is tight.** Most searches at this size failed, so treat the floorplan as a starting point, not as proof that the board can be routed. No track has been drawn.

![Floorplan](img/floorplan_58x39.png)

The positions are in `pcb/floorplan_58x39.csv`, in KiCad coordinates with the board corner at 0, 0.

### Edges and mounting

- **USB-C:** robot's right long edge. With the antenna at the rear and the module facing up, its USB pads (54 and 55) are on the right half. The shell needs an opening of about 13.5 x 8 mm above the right track, deep enough for the plug body.
- **Front:** two M2 screws, 2.2 mm holes, with a 4.9 mm circle kept clear on both sides.
- **Rear:** two printed tongues, each 6 mm wide, gripping 1.2 mm of the board edge on either side of the module. No metal goes near the antenna.

## 5. Schematic

| Sheet | Content |
|---|---|
| `Vio.kicad_sch` | Root: four sheet blocks, joined by net name |
| `power.kicad_sch` | 5 V input, charger, battery protection, power path, both boosts, buck, camera regulators |
| `mcu_usb.kicad_sch` | ESP32-S31, USB-C, reset and boot straps |
| `sensors_audio.kicad_sch` | IMU, ToF, camera, cliff sensors, head sensors, audio module |
| `actuators_connectors.kicad_sch` | Motor driver, motors, servos, LCD, test pads, screw holes, list of off-board parts |

- **Two ERC warnings remain.** They concern U12 pins 3 and 6. KiCad's stock DRV8833 symbol marks the sense pins as bidirectional, and this design ties them to ground on purpose.
- **Every BOM line is in the schematic.** Parts that are wired or mechanical have no footprint and are marked "not on board", so they never reach the PCB editor.
- **Outside the BOM:** J6 (dock wire holes), JP1, 22 test pads and 2 screw holes.
- **Not fitted (DNP):** R33 and R34, the I2C1 pull-ups. Measure the modules' own pull-ups first.
- **New references:** SV1 and SV2 replace J9 and J10. M1, M2, MOD1, RT1 and SW1 are rows of wire holes.

### Check it again

```
python pcb/tools/verify_schematic.py
```

It exports the ERC report, netlist and BOM from KiCad and compares them with `01`, `02` and `03`. Run it after every schematic change.

## 6. Independent review

Two rounds of separate reviewers read the exported netlist against the datasheets. A second reviewer then tried to disprove every finding.

| Round | Critical | Major | Minor, confirmed | Rejected |
|---|---:|---:|---:|---:|
| 1 | 1 (J21, found twice) | 0 | 12 | 2 |
| 2 | 0 | 0 | 7 | 0 |

All confirmed findings are fixed in the schematic, the footprints or the documents. ERC and the parity check had both passed with the J21 error in place, because neither can see a mirrored connector. The parity check now tests that footprint, and compares every pin with `pcb/tools/expected_connections.txt`.

**Measure these on the first board. Documents cannot prove them:**

1. 3V3_BUCK voltage and ripple before closing JP1.
2. Whether the battery protection starts when the battery is first plugged in. If the robot is dead, apply 5 V once.
3. Cell voltage drop at 2.5 A, and the 3.3 V rail during a servo stall at 3.5 V.
4. PA_EN and BLK pull-ups on the bought modules, before fitting R51 and R56.
5. Leftover voltage on +3V3 and EN with the switch off and USB plugged in.
6. Deep-sleep current. Expect 13 to 25 mA: only the slide switch turns the robot off.


## 7. Open before the PCB is ordered

| Item | Needed before |
|---|---|
| Camera cable, one meter check: contacts facing you, end down. Contacts 2 and 15 from the right should both be ground and beep together. The photo comparison already agrees, so layout can start | PCB order |
| Stencil: yes or no (+81.654 VND, recommended for the hidden pads) | PCB order |
| ESP32-S31 module in hand | PCB order |
| 1:1 paper print checked against the real BMI160, J21, J12 and one SH1.0 socket | PCB order |
| Battery plug: look into J12 with the PCB underneath, plus is on the left. Nothing protects against a reversed pack | First power-up |
| Marking on the MP2315: MPS parts read AGC | First power-up |
| JLC coupon expires 2027-01-21 | PCB order |

## 8. Files

| Path | Content |
|---|---|
| `pcb/Vio.kicad_pro` | Open this one |
| `pcb/libs/Vio.pretty`, `Vio.kicad_sym` | Project footprints and symbols |
| `pcb/libs/Espressif.pretty`, `Espressif.kicad_sym` | ESP32-S31-WROOM-1 from [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries) commit `d5b68fd`, with its licence |
| `pcb/tools/make_footprints.py` | Regenerates `Vio.pretty` |
| `pcb/tools/verify_schematic.py`, `expected_connections.txt` | The parity check and the reviewed connection of every pin |
| `pcb/floorplan_58x39.csv` | Start positions for the layout |

The camera socket's two side tabs and the XH header's pin offset are scaled from shop drawings, so the paper print matters.
