# 01 - System architecture

Step 1 deliverable, simplified one-board revision, 2026-12-24. Background is in [00_research_notes.md](00_research_notes.md), parts and landed cost in [02_bom.md](02_bom.md), sizes in [03_component_dimensions.json](03_component_dimensions.json).

Values marked *(est.)* are engineering estimates. Everything else comes from a datasheet, a shop page or arithmetic shown here. There is no touch sensor in this design.

## 1. Decisions at a glance

| Block | Choice |
|---|---|
| Compute | ESP32-S31-WROOM-1-N16R16V, soldered by hand |
| Boards | **One** main PCB, 58 x 39 mm, 4 layers. Everything else is wired to it |
| Localization | One VL53L8CX 8x8 ToF module, motor encoders, IMU |
| Drivetrain | Two printed tracks, two N20 300 rpm encoder motors mounted diagonally |
| Face | 1.14 in 135x240 SPI LCD module, landscape |
| Camera | OV2640 on its own 75 mm cable, which you already have |
| Climate | AHT20 module in a vent pocket in the head |
| Infrared | One TSAL6200 emitter, one VS1838B receiver |
| Audio | ES8311 + NS4150B module with mic, 20 mm speaker |
| Cliff sensing | Four TCRT5000 on the S31's own ADC |
| Battery | One flat 1200 mAh LiPo, with charger and protection on the main PCB |
| Servos | SG90 for the head, MG90S for the lift arm |
| Dock | Two spring contacts, magnets, an old USB cable. No PCB |
| Robot | about 120 x 65 x 81 mm, +/-5 mm |

### What was simplified

| Before | Now | Why it is safe |
|---|---|---|
| Five board outlines on one panel | One board | The head, cliff and dock boards only held a few parts |
| 40-wire neck cable, two sockets | 8-wire and 6-wire cables, plus the camera's own cable | The head needs only 14 signals and supplies |
| Two matched cells in parallel | One flat cell | Stricter firmware rules cut the peak from 2.4 to 2.1 A |
| Slide switch driving two MOSFETs | A 2 A slide switch in the power line | Only the servo boost needs separate control, and it has an enable pin |
| Motor current sense resistors | Sense pins tied to ground | Encoders detect a stall. The driver has its own over-current protection |
| Two IR emitters on a battery rail | One emitter on 3.3 V | The robot turns to aim, and the pulse current no longer depends on the battery |
| JLC stencil | Paste applied by hand | See the risk list. A stencil is still worth its $3 |

The previous robot was used as a reference only. Five ideas come from it: two separate boosts, sensors on plain wires, the 75 mm camera cable, a single flat cell and the 2 A slide switch. None of its PCB or 3D files are reused.

## 2. Compute and wireless

- **Module.** 16 MB flash and 16 MB PSRAM. The brief also allowed N32R32V, but that variant does not exist.
- **Memory estimate** *(est.)*: camera double buffer 1.2 MB, face buffers 0.13 MB, speech 3 MB, vision 3 MB, map 0.04 MB. That is under 8 MB of the 16 MB.
- **Smart home.** Home Assistant over MQTT first, plain HTTP as a fallback, Matter over Wi-Fi later.
- **Voice.** The wake word and echo cancellation run on the robot. Speech recognition, the assistant and speech synthesis run online.
- **USB.** The USB-C port goes to the high-speed OTG pads, for charging, flashing and debugging.
- **Rev A test pads:** USB-Serial-JTAG, UART0, EN, BOOT, battery, switched battery, both 5 V rails, 3.3 V before and after JP1, 2.8 V, 1.2 V, I2C0, I2C1, the camera clock, GPIO60, the ToF interrupt and ground.

## 3. Localization

### Options compared

