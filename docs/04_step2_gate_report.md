# 04 - Step 2 gate report (Session 2A)

Written 2026-12-24. This session closed the schematic gaps and tested the placement. **The placement gate failed at 54 x 39 mm, so no schematic was drawn.** One decision is needed first (section 5).

Nothing in `01`, `02` or `03` has been changed yet. Section 6 lists the edits to make once the board size is approved.

## 1. Verdict

| Question | Answer |
|---|---|
| Are schematic gaps 13 to 17 closed? | Yes, with sources (section 2) |
| Do all 61 module pins match? | Yes. Datasheet, Espressif symbol, Espressif footprint and the pin map in `01` agree |
| Does everything fit on 54 x 39 mm with routing channels? | **No** |
| Recommended board | **62 x 39 mm, servo leads soldered** (option C) |
| USB-C edge | Robot's right long edge |
| How the shell holds the board | Two M2 screws at the front, two printed tongues at the rear |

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

**Limit:** the shop publishes no drawing for the 75 mm camera. It is sold [for the ESP32-CAM](https://www.thegioiic.com/ov2640-camera-goc-66-do-cho-esp32-cam-dai-75mm), so it must follow this order. The same photo shows the black stiffener on the lens side, which suggests that the bare contacts are on the side away from the lens. Check yours before layout.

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

## 3. Other problems found

None of these adds a BOM line.

| Part | Problem | Fix in the schematic |
|---|---|---|
| U8 MP2315, brand | The datasheet link in `02` is for a **JSMSEMI copy**, not for MPS. The copy lists its output as VIN - 3 V at most, which would rule out 5 V to 3.3 V. The [MPS part](https://docs.rs-online.com/28eb/A700000013717006.pdf) allows 95% duty | Check the marking on arrival. MPS lists top mark AGC. Test the buck before closing JP1, as planned |
| U8 MP2315, feedback | 10 k over 3.2 k is right for the voltage, but far below the resistance MPS uses to set the loop. MPS adds a series 33 k | Add two 100 k in parallel between the divider and FB |
| U8 MP2315, other pins | MPS asks for a 20 ohm resistor in series with the BST capacitor, and a resistor on AAM | 22 ohm on BST, 100 k from AAM to ground |
| VIN5_SENSE | Two equal 100 k resistors give about 2.35 V, below the S31's 2.445 V threshold. The robot would not notice the dock | 100 k over 200 k (two 100 k in series), 2.9 to 3.5 V |
| U12 DRV8833 | The datasheet asks for 2.2 uF on VINT and 10 nF on VCP. Neither value is in the BOM | Two 1 uF in parallel, and 100 nF. The second is ten times the datasheet value: check start-up on the first board |
| J9, J10 | A servo plug needs 14 mm plus a wire bend. Only about 12 mm is free beside the board | Set the headers 6.5 mm inward, or solder the leads |

## 4. Placement gate

### Method

A search program placed 169 parts on both sides, using courtyards read from the real KiCad, Espressif and Vio footprints. Ten starts of 26 to 48 seconds were run for each case. The results were rebuilt as throw-away boards with the real footprints and checked with `kicad-cli pcb drc`.

Rules applied:

- Antenna overhang of 6 mm, and no parts opposite the module's inner pads, which need that area for vias.
- Through holes block both sides.
- Parts taller than 3.0 mm only on the bottom. J8 and J12 only in the tall strip.
- Each boost and the buck: chip, inductor, diode and capacitors on one side, within 3 mm.
- USB-C, sensor sockets and battery socket on a long edge. USB-C at least 8 mm from the antenna edge.
- Two M2 screws, two rear tongues, 22 test pads and JP1.
- A free lane of 0.2 mm between courtyards. Two neighbouring 0603 parts are then 0.8 mm apart, enough for one 0.5 mm via. With touching courtyards the gap is 0.6 mm, enough for one track and no via.

Passives were first cut to what the circuit needs (section 6). The full BOM quantities are worse.

### Result

| Case | Board fill | Result with 0.2 mm lanes | Robot length |
|---|---:|---|---:|
| **Locked:** 54 x 39, servo headers | 83% | **Fails.** BMI160 1.1 mm off the board, J8 1.1 mm outside the tall strip, module 0.8 mm into the shell tongue, one screw 1.1 mm outside its zone | 116 mm |
| 54 x 39, servo leads soldered | 79% | Only fits with courtyards touching, so there is no room for vias | 116 mm |
| **A:** 64 x 39, servo headers | 70% | Fits after moving two parts by 0.2 mm | 126 mm |
| **B:** 58 x 39, servo leads soldered | 73% | Fits. 12 pairs of parts have less than the full lane | 120 mm |
| **C:** 62 x 39, servo leads soldered | 69% | Fits. 5 pairs of parts have less than the full lane | 124 mm |

Fill is the average of both sides, and includes through holes and plug room.

KiCad reported no overlapping courtyards and no hole conflicts for A, B and C. In B and C it flagged wire holes 0.05 mm too close to the board edge. The wire-hole footprints now have a wider courtyard to prevent that.

**What this does not prove:** no track was routed. A search can also miss a solution, so "fails" means that ten starts found none.

![Option C floorplan](img/placement_option_c_62x39.png)

[Option B floorplan](img/placement_option_b_58x39.png)

### USB-C edge

Use the robot's right long edge, about 30 mm from the antenna edge in option C. With the antenna at the rear and the module facing up, its USB pads (54 and 55) are on the right half. The shell needs an opening of about 13.5 x 8 mm above the right track, deep enough for the plug body.

### Mounting

- **Front:** two M2 screws near the two front corners. 2.2 mm holes, with a 4.9 mm circle kept clear on both sides.
- **Rear:** two printed tongues, each 7 mm wide, gripping 1.2 mm of the board edge on either side of the module. No metal goes near the antenna.

## 5. Decision needed

| Option | Board | BOM change | Robot length | Comment |
|---|---|---|---:|---|
| **C (recommended)** | 62 x 39 | Remove J9 and J10 (-1.254 VND). Solder six servo wires | 124 mm | The most room for hand routing and hand soldering. 3 mm over the 116 +/- 5 mm target |
| B | 58 x 39 | Same as C | 120 mm | Inside the target, but tight everywhere. Expect a slower layout and harder rework |
| A | 64 x 39 | None | 126 mm | Servos stay pluggable. 5 mm over the target |

All three stay 39 mm wide and under 100 x 100 mm, so the PCB price should not change. Confirm that in the JLC quote. The wider tall strip moves the head servo forward together with the front of the robot.

Approving an option also approves the DOVDD change (gap 15), the fixes in section 3 and the passive quantities below, unless you say otherwise.

## 6. Edits after approval

- `01`: board size, robot length, camera I/O voltage, pull-up voltage of GPIO0 and GPIO1, VIN5 divider, servo connection.
- `02`: J9 and J10 (options B and C), the MP2315 datasheet link, and the quantities below. `Order_Qty` stays the same, so the total only changes by the headers.
- `03`: board envelope, side counts and J9, J10.

| Part | BOM | Needed | | Part | BOM | Needed |
|---|---:|---:|---|---|---:|---:|
| 100 uF | 4 | 4 | | 10 k | 18 | 14 |
| 22 uF | 12 | 10 | | 100 k | 10 | 12 |
| 10 uF | 8 | 6 | | 2.2 k | 8 | 8 |
| 1 uF | 12 | 7 | | 1 k | 6 | 5 |
| 100 nF | 30 | 17 | | 100 ohm | 6 | 5 |
| 5.1 k | 5 | 5 | | 22 ohm | 4 | 4 |
| 10 ohm | 2 | 2 | | | | |

These counts come from the circuit worked out for the placement test. The schematic will confirm them.

## 7. Files added

| Path | Content |
|---|---|
| `pcb/libs/Vio.pretty/` | 11 footprints: tact switch, camera socket, XH header, BMI160, inductor, TP4056 and DRV8833 with a solder hole, four wire-hole rows |
| `pcb/libs/Espressif.pretty/` | ESP32-S31-WROOM-1, unchanged from [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries) commit `d5b68fd`, with its licence |
| `pcb/tools/make_footprints.py` | Regenerates `Vio.pretty` |

The camera socket's two side tabs and the XH header's pin offset are scaled from shop drawings. Check both on the 1:1 paper print.

There is no KiCad project yet, so there is nothing to open in KiCad.
