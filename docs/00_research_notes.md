# 00 - Research notes

Read on 2026-12-23. The design that uses these notes is in [01_system_architecture.md](01_system_architecture.md).

All Espressif S31 documents are still marked preliminary: SoC datasheet v0.6, WROOM-1 datasheet v0.5, hardware design guide v0.4. Re-read them before the PCB is ordered.

## 1. ESP32-S31

Sources: [SoC datasheet](https://documentation.espressif.com/esp32-s31_datasheet_en.pdf), [WROOM-1 datasheet](https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf), [hardware design guide](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s31/).

### Chip and module

| Item | Fact | Consequence |
|---|---|---|
| CPU and RAM | Dual-core RISC-V, 320 MHz, 512 KB SRAM | Vision and SLAM buffers go in PSRAM |
| Radio | Wi-Fi 6 at 2.4 GHz only, Bluetooth 5.4 LE and Classic, 802.15.4 | The home network must offer 2.4 GHz. Matter works over Wi-Fi or Thread |
| WROOM-1 variants | N16R8V, N8R16V, N16R16V, N32R16V, N16R32V | **N32R32V is not in the datasheet.** N16R16V is chosen |
| Size | 18.0 x 25.5 x 3.1 mm | |
| Pads | 40 edge pads, 20 inner pads, centre ground pad | Inner pads carry camera and USB signals, so the module needs reflow, not an iron. The datasheet allows one reflow pass |
| Supply | 3.0 to 3.6 V, source at least 0.6 A | |
| Current | Wi-Fi TX peak 375 mA (802.11b), 265 mA (802.11ax), RX about 113 mA | Sizes the 3.3 V rail |

### Pins

- 54 GPIOs reach the module pads: 0-25, 33-40, 42-61.
- GPIO26-28 and 30-32 drive the internal flash. PSRAM pins are not bonded out. Neither group can be used by mistake.
- Strapping pins:

| Pin | Role at reset | Treatment |
|---|---|---|
| GPIO36 | Flash and PSRAM supply voltage, pulled up inside the module | Leave unconnected |
| GPIO37 | JTAG source, ignored with default eFuses | Usable as an output |
| GPIO60 | Boot mode, weak pull-up | Must be high when entering download mode |
| GPIO61 | Boot mode, weak pull-up | High = normal boot. BOOT button to ground |

- USB 2.0 high-speed OTG has its own pads, DM and DP. The USB-Serial-JTAG block is separate, on GPIO33 and GPIO34. The ROM can download through either one, or through UART0 (GPIO58, 59).
- GPIO20-25 sit in a supply domain that starts at 3.3 V but can be switched to 1.8 V. Firmware must not switch it.
- Only GPIO0-7 can wake the chip from deep sleep.
- The datasheets give no table of power-up glitches. Every actuator enable therefore gets an external pull-down.

### Peripherals

| Need | S31 resource | Note |
|---|---|---|
| Camera | LCD_CAM DVP, direct pins GPIO46-57 | Same mapping as the Korvo-1 board |
| Display | SPI up to 80 MHz, PPA for blending and scaling | RGB would cost about 20 pins, and no spare pins exist |
| Audio | 2x I2S, full duplex | |
| Motors and encoders | 4x MCPWM, 4x PCNT | |
| Servos and backlight | LEDC | |
| Infrared | RMT, 4 TX and 4 RX channels | |
| Camera compression | Hardware JPEG codec | The OV5640 DVP driver does not list JPEG output |
| Analog | ADC1 on GPIO42-49 | No hardware calibration is reported in current board code, so use relative thresholds only |

### Antenna

The antenna occupies 18 x 6 mm at the top of the module. It must hang over the board edge, or the board must be cut away under it. The design guide asks for 15 mm of clearance in every direction, housing included. A palm-size robot cannot meet that. The plan is 5 mm to a plastic-only rear shell, with signal strength measured on the first prototype.

### Software status

- ESP-IDF support is a preview in v6.1. Official support is expected in v6.1.1.
- [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) already has S31 board folders, including Korvo-1.
- `esp_cam_sensor` lists S31 DVP support, with OV5640 (RGB565, YUV422) and OV2640. OV3660 is discontinued.
- [ESP-SR](https://github.com/espressif/esp-sr) v3.0 (2026-12-15) supports S31 for echo cancellation, full-duplex near-field processing, WakeNet and MultiNet7.

## 2. Reference repositories

All of these exist. Code may only be copied where the licence allows it.

| Repository | Licence | What to take from it |
|---|---|---|
| [kercre123/victor](https://github.com/kercre123/victor) | Check before use | Vector geometry (below), 200 Hz control loop, cliff-safe speed |
| [zayfod/pycozmo](https://github.com/zayfod/pycozmo) | MIT | Eye parameters: 128x64 canvas, 28x40 eye, lids. Robot state every 30 ms |
| [ElroyChenWI/esp32-robot-eyes](https://github.com/ElroyChenWI/esp32-robot-eyes) | MIT | About 38 fps for a full 240x320 frame over 40 MHz SPI on an S3. The chosen 135x240 panel has 42% as many pixels |
| [playfultechnology/esp32-eyes](https://github.com/playfultechnology/esp32-eyes) | GPL-3.0 | Emotion presets. Ideas only |
| [peng-zhihui/ElectronBot](https://github.com/peng-zhihui/ElectronBot) | GPL-3.0 | Servo packaging. Ideas only |
| [entireio/marvin](https://github.com/entireio/marvin) | MIT, CERN-OHL-S | Desktop robot structure |
| [jeevan9s/penguin-bot](https://github.com/jeevan9s/penguin-bot) | None | N20 + DRV8833 + OV2640 + 3 ToF. No reuse rights |
| [solitary-dev-50/tongdou](https://github.com/solitary-dev-50/tongdou) | CERN-OHL-P-2.0 | Compact S3 power switching |
| [hermanumrao/ESP32_deskbot](https://github.com/hermanumrao/ESP32_deskbot) | None | Its documents disagree on which ToF sensor is fitted |
| [espressif2022/esp_sparkbot](https://github.com/espressif2022/esp_sparkbot) | Apache-2.0 | ES8311 + camera + IMU in a small tracked body |
| [ETH-PBL/NanoSLAM](https://github.com/ETH-PBL/NanoSLAM) | GPL-3.0 | SLAM from 8x8 ToF on a microcontroller. Algorithm only |

### Vector geometry (from `cozmoConfig.h`)

| Item | Value |
|---|---|
| Wheel diameter, track, wheelbase | 29, 46, 48 mm |
| Head tilt | -22 to +45 degrees, pivot 49 mm above ground |
| Lift arm and travel | 66 mm arm, 32 to 92 mm high |
| Visible screen | 26 x 13 mm |
| Cliff sensors | 4, at +/-14 mm sideways, near both axles |
| Charger ramp | 7 degrees |
| Top speed, cliff-safe speed | 220 and 170 mm/s |

## 3. Voice

- The ES8311 driver in `esp_codec_dev` can return the DAC signal on the second ADC slot. That gives a sample-aligned echo reference with no extra ADC and no extra pin.
- Flow: ESP-SR echo cancellation and wake word on the robot, then Opus audio over Wi-Fi to the online assistant (the xiaozhi-esp32 pattern).

## 4. Localization on a microcontroller

- [NanoSLAM](https://arxiv.org/abs/2309.12008) reached 4.5 cm mapping accuracy with **four** VL53L5CX sensors, in under 250 ms and 87.9 mW of compute. A related study ([arXiv 2309.03678](https://arxiv.org/abs/2309.03678)) reports 12 cm.
- This robot has one sensor instead of four, so it must rotate to see a room. The published figure is a best case, not a promise.
- An occupancy grid of 10 x 10 m at 5 cm per cell is 40 KB at one byte per cell. Memory is not the limit. Sensor range and wheel slip are.

## 5. Infrared

The RMT peripheral generates the 38 kHz carrier and captures codes. ESP-IDF ships NEC transmit and receive examples. Air-conditioner protocols are long and vary by brand, so raw capture and replay should come first.