| | A: 360-degree LiDAR | **B: 8x8 ToF, one or two sensors (approved)** | C: panning ToF + optical flow |
|---|---|---|---|
| Parts | LD19 or LD06 | 2x VL53L8CX | 1x VL53L8CX, PMW3901 |
| Sensor size (mm) | 38.6 x 38.6 x 33.5. The D500 (STL-19P) is 54 x 46.3 x 35 | 6.4 x 3.0 x 1.75 each | 6.4 x 3.0 x 1.75 and 6 x 6 x 2.3 |
| Weight | 42 to 47 g | about 2 g with boards *(est.)* | about 2 g *(est.)* |
| Power | 0.9 W (180 mA at 5 V) | 0.6 W for both, regulator loss included | 0.35 W, plus head servo motion |
| Sensor cost | about 1.820.000 VND ([$69](https://sensorlidar.com/products/ldrobot-ld06-ld19-d300-of-laser-radar-lidar-scanner-360-scanning-d500-lidar-kit-support-ros1-and-ros2-for-indoor-and-outdoor)) | about 441.000 VND | about 382.000 VND |
| Range indoors | 12 m | 4 m on white, 2.45 m on dark grey, 1.15 m on dark grey in bright daylight | Same as B |
| View | 360 degrees at 10 Hz | 90 degrees at 15 Hz. A full turn is needed to see the room | 45 degrees, panned |
| Map accuracy | 2 to 5 cm *(est.)* | 5 to 12 cm *(est.)*. [NanoSLAM](https://arxiv.org/abs/2309.12008) published 4.5 cm with four sensors | 10 to 20 cm *(est.)* |
| Robot height | about 115 mm, or a view blocked by the head | 81 mm | 81 mm |
| Main weakness | Size. A turret ends the Vector look | Drifts in large open rooms | PMW3901 works from 80 mm upward. This robot's floor is about 4 mm away |

**Approved: B.** The table shows it as first approved, with two sensors. This build uses one. Option C fails on physics, since the flow sensor cannot focus that close. Option A is the right answer only if centimetre maps matter more than looks.

### The ToF sensor

- **VL53L8CX module.** It sees 2.45 m on dark grey and 4.0 m on white. The VL53L5CX sees 1.3 m and 3.5 m at the same price, and stays as the backup.
- **What the module must have.** This design supplies only 3.3 V. The module needs its own 1.8 V regulator and level shifter. Bridge SPI_I2C_N and NCS to GND on it to select I2C.
- **Why one.** The module is about 34.9 mm wide and the front bay is 38. While driving, the robot sees 45 degrees ahead. A pet or a foot arriving from the side is seen later.

### Placement and method

- The sensor sits in the front of the body, centred, 28 mm above the floor and tilted 4 degrees up. The module is mounted upside down, so that its ear stays clear of the mic. Firmware rotates the map by 180 degrees.
- The head overhangs the front wall by 26 mm and its underside is at 43.9 mm. The clear angle is 31.4 degrees, and the top ray needs 26.5. The head must be level or raised during a scan, and the lift arm parked low.
- The lowest rows hit the floor from about 8 cm outward, so firmware must reject them as walls.
- One zone is about 10 cm wide at 1 m and 20 cm wide at 2 m. That is the real limit on map detail.
- The robot stops at chosen points and turns through 360 degrees in 12 steps of 30 degrees. It matches the scan to a 5 cm grid, then moves on.
- In rooms wider than about 5 m, dark walls can be out of range from the middle. The robot should follow walls there.
- The camera adds visual cues: an AprilTag at the dock and optional tags at doorways.

### Patrol and docking

1. Leave the dock on schedule if the charge is above 60%.
2. Drive at 0.15 m/s between rooms, with a scan turn at each stop.
3. Return at 20% charge or 3.55 V. Stop all optional loads at 10%. Go to deep sleep at 3.2 V. The board still draws about 13 to 25 mA then, so the protection cuts the cell off within a few hours. Only the slide switch turns the robot off.
4. Home on the AprilTag, reverse into the dock, and confirm contact through the 5 V input sense line. The tag needs light, so the dock should carry a small lamp for night patrols.

A 24 GHz presence radar was considered and dropped, because no pins are left. A wall-mounted one reporting to Home Assistant does the job better.

The dock is a printed part with two spring contacts, two magnets and a cut USB cable. A resettable fuse sits in the 5 V wire. On the robot, two flat steel screw heads under the tail are the contacts.

## 4. Expressive hardware

**Face.** The visible area is 24.9 x 14.9 mm, close to Vector's 26 x 13 mm. A full frame is 64.8 KB, which takes 6.5 ms at 80 MHz. Sixty frames per second is realistic if the panel accepts that clock.

**Camera.** VGA for tracking. Face and person detection run on the robot, and heavier recognition goes online. The camera plugs straight into the main board, so its two regulators sit there too.

**Drivetrain.**

- Each N20 motor is 30.3 mm long plus a 10 mm shaft. Two on one axle would make the robot about 87 mm wide. Instead, the left motor drives the front-left sprocket and the right motor drives the rear-right one.
- Encoder resolution is 7 pulses x 4 edges x 50:1 = 1,400 counts per turn, or 15 counts per mm.
- Top speed at 3.7 V is about 280 mm/s with no load. Patrol runs at 150 mm/s.
- The Tuyet Nga page gives no gear ratio or stall current. The 50:1 ratio is assumed. The 0.4 A stall at 6 V comes from the same class of motor at hshop.
- Tracks slip when turning. The IMU therefore owns heading, and the encoders own distance.

**Servos.** An SG90 tilts the head, from -22 to +45 degrees. It needs about 0.1 kg.cm *(est.)* and gives 1.2 kg.cm at 4.8 V. The lift arm takes the knocks, so it gets an MG90S with metal gears.

**Cliff sensors.** Four TCRT5000 sensors are glued into the base, 4 mm above the floor, ahead of the front axle and behind the rear axle.

- The left pair shares one ADC line and the right pair another. Front and rear LEDs light at different times, so each reading belongs to one corner.
- Each reading subtracts ambient light. Firmware must stop if the dark reading is near full scale.
- At 150 mm/s, braking and delay take about 14 mm. Slow to 100 mm/s near mapped edges.
- Black carpet can look like a cliff, so the threshold must be learned per floor.

**IMU.** The BMI160 module detects pick-up, tilt and collisions, and can wake the robot. The heading filter runs on the S31.

## 5. Temperature and humidity

A sensor inside a warm robot measures the robot. The isolation plan:

1. Put the AHT20 module in its own pocket at the upper rear of the head, the point furthest from the battery, motors and regulators.
2. Connect it with four thin wires only.
3. Leave a 2 mm air gap around it, a 1.2 mm wall to the head cavity, and 8 mm to the backlight.
4. Give the pocket its own 4 x 2 mm vent to the outside.
5. Read it before the camera starts, or at least 10 minutes after it stops. Fit a correction against a reference thermometer.

Target error is 1 degree C *(est.)*, to be proven on the prototype. With the camera regulators now in the body, the head runs cooler than before.

## 6. Infrared blaster

- One TSAL6200 emitter stands on top of the head and points forward.
- It runs from 3.3 V through 10 ohms: (3.26 - 1.4) / 10.4 = about 180 mA. The peak limit is 200 mA at 50% duty.
- One SI2302DS on the main board switches it from an RMT channel. A 100 k pull-down keeps it off during reset.
- Range is expected to exceed 8 m on axis *(est.)*. The beam is narrow at 17 degrees either side, so the robot turns toward the appliance.
- The VS1838B receiver learns codes from an existing remote. It is ignored during transmission. Solder a spare 10 uF capacitor across its supply pins, because it shares the 3.3 V wire with the emitter.

## 7. Audio

| Path | Route |
|---|---|
| Speaker | ESP32-S31 I2S -> ES8311 DAC -> NS4150B -> 8 ohm speaker |
| Microphone | Analog MEMS mic -> ES8311 ADC -> I2S left slot |
| Echo reference | ES8311 DAC -> internal loopback -> I2S right slot |

Both directions share one clock, so the reference stays aligned with the microphone.

- The codec, amplifier and mic sit on one bought module, because no shop here has the bare codec in stock.
- Eleven short wires join it to the main board: its 10 pins and the PA_EN pad, which goes to GPIO37. Its VCC pin takes 3.3 V, and its 3V3 pin takes the same rail through 10 ohms. VCC must never sit on the battery rail, because the NS4150B is rated to 5.25 V at most and the rail is noisy.
- Output is about 0.6 W *(est.)*.
- **Speaker chamber.** The speaker lies in the rear deck and faces up. The chamber is 26 x 38 x 10.5 mm outside and holds about 5.9 cm3, against a 3 cm3 target. It starts 5 mm in front of the antenna area.
- **Mic.** The module stands upright behind the ToF module, shifted 5.7 mm to one side. The mic hole is about 5 mm beside the ToF board and 3 mm below its ear. A gasketed duct leads to the front of the shell. The mic SNR is not published. If wake word range is poor, this is the first suspect.

[02_bom.md](02_bom.md) lists a cheaper audio path that draws the amplifier on the main board.

## 8. Power

### Power tree

```
USB-C 5V -- SS34 --+
                   +--> VIN5 (TVS) --> TP4056 (0.5 A) --> BAT --> DW01A + 2x 8205LA --> LiPo 1200 mAh
Dock 5V --- SS34 --+      |                                |
                          +-- SS34 --> VSYS <-- AO3401A ---+   (battery path, open when VIN5 is present)
                                        |
                                   slide switch, 2 A
                                        |
                                       VSW --> MT3608 "A" --> 5V_L --> MP2315 --> 3V3
                                        |                              +--> ESP32-S31, LCD, IMU, AHT20, encoders, cliff LEDs
                                        |                              +--> VL53L8CX module, audio module
                                        |                              +--> IR emitter (180 mA pulses)
                                        |                              +--> camera I/O, LDO 2.8 V and LDO 1.2 V --> camera
                                        +--> DRV8833 --> 2x N20 motors
                                        +--> MT3608 "B" --> 5V_S --> PTC 0.75 A --> 2x servos
SERVO_EN (GPIO40, pulled low) --> enable pin of MT3608 "B"
```

- **Why two boosts stay.** The 3.3 V rail never shares a converter with the servos. A servo stall can pull its own 5 V rail down without resetting the processor. This is the one part of the power design that must not be cut.
- **Why a buck after the boost.** A 3.3 V LDO from 5 V would save about 10.000 VND, but it would waste a third of the energy as heat beside the temperature sensor.
- **Why one cell.** It charges from any USB port. Motors reach 280 mm/s on it, which is enough.
- **Servo enable.** With MT3608 "B" disabled, the servo rail sits just below battery voltage. A 10 k pull-down on each signal wire stops stray pulses, so the servos stay still.
- **Slide switch.** It cuts every load. It is rated 2 A, and the 2.1 A stall peaks last under 0.6 s. **The battery still charges with it off.** Off-state drain is about 30 uA *(est.)*.
- **Power path.** With 5 V present, the AO3401A opens, the robot runs from the input and the TP4056 charges the cell alone. The robot can therefore live in its dock.
- **USB limit.** The battery does not help while 5 V is connected. Do not drive the motors from a computer's USB port.
- **Dock contacts.** The Schottky diodes keep them dead when USB is connected. The TVS absorbs static from carpets.
- **Weak chargers.** Two diode drops leave about 4.3 V on VSYS. A source that sags below 4.75 V may never finish the charge.
- **Battery protection.** It sits on the main board, because the shop does not say whether the cell has its own. It trips near 5 A, on deep discharge and on overcharge.
- **Battery temperature.** A thermistor on the TP4056 stops charging outside roughly 8 to 50 C *(est.)*.
- **Solder bridge JP1** sits between the buck and the 3.3 V rail, so a wiring mistake cannot kill the $10 module at first power-up.
- **Fuel gauge.** Battery voltage goes through a 100 k + 100 k divider to an ADC pin. Firmware reads it while the motors are idle.
- **5 V sense.** The joined 5 V input goes through 100 k over 200 k, which gives 2.9 to 3.5 V. Two equal resistors would stay below the S31's 2.445 V threshold. A 1 k resistor empties the input after unplugging, so the AO3401A closes at once.

### Power budget

Rail currents are in mA. Battery current assumes 3.7 V, 82% efficiency for 3.3 V and 88% for 5 V.

| Load | Rail | Idle | Patrol + ToF + Wi-Fi | Everything at once | With firmware rules |
|---|---|---:|---:|---:|---:|
| ESP32-S31, Wi-Fi, PSRAM | 3V3 | 110 | 250 | 475 | 475 |
| OV2640 through its regulators *(est.)* | 3V3 | 7 | 85 | 85 | 85 |
| VL53L8CX module | 3V3 | 2 | 93 | 130 | 130 |
| LCD and backlight | 3V3 | 15 | 25 | 30 | 30 |
| Audio module | 3V3 | 15 | 15 | 265 | 40 |
| Cliff emitters, one bank at a time | 3V3 | 0 | 2 | 40 | 40 |
| IMU, humidity sensor, encoders, IR receiver | 3V3 | 3 | 14 | 16 | 16 |
| IR emitter pulse | 3V3 | 0 | 0 | 180 (pulse) | 0 |
| 2x N20 motors | VSW | 0 | 240 | 494 (stall) | 494 (stall) |
| SG90 and MG90S servos | 5V_S | 10 | 60 | 1450 (stall) | 0 |
| **Battery current** | | **181** | **859** | **4041** | **1383** |
| **Battery power** | | **0.7 W** | **3.2 W** | **15.0 W** | **5.1 W** |

- Runtime on 80% of 1200 mAh: about 5.3 hours idle, or 67 minutes of patrol. Two 10-minute patrols a day use 24% of the pack. A full charge takes about 2.9 hours.
- "Everything at once" is about 3.4C for this cell. Firmware must prevent it.
- Servo stall is not published by the shops. The budget assumes 0.65 A for the SG90 and 0.8 A for the MG90S.
- Motor stall is 0.4 A at 6 V, scaled to 3.7 V. Measure it on the real motor.

| Case allowed by the rules | Battery current at 3.7 V |
|---|---:|
| Both motors stalled, servos and IR off | 1.4 A |
| Lift servo stalled, tracks stopped | 2.1 A |
| Head servo stalled while cruising | 2.1 A |
| IR pulse, with motors, servos, camera and ToF stopped | 0.8 A |

**Firmware rules.** One servo moves at a time. The lift arm moves only when the tracks are stopped. Servos stop below 3.5 V. Loud audio is not allowed during a stall. A stopped encoder for 200 ms cuts that motor, and a servo move is limited to 600 ms.

**Load-test the battery at 2.5 A before use.** The shop gives no discharge rating, and 2.1 A is about 1.8C. With the cell near 3.5 V, draw 2.5 A for 1 s and measure at its leads. A drop of up to 0.25 V passes. From 0.25 to 0.35 V, firmware must stop the camera and ToF during lift moves. Above 0.35 V, use the 2000 mAh cell.

## 9. Pin map

The table lists every GPIO on the module. The validation script checks it for duplicates and for the module pin numbers.

| GPIO | Module pin | Signal | Peripheral | State at reset |
|---:|---:|---|---|---|
| 0 | 8 | I2C0_SCL (camera only) | I2C0 | Pulled up to 3.3 V |
| 1 | 9 | I2C0_SDA (camera only) | I2C0 | Pulled up to 3.3 V |
| 2 | 4 | IMU_INT1 | GPIO, deep-sleep wake | Input |
| 3 | 5 | VIN5_SENSE (USB or dock present) | GPIO, deep-sleep wake | Divider, low without 5 V |
| 4 | 6 | SERVO_HEAD | LEDC | Pulled down |
| 5 | 7 | SERVO_LIFT | LEDC | Pulled down |
| 6 | 10 | I2C1_SCL (ToF, codec, IMU, AHT20) | I2C1, 400 kHz | Pulled up to 3.3 V |
| 7 | 11 | I2C1_SDA (ToF, codec, IMU, AHT20) | I2C1, 400 kHz | Pulled up to 3.3 V |
| 8 | 42 | I2S_MCLK | I2S0 | Floating |
| 9 | 43 | I2S_BCLK | I2S0 | Floating |
| 10 | 44 | I2S_WS | I2S0 | Floating |
| 11 | 45 | I2S_DOUT | I2S0 | Floating |
| 12 | 46 | I2S_DIN | I2S0 | Input |
| 13 | 47 | MOTOR_L_IN1 | MCPWM | Low, driver has internal pull-downs |
| 14 | 48 | MOTOR_L_IN2 | MCPWM | Low, driver has internal pull-downs |
| 15 | 49 | MOTOR_R_IN1 | MCPWM | Low, driver has internal pull-downs |
| 16 | 50 | MOTOR_R_IN2 | MCPWM | Low, driver has internal pull-downs |
| 17 | 51 | ENC_L_A | PCNT | Input |
| 18 | 52 | ENC_L_B | PCNT | Input |
| 19 | 53 | ENC_R_A | PCNT | Input |
| 20 | 15 | LCD_SCLK | SPI2 | Floating |
| 21 | 16 | LCD_MOSI | SPI2 | Floating |
| 22 | 17 | LCD_DC | GPIO | Floating |
| 23 | 18 | LCD_CS | SPI2 | Pulled up |
| 24 | 19 | LCD_BACKLIGHT | LEDC | Pulled down |
| 25 | 20 | ENC_R_B | PCNT | Input |
| 33 | 13 | USB_SERIAL_JTAG_D- | USB-Serial-JTAG | Test pad |
| 34 | 14 | USB_SERIAL_JTAG_D+ | USB-Serial-JTAG | Test pad |
| 35 | 12 | IR_TX | RMT TX | Pulled down |
| 36 | 21 | Not connected | Strapping pin | Left open, pulled up inside the module |
| 37 | 22 | AMP_ENABLE | GPIO | Pulled down |
| 38 | 23 | CLIFF_LED_FRONT | GPIO | Pulled down |
| 39 | 24 | TOF_LPN | GPIO | Pulled down, sensor held off |
| 40 | 25 | SERVO_EN (enable pin of the servo boost) | GPIO | Pulled down |
| 42 | 28 | CLIFF_LEFT (front and rear) | ADC1 | Analog |
| 43 | 29 | CLIFF_RIGHT (front and rear) | ADC1 | Analog |
| 44 | 30 | VBAT_SENSE | ADC1 | Analog, half of battery voltage |
| 45 | 31 | CLIFF_LED_REAR | GPIO | Pulled down |
| 46 | 32 | CAM_D0 | LCD_CAM | Input |
| 47 | 33 | CAM_D1 | LCD_CAM | Input |
| 48 | 56 | CAM_D2 | LCD_CAM | Input |
| 49 | 57 | CAM_D3 | LCD_CAM | Input |
| 50 | 58 | CAM_D4 | LCD_CAM | Input |
| 51 | 59 | CAM_D5 | LCD_CAM | Input |
| 52 | 60 | CAM_D6 | LCD_CAM | Input |
| 53 | 61 | CAM_D7 | LCD_CAM | Input |
| 54 | 34 | CAM_PCLK | LCD_CAM | Input |
| 55 | 35 | CAM_XCLK | LCD_CAM | Floating |
| 56 | 38 | CAM_VSYNC | LCD_CAM | Input |
| 57 | 39 | CAM_HREF | LCD_CAM | Input |
| 58 | 37 | UART0_TX | UART0 | Test pad |
| 59 | 36 | IR_RX, shared with UART0_RX | RMT RX | Idles high, 1 k in series |
| 60 | 26 | Test pad only | Strapping pin | 10 k pull-up on the main board |
| 61 | 27 | BOOT button | Strapping pin | 10 k pull-up |
| DM | 54 | USB-C D- | USB 2.0 HS OTG | |
| DP | 55 | USB-C D+ | USB 2.0 HS OTG | |

### Conflict check

| Check | Result |
|---|---|
| A GPIO used twice | One deliberate share: GPIO59 serves the IR receiver and emergency UART download |
| Flash pins (GPIO26-28, 30-32) | Not used |
| PSRAM pins | Not bonded out |
| GPIO36 strap | Left open |
| GPIO60 and GPIO61 straps | Both pulled high. Normal boot by default, and download mode with the button held |
| Camera data and USB | Separate pins |
| Actuators during reset | All off. Servo boost and servo signals by external pull-downs, motors by the driver's internal pull-downs |
| Voltage on pins with the switch off | VBAT_SENSE and VIN5_SENSE are fed through 100 k or more, so leakage stays under 50 uA |
| Spare GPIOs | **None**. GPIO39 could be freed, because one sensor needs no address change |

### Other electrical notes

- **I2C0, 3.3 V, camera only:** OV2640 0x30. The pull-ups and the camera's DOVDD both use the 3.26 V rail.
- **I2C1, 3.3 V:** VL53L8CX 0x29, ES8311 0x18, AHT20 0x38, BMI160 0x68. No clash. The modules carry their own pull-ups, so leave the main board pull-ups unfitted until the total is measured. Stay at 400 kHz.
- **Bus load.** Ask the ToF sensor for distance and status only. That is roughly 0.5 KB per frame *(est.)*.
- **Camera I/O runs from 3.26 V.** The camera then drives about 2.93 V, 0.49 V above the S31's threshold. With 2.8 V the margin was only 0.075 V. The 2.8 V regulator feeds the analog supply only. The pixel clock and master clock each get a 22 ohm series resistor. The camera cable plugs straight into the main board.
- **LCD.** The backlight pin is driven directly by GPIO24. The module lights up when the pin is open, so a 1 k pull-down keeps it dark during reset. Check on the bought module that it draws under 20 mA. Reset uses an RC network on the main board, followed by the software reset command.

## 10. The board and packaging

### One board

| Side | Parts |
|---|---|
| Top, faces the battery | Charger, protection MOSFETs Q9 and Q10, power path Q1, motor driver, 2.8 V camera regulator, D1 to D3, F2, most passives, BMI160 module, sockets J2 to J4 |
| Bottom, faces up | ESP32-S31, both boosts, buck, inductors, D5 to D7, protection chip U11, USB protection U14, 1.2 V camera regulator, Q6, USB-C, buttons, camera socket J21, head sockets J5 and J8, battery socket J12 |

- The board is 58 x 39 mm, plus 6 mm of antenna overhang. It grew from 54 mm because the first size left no routing room: see [04_step2_gate_report.md](04_step2_gate_report.md). It is still tight, so follow the floorplan there.
- The battery socket and LCD socket are tall. They sit in a 14.2 mm strip between the speaker chamber and the head servo.
- Two M2 screws hold the front of the board. Two printed tongues grip the rear edge, one on each side of the module.
- The slide switch is fixed in the shell and wired. With its bent legs it needs about 11 mm of board depth plus the lever, more than the strip has.
- **Order it as 4 layers, HASL with lead.** One design, 5 pieces, no panel, no cut lines. The four spares are for practice and mistakes.

### Wiring

| Lead | Wires | Main board end |
|---|---:|---|
| LCD | 8 | Socket J8 |
| Head sensors: AHT20, IR receiver, IR emitter | 6 | Socket J5 |
| Camera | 24-way cable | Socket J21 |
| Head servo, lift servo | 3 each | Soldered holes SV1, SV2 |
| ToF: supply, ground, SDA, SCL, LPn, INT | 6 | Socket J2. INT reaches a test pad only |
| Cliff sensors, left and right | 5 each | Sockets J3, J4 |
| Motors | 6 each | Soldered holes. The motor end unplugs |
| Audio module | 11 | Soldered holes |
| Battery, thermistor, dock contacts | 2 each | Socket J12, pads |
| Power switch | 2, 22 AWG | Soldered holes |

Seventeen wires and the camera cable cross the neck. The IR emitter and AHT20 share the 3.3 V and ground wires of the head sensor cable.

### Order of work

1. Solder the ESP32-S31 first, on the empty board. Pre-tin its 20 inner pads and the thermal pad very thinly, add flux, and heat the board from below. Check for shorts.
2. Solder the rest of that side: boosts, buck, inductors, USB-C, sockets.
3. Turn the board over and solder the small parts with an iron or hot air. Keep the hot air away from the module joints below. The motor driver and charger have a thermal pad underneath: give each a large plated hole in the footprint, and solder it from the other side.
4. Leave solder bridge JP1 open. It separates the buck output from the ESP32-S31. Solder the switch wires and switch on: without them VSW stays dead and both readings are 0 V. With no battery fitted, feed 5.0 V from a current-limited supply into the dock holes J6. Check 4.98 V at TP9 and 3.26 V at TP22 against TP21 (ground). Then remove the supply, switch off, and close JP1.
5. Fit the IMU module. Solder the servo leads, then the audio module last. Never blow air at its mic.
6. Wire the cut SH1.0 leads by contact position, never by colour: plug the lead into its soldered socket and buzz every wire from the pads.
7. Look into J12 with the PCB underneath: plus is on the left. Measure the crimped plug before the first plug-in, because nothing protects against a reversed pack.
8. If the robot stays dead after the battery is plugged in, or after an overload, apply 5 V once. The protection chip releases only then.

Use SnPb 63/37 throughout. Do not mix in SnBi paste, because lead and bismuth form an alloy that melts below 100 C.

### Height and length

- **Height to the neck:** 20.5 mm to the battery floor, 7 battery, 0.5 insulator, 3.0 top side, 1.6 PCB, 3.5 bottom side and 12.8 servo, for 48.9 mm. The 37 mm head brings the total to about 81 mm, 3 mm lower than before.
- **Length:** 13 mm of rear wall and antenna, 58 PCB, 13 sensor bay, 2 front wall, 26 head overhang and 8 lift fork, for 120 mm.

| Bought module | Size (mm) | Place |
|---|---|---|
| VL53L8CX | 34.9 x 10.2 x 4.6 | Front bay, upright, centred, upside down. Size of a similar board, not the Shopee one |
| Audio | 26.6 x 16.8 x 5 | Front bay, behind the ToF module, in a shell slot |
| BMI160 | 18.4 x 13 x 2.8 | Flat on the battery side of the main board |
| LCD | 31 x 28 x 4.5 | Head front |
| AHT20 | 15 x 10.4 x 3.2 | Vent pocket, upper rear of the head |

The BMI160 outline comes from a drawing and the AHT20 outline from its shop page. The other sizes are scaled from shop photos, and every height is an estimate. The two front modules use about 12.3 mm of the 13 mm front bay.

Not yet checked in CAD:

- **Every PCB footprint has a source.** The list is in [02_bom.md](02_bom.md). Print the layout 1:1 and lay the BMI160, the camera socket and one SH1.0 socket on it before paying for the PCB.
- Before ordering the PCB, check the camera cable with a meter: contacts facing you, end down. Contacts 2 and 15 from the right should beep together. If they do not, stop: the J21 footprint may have to be mirrored.
- The ToF, audio, LCD and AHT20 modules are wired, so their sizes only matter for the shell.
- The camera needs about 3 mm above the LCD module board.
- The 75 mm camera cable must reach the main board with the head at both ends of its travel.
- The lift servo lies flat between the motors, so its arm needs a pushrod to reach the lift pivot above the tracks.

## 11. Open risks

| Risk | Plan |
|---|---|
| ESP32-S31 supply | $10.00 is your locked budget. JLC shows no stock. Get the module before ordering the PCB |
| Hidden pads under the ESP32-S31 without a stencil | Pre-tin thinly, or add the $3.10 stencil. There are four spare boards |
| S31 documents and SDK are preliminary | Re-check before ordering the PCB. Rev A carries the test pads |
| Battery has no published discharge rating | Load-test at 2.5 A. The backup is the 10 mm thick 2000 mAh cell from the same shop, which makes the robot 4 mm taller |
| Tuyet Nga stock counters are negative | Phone before paying. hshop is the backup for the motors |
| Module boards may change between batches | Lay the real BMI160 on a 1:1 print before ordering the PCB. Buy the other modules before drawing the shell |
| Antenna clearance is 5 mm | Accepted. Plastic only around it. Battery and speaker stay out of that end |
| Camera signal levels | The I/O now runs from 3.26 V, so the margin is about 0.49 V. Measure it at the Rev A pads |
| Boosts are layout-sensitive | Keep diode, capacitors and inductor on the same side, within 5 mm of the chip |
| Servo stall is not detected | 600 ms move limit, PTC, battery undervoltage stop |
| Neck wires fatigue | Loop them along the pivot axis. Cycle test |
| Track slip | IMU heading, scan matching, dock tag |
| Large rooms or dark patrols | Test ToF range in the real home before Step 2 is frozen |
| The $6 JLC coupon expires on 2027-01-21 | Step 2 must finish before then, or the PCB costs about 158.000 VND more |
