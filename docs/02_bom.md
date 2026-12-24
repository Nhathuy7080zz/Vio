# 02 - Bill of materials

Simplified revision. Prices and stock were read on 2026-12-24. USD prices use 26.340 VND/USD ([Vietcombank selling rate, 2026-12-22](https://doanhnghiepkinhtexanh.vn/ty-gia-usd-hom-nay-22122026-vietcombank-ban-ra-26340-dong-a57914.html)). The same rows are in [02_bom.csv](02_bom.csv). Sizes are in [03_component_dimensions.json](03_component_dimensions.json).

`Qty` is what one robot and one dock need. `Order_Qty` is what you pay for, including minimum orders.

## Landed cost

| Item | VND |
|---|---:|
| Main PCB from JLC, delivered (your $12) | 316.080 |
| ESP32-S31 module, locked by you | 263.400 |
| Shopee, VL53L8CX module | 500.000 |
| Tuyet Nga (dientutuyetnga.com) | 371.500 |
| icdayroi | 239.700 |
| thegioiic | 219.811 |
| Duc Huy (dientuduchuy.com) | 133.000 |
| TPU filament share | 8.976 |
| Freight inside Vietnam, 5 parcels | 150.000 |
| **Total** | **2.202.467** |
| **Total (USD)** | **84** |

- **PCB.** $12 delivered is your figure for one bare 4-layer board design, 5 pieces. It covers no stencil. If UPS bills import tax or a handling fee on delivery, that comes on top.
- **Camera.** Counted as 0, because the previous project BOM lists the 75 mm OV2640 as already owned. Buying one adds [202.000 VND](https://www.thegioiic.com/ov2640-camera-goc-66-do-cho-esp32-cam-dai-75mm).
- **You already have:** solder paste and soldering tools.
- **Not included:** printed shell, screws, spare wire, and an old USB cable for the dock.
- **Freight** is an estimate of 30.000 VND a shop.

## What was simplified

| Change | Saves (VND) |
|---|---:|
| Five board outlines (main, head, 2 cliff, dock) become one main board. No stencil, your $12 figure | 103.753 |
| Your own 75 mm camera replaces the short one, plus its parcel | 92.160 |
| One flat battery replaces a matched pair, plus its parcel | 35.700 |
| Your own solder paste | 34.807 |
| No 40-wire neck cable and sockets | 16.332 |
| Fewer sensor cables. Motors use their own | 12.500 |
| No power-switch MOSFETs, motor sense resistors or ferrite. One IR emitter instead of two | 16.141 |
| Servo leads soldered, no pin headers | 1.254 |
| **Total** | **312.647** |

The previous total was 2.515.114 VND. No feature was removed.

**Drawn on the main PCB instead of bought as modules:** the charger, battery protection, both boosts, the 3.3 V supply, the motor driver, the camera supply and the cliff sensor circuit.

**Which stayed as modules, and why.**

| Module | Bare chip in Vietnam |
|---|---|
| ES8311 audio | [One shop lists it at 28.500 VND](https://linhkienthuduc.com/san-pham/ic-giai-ma-va-chuyen-doi-am-thanh-es8311/), out of stock |
| BMI160 | None found, and no other bare 6-axis chip either |
| AHT20 | Must sit away from the board heat, so it needs its own piece anyway |
| VL53L8CX, LCD | Must sit at the front of the shell and in the head |

## Options, not applied

| Option | Change (VND) | What you give up |
|---|---:|---|
| Replace the audio module with an [INMP441 mic](https://www.thegioiic.com/china-inmp441-microphone-da-huong) and a [CKE8002 amplifier](https://www.thegioiic.com/cke8002-ic-audio-power-amplifier-3w-8-sop) drawn on the board | -101.606 | The echo reference moves from hardware to firmware. That is unproven here, so talking over the robot may work less well |
| Use the previous robot's [1.54 in LCD](https://icdayroi.com/man-hinh-lcd-spi-1-54-inch-240x240-ic-st7789-tft-ips) and a second SG90. Removes the Duc Huy parcel | -23.360 | A wider head, about 4 mm taller. Plastic gears in the lift arm |
| Drop the dock contacts and magnets | -18.240 | The robot cannot recharge itself |
| Add a JLC stencil, $3.10 | +81.654 | Nothing. It makes the 20 hidden pads under the ESP32-S31 much easier to solder |

The first option uses the PDM output that the [ESP32-S31 I2S driver documents](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s31/api-reference/peripherals/i2s.html).

A protected [18650 cell rated 3C](https://www.thegioiic.com/pin-sac-18650-2000mah-3-7v-3c-noi-ph2-0-2-chan-co-bao-ve) costs only 35.128 VND, but it is about 70 mm long and 18.5 mm thick. It would make the robot longer and taller, so it was rejected.

## Before you order

| Shop | Check |
|---|---|
| Tuyet Nga | Stock counters are negative on the motors (-17), battery (-15) and cables. Phone first. Ask for the motor gear ratio, and confirm that the 6-wire cable is in the set |
| Duc Huy | 9 LCD modules and 17 servos left |
| thegioiic | 15 DRV8833 left |
| Shopee | You have checked the VL53L8CX. Confirm that the board takes 3.3 V and is at most 36 mm wide |

If Tuyet Nga has no motors, hshop has [the same class at 145.000 VND](https://hshop.vn/dong-co-dc-giamtoc-ga12-n20-encoder), 189 in stock.

## Risks

| Part | Risk | Action |
|---|---|---|
| ESP32-S31-WROOM-1-N16R16V | $10 is your budget, not a price I found. JLC shows zero stock | Get the module before ordering the PCB |
| ESP32-S31 hidden pads | 20 pads of 0.4 mm sit under the module, and there is no stencil | Pre-tin them thinly, or add the stencil above. The order gives 5 boards |
| Battery | The shop gives no discharge rating | Load-test at 2.5 A before use |
| Module sizes | ToF, audio and LCD sizes come from photos | They are wired, not soldered to the PCB, so measure them before Step 3 draws the shell |
| Camera cable | Contacts may face either way, and the two socket types mirror the pin order | Check yours before the PCB is ordered |

## Footprints

All 36 lines that are soldered to the main PCB now have a footprint source. 31 use a stock footprint, from KiCad or Espressif. These 5 are drawn from a drawing:

| Part | Name | Pads |
|---|---|---|
| SW2,SW3 | Tact switch 3x4 mm, 2.5 mm high, 2 pins | Two pads 1.15 x 1.7, 5.5 mm outside to outside, 3.2 mm inside |
| MOD2 | GY-BMI160 6-axis IMU module | Rows of 7 and 5 holes at 2.54 mm pitch, 10.16 mm apart, the 5-hole row under holes 2 to 6. First hole 1.4 mm from both edges. Seen from the component side, left to right: SAO CS SDA SCL GND 3V3 VIN, then SDX SCX INT1 INT2 OCS. On a seller photo the 5-hole row sits about 0.2 mm towards VIN, so that row has round 1.2 mm holes. Do not use the two 3 mm holes |
| J21 | FPC socket 24P 0.5 mm, bottom contact | 24 pads 0.30 x 1.25 at 0.5 mm pitch, 11.5 mm first to last. Two tabs 2.4 wide, 18.8 mm outside to outside, 1.25 mm from tab to the centre of the first pad. Tabs start where the pads end and are about 2.7 long (scaled). Pin 1 is on the right, seen from the component side with the cable entering from below |
| J12 | XH2.54 2P right-angle header with housing and crimps | Two holes at 2.5 mm pitch, body 7.5 x 7.2 |
| L1-L3 | CD53 5852-4R7 inductor 4.7 uH 2.5 A | Two pads 5.5 x 2.15, 6.0 mm outside to outside, 1.7 mm gap |

The source of every line is in [03_component_dimensions.json](03_component_dimensions.json) under `footprint`. Wires from the motors, servos, audio module, power switch, thermistor and dock contacts go to plain plated holes, which need no measurement.

**Before paying for the PCB,** print the board 1:1 on paper and lay the BMI160, the camera socket and one SH1.0 socket on it. Their drawings come from sellers, not from the makers.

## Sizes to measure for the shell (19)

They do not hold up the PCB.

- MOD3: VL53L8CX 8x8 multizone ToF module (Scaled from the photo of the same class of module at dientuduchuy.com (34.9 mm over the ears, 23.4 mm board); not the Shopee board itself. Height is an estimate)
- MOD4: AHT20 temperature and humidity module (Shop page gives 10.4 x 15 mm; height is an estimate)
- U22-U25: TCRT5000 reflective IR sensor (Vishay TCRT5000 datasheet; shop part is OEM)
- DS1: 1.14 in IPS LCD module, 135x240, ST7789V, SPI (Scaled from the shop photo using the 2.54 mm pin pitch; depth is an estimate. The shop picture is marked 3.2 x 1.8 cm, and 1.8 does not match its own photo)
- CAM1: OV2640 DVP camera, 66 degrees, 75 mm cable (Estimate from the previous project)
- MOD1: ES8311 + NS4150B audio module with MEMS microphone (Scaled from the shop photo using the 2.54 mm pin pitch; height is an estimate)
- LS1: SPK-204 speaker 8 ohm 1 W, 20 mm (Previous project BOM, from the shop page)
- BT1: LiPo 603450 3.7 V 1200 mAh (Shop page)
- RT1: MF52-103 NTC thermistor 10k (Estimate for an MF52 bead)
- SW1: SS-12D06G5 slide switch, 2 A (Shop drawing: body 12.7 x 6.7 x 6.4, legs 4.8. The lever length is not given; 5 mm is read from the G5 in the name)
- M1,M2: GA12-N20 gear motor with encoder, 6 V 300 rpm, 50:1 (Olimex JGA12-N20 drawing (same motor class, not this exact shop SKU))
- TR1,TR2: Printed TPU 95A tread, 6 g each (Design value: 29 mm wheels, 48 mm wheelbase)
- SV1: SG90 micro servo, 180 deg, plastic gears (Body and ear sizes from the previous project BOM; height with shaft is an estimate)
- SV2: MG90S micro servo, 180 deg, metal gears (MG90S class size; ear length is an estimate)
- W1,W2: SH1.0 6P cable, 20 cm, two ends (Shop title)
- W3: SH1.0 8P cable, 20 cm, two ends (Shop title)
- P1,P2: Battery spring contact V6, 10x10 mm (Plate size from shop title; spring height is an estimate)
- F1: Bourns MF-NSMF200-2 resettable fuse 2 A (1206 package family)
- MG1-MG4: Neodymium magnet 5x2 mm (Shop title)

6 more board lines (MOD2, J21, Q4-Q6, F2, C1-C4, C17-C22) keep the caliper flag. MOD2 and J21 have sizes that are estimated or scaled. The others are standard packages whose shop part has no datasheet of its own.

## Full table

Passive quantities come from the finished schematic. `Order_Qty` leaves spares.

| Category | Designator_Group | Exact_Part_Name | Package_or_Footprint | Qty | Unit_Price_VND | Source_Tier | Assembly_Method | Order_Qty | Live_URL | Stock_Status | Datasheet_URL | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core compute | U1 | ESP32-S31-WROOM-1-N16R16V | SMD module 18x25.5, 40 edge pads P1.27 + 20 inner pads + EPAD | 1 | 263400 | User-supplied | Hand_SMD | 1 | [link](https://jlcpcb.com/partdetail/C55371224) | Bought by the user at a locked $10.00. JLC part C55371224 shows zero stock | [link](https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf) | Budget locked at $10.00 by the user, no freight or VAT counted. 20 of its pads are hidden under the module. |
| Core compute | SW2,SW3 | Tact switch 3x4 mm, 2.5 mm high, 2 pins | SMD | 2 | 741 | Tier1-thegioiic | Hand_SMD | 10 | [link](https://www.thegioiic.com/nut-nhan-3x4mm-cao-2-5mm-2-chan-smd) | In stock: 1465 (2026-12-24); MOQ 10 | [link](https://file.thegioiic.com/upload/large/3020.jpg) | BOOT and RESET. |
| Core compute | J1 | SHOU HAN TYPE-C 16PIN 2MD(073) receptacle | SMD pads + 4 THT tabs | 1 | 1710 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/cong-usb-cai-3-1-type-c-16-chan-thang-dan-smd) | In stock: 3109 (2026-12-24) | [link](https://file.thegioiic.com/upload/documents/1734591720_TYPE-C-16PIN.pdf) | Charging, flashing and debugging. |
| Core compute | U14 | ST USBLC6-2SC6 | SOT-23-6 | 1 | 5040 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/usblc6-2sc6-tvs-diode-5-25v-17v-sot-23-6l) | In stock: 215 (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/0d3a2ab954b34651a0695e7ccf534db0.pdf) | Protects the USB data pins of the $10 module. |
| Localization | MOD3 | VL53L8CX 8x8 multizone ToF module | Module, 1x9 P2.54, two ear holes | 1 | 500000 | Tier1-Shopee | Offboard_Mechanical | 1 | Shopee listing chosen and checked by the user; no link recorded | Price reported by the user (2026-12-24); stock not checked | [link](https://datasheet.lcsc.com/datasheet/pdf/7f4bc14e797e6799c474b8931a563702.pdf) | Reference board pins: VIN GND SDA SCL MISO LPn INT NCS SPI_I2C_N. Mounted upside down. Bridge SPI_I2C_N and NCS to GND on the module for I2C; six wires go to the main board: VIN GND SDA SCL LPn INT. Remove the cover lens for the first tests. [CALIPER CHECK] |
| Localization | MOD2 | GY-BMI160 6-axis IMU module | Module 18x13, P2.54 | 1 | 45000 | Tier1-icdayroi | Hand_THT | 1 | [link](https://icdayroi.com/cam-bien-gyroscope-6-truc-gy-bmi160) | In stock per icdayroi stock feed (2026-12-24) | [link](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi160-ds000.pdf) | Join VIN and 3V3 and feed both from 3.26 V. Tie SAO to GND for address 0x68, and CS to 3V3 for I2C. Soldered flat on the main board. No shop here sells a bare 6-axis chip. [CALIPER CHECK] |
| Environment | MOD4 | AHT20 temperature and humidity module | Module, 1x4 P2.54 | 1 | 22000 | Tier1-icdayroi | Offboard_Mechanical | 1 | [link](https://icdayroi.com/cam-bien-nhiet-do-do-am-aht20-giao-tiep-i2c) | In stock per icdayroi stock feed (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/4041f814f74dc23f80e16d036fbdeb72.pdf) | Typical +/-0.3 C and 2 %RH. Address 0x38. Sits in its own vent pocket in the head. [CALIPER CHECK] |
| Safety sensors | U22-U25 | TCRT5000 reflective IR sensor | THT 10.2x5.8x7.0 | 4 | 4560 | Tier1-thegioiic | Offboard_Mechanical | 4 | [link](https://www.thegioiic.com/tcrt5000-cam-bien-hong-ngoai-phan-xa) | In stock: 396 (2026-12-24) | [link](https://www.vishay.com/docs/83760/tcrt5000.pdf) | Glued into the base and wired directly. The two sensors on each side share one ADC line; front and rear LEDs are pulsed separately. [CALIPER CHECK] |
| Display | DS1 | 1.14 in IPS LCD module, 135x240, ST7789V, SPI | Module, 1x8 P2.54 | 1 | 80000 | Tier1-dientuduchuy | Offboard_Mechanical | 1 | [link](https://dientuduchuy.com/products/man-hinh-tft-ips-1-14-135x240-chip-st7789v) | In stock: 9 (2026-12-24) | N/A - generic part, shop publishes no datasheet | Pins GND VCC SCL SDA RES DC CS BLK, wired one to one to J8. [CALIPER CHECK] |
| Camera | CAM1 | OV2640 DVP camera, 66 degrees, 75 mm cable | 24P 0.5 mm FPC | 1 | 0 | User-owned | Offboard_Mechanical | 0 | [link](https://www.thegioiic.com/ov2640-camera-goc-66-do-cho-esp32-cam-dai-75mm) | Already owned, per the previous project BOM. 202.000 VND if you must buy one, 17 in stock (2026-12-24) | [link](https://www.uctronics.com/download/cam_module/OV2640DS.pdf) | The 75 mm cable reaches from the head straight to the main board. The usual 21 mm version does not. [CALIPER CHECK] |
| Camera | J21 | FPC socket 24P 0.5 mm, bottom contact | SMD | 1 | 3000 | Tier1-icdayroi | Hand_SMD | 1 | [link](https://icdayroi.com/socket-fpc-0-5mm-24p-bottom) | In stock per icdayroi stock feed (2026-12-24) | [link](https://bizweb.dktcdn.net/100/190/540/files/fpc-beb57de3-2661-457d-896e-31809199f090.jpg) | The contacts press on the underside of the cable, so this socket needs a cable with its bare contacts on the far side from the lens. Before ordering the PCB, check the cable with a meter: contacts facing you, end down, contacts 2 and 15 from the right should beep together. [CALIPER CHECK] |
| Camera | U32 | MicrOne ME6211C28M5G 2.8 V LDO | SOT-23-5 | 1 | 1500 | Tier1-icdayroi | Hand_SMD | 1 | [link](https://icdayroi.com/me6211c28m5g) | In stock per icdayroi stock feed (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/9d2921049f60470683cf40648b87ef79.pdf) | Camera analog supply (AVDD) only. Camera I/O and the I2C0 pull-ups run from 3.26 V. |
| Camera | U33 | AMS1117-1.2 LDO | SOT-223 | 1 | 1200 | Tier1-icdayroi | Hand_SMD | 1 | [link](https://icdayroi.com/ams1117-1-2v) | In stock per icdayroi stock feed (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/33adf36a71e298ca40968a589cb6db3a.pdf) | OV2640 core, fed from 3.3 V. Draws about 5 mA of its own. |
| IR blaster | D20 | Vishay TSAL6200 940 nm emitter | 5 mm THT | 1 | 3990 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/tsal6200-led-phat-hong-ngoai-5mm-940nm) | In stock: 270 (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/bbcabc23f98447aab62bd9de828541ec.pdf) | About 180 mA pulses, 200 mA peak rating. One emitter: the robot turns to aim. |
| IR blaster | U31 | VS1838B 38 kHz IR receiver | 3-pin THT | 1 | 2280 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/vs1838b-hx1838-led-thu-hong-ngoai) | In stock: 1941 (2026-12-24) | [link](https://file.thegioiic.com/upload/large/4603.jpg) | Learning input. |
| Audio | MOD1 | ES8311 + NS4150B audio module with MEMS microphone | Module, 1x10 P2.54 | 1 | 140000 | Tier1-icdayroi | Hand_THT | 1 | [link](https://icdayroi.com/module-am-thanh-ky-thuat-so-tich-hop-micro-es8311-ns4150b-codec) | In stock per icdayroi stock feed (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/333c4745650c47b22df304e43da4c3e5.pdf) | Pins SDA SCL MCK BCK DI WS DO 3V3 VCC GND, plus a PA_EN pad. Joined to the main board by 11 short wires. VCC takes 3.3 V; the 3V3 pin takes it through 10 ohm. Echo reference comes from the ES8311 internal loopback. [CALIPER CHECK] |
| Audio | LS1 | SPK-204 speaker 8 ohm 1 W, 20 mm | Round cone | 1 | 6840 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/spk-204-loa-8-ohm-1w-20mm) | In stock: 353 (2026-12-24) | N/A - generic part, shop publishes no datasheet | Rear deck, facing up, sealed chamber. Wires go to the SPK socket of the audio module. [CALIPER CHECK] |
| Power | BT1 | LiPo 603450 3.7 V 1200 mAh | Pouch, 2-wire | 1 | 77000 | Tier1-dientutuyetnga | Offboard_Mechanical | 1 | [link](https://dientutuyetnga.com/products/pin-lipo-1200mah-603450) | On sale, shop counter -15: phone to confirm (2026-12-24) | N/A - generic part, shop publishes no datasheet | Discharge rating not published. Peak need is 2.1 A for under 0.6 s. Load-test at 2.5 A before use: at most 0.25 V of drop near 3.5 V. Same size at 10 mm thick: 2000 mAh, 85.000 VND. [CALIPER CHECK] |
| Power | J12 | XH2.54 2P right-angle header with housing and crimps | THT P2.5 | 1 | 912 | Tier1-thegioiic | Hand_THT | 1 | [link](https://www.thegioiic.com/bo-dau-noi-xh2-54mm-2-chan-cong-kem-kim-bam-day) | In stock: 33458 (2026-12-24) | [link](https://file.thegioiic.com/upload/large/4576.jpg) | 3 A contact. |
| Power | U11 | DW01A battery protection IC | SOT-23-6 | 1 | 1140 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/dw01a-ic-bao-ve-pin-1-cell-sot-23-6) | In stock: 591 (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/0d2b2b5e8d1207bf276387cb4ff3a495.pdf) | The shop does not say whether the pack has its own protection. |
| Power | Q9,Q10 | 8205LA dual N-MOSFET | TSSOP-8 | 2 | 1710 | Tier1-thegioiic | Hand_SMD | 2 | [link](https://www.thegioiic.com/8205la-mosfet-2-kenh-n-20v-6a-8-tssop) | In stock: 591 (2026-12-24) | [link](https://file.thegioiic.com/upload/documents/1734590920_Shenzhen-Fuman-Elec-8205LA.pdf) | Protection switch, two in parallel so that it does not trip at 2.1 A on a low battery. |
| Power | U2 | TOPPOWER TP4056 1S charger | ESOP-8 | 1 | 5700 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/tp4056-ic-sac-pin-li-ion-1-cell-1-a-4-2v-8-sop) | In stock: 411 (2026-12-24) | [link](https://datasheet.lcsc.com/datasheet/pdf/d328ee101cbb1f3719611cd61db479c2.pdf) | PROG 2.2k = 0.5 A charge. |
| Power | RT1 | MF52-103 NTC thermistor 10k | Leaded bead | 1 | 1026 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/mf52-103-dien-tro-nhiet-ntc-10-kohm) | In stock: 1115 (2026-12-24) | N/A - generic part, shop publishes no datasheet | Taped to the battery: the robot charges alone in its dock. [CALIPER CHECK] |
| Power | Q1 | AO3401 P-MOSFET | SOT-23 | 1 | 500 | Tier1-icdayroi | Hand_SMD | 5 | [link](https://icdayroi.com/ao3401) | In stock per icdayroi stock feed (2026-12-24); MOQ 5 | [link](https://datasheet.lcsc.com/datasheet/pdf/fee353dd1e9e0bc90b295f14f381aa4c.pdf) | Pack of 5 for 2.500 VND. Disconnects the battery from the load while 5 V is present. |
| Power | Q4-Q6 | SI2302DS N-MOSFET | SOT-23 | 3 | 500 | Tier1-icdayroi | Hand_SMD | 5 | [link](https://icdayroi.com/si2302ds) | In stock per icdayroi stock feed (2026-12-24); MOQ 5 | [link](https://www.vishay.com/docs/63653/si2302dds.pdf) | Pack of 5 for 2.500 VND. Front cliff LEDs, rear cliff LEDs, IR emitter. [CALIPER CHECK] |
| Power | D1-D3,D6,D7 | SS34 Schottky diode 3 A | SMA | 5 | 570 | Tier1-thegioiic | Hand_SMD | 10 | [link](https://www.thegioiic.com/ss34-sma-diode-schottky-3a) | In stock: 14727 (2026-12-24); MOQ 10 | [link](https://datasheet.lcsc.com/datasheet/pdf/dfa1ff67dea875d0135103ba9ada713a.pdf) | D1 USB, D2 dock, D3 system path. D6 and D7 are the boost diodes, beside U9 and U10. |
| Power | D5 | SMAJ5.0A TVS | SMA | 1 | 570 | Tier1-thegioiic | Hand_SMD | 10 | [link](https://www.thegioiic.com/smaj5-0a) | In stock: 6968 (2026-12-24); MOQ 10 | [link](https://www.vishay.com/docs/88390/smaj50a.pdf) | On the joined 5 V input. The dock contacts are exposed to static. |
| Power | SW1 | SS-12D06G5 slide switch, 2 A | THT, side lever | 1 | 3420 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/ss-12d06g5-cong-tac-truot-3-chan-xuyen-lo-on-on-chinh-ngang-1p2t-2a) | In stock: 917 (2026-12-24) | [link](https://file.thegioiic.com/upload/large/64655.jpg) | Fixed in the shell and joined to the main board by two short 22 AWG wires. Its bent legs need about 11 mm of board depth, which does not fit. Carries the whole load current directly, so no MOSFET is needed. The battery still charges with it off. [CALIPER CHECK] |
| Power | U9,U10 | AEROSEMI MT3608 boost converter | SOT-23-6 | 2 | 3990 | Tier1-thegioiic | Hand_SMD | 2 | [link](https://www.thegioiic.com/mt3608-ic-dieu-chinh-tang-ap-2a-sot-23-6) | In stock: 2837 (2026-12-24) | [link](https://www.olimex.com/Products/Breadboarding/BB-PWR-3608/resources/MT3608.pdf) | U9 feeds only the 3.3 V buck. U10 feeds only the servos and is enabled by GPIO40. 7.3k over 1k = 4.98 V. |
| Power | U8 | MPS MP2315GJ-Z synchronous buck, 3 A | TSOT-23-8 | 1 | 10000 | Tier1-icdayroi | Hand_SMD | 1 | [link](https://icdayroi.com/mp2315gj-z) | In stock per icdayroi stock feed (2026-12-24) | [link](https://docs.rs-online.com/28eb/A700000013717006.pdf) | 10k over 3.2k (2.2k + 1k) = 3.26 V, with 50k in series to FB. Check the marking on arrival: MPS parts read AGC. JSMSEMI sells a copy under the same name. |
| Power | L1-L3 | CD53 5852-4R7 inductor 4.7 uH 2.5 A | CD53 | 3 | 1140 | Tier1-thegioiic | Hand_SMD | 3 | [link](https://www.thegioiic.com/cuon-cam-dan-smd-cd53-5852-4r7-4-7uh-2-5a) | In stock: 546 (2026-12-24) | [link](https://file.thegioiic.com/upload/large/19892.jpg) | Two boosts and the buck. |
| Power | F2 | Bourns MF-MSMF075/24-2 resettable fuse 0.75 A | 1812 | 1 | 2850 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/mf-msmf075-24-2-cau-chi-tu-phuc-hoi-1812-24v-0-75a) | In stock: 2366 (2026-12-24) | [link](https://www.bourns.com/docs/product-datasheets/mfmsmf.pdf) | Servo 5 V branch. Trips at 1.5 A, slowly. [CALIPER CHECK] |
| Passives | C1-C4 | Tantalum capacitor 100 uF 16 V | 3528 (case B) | 4 | 3000 | Tier1-icdayroi | Hand_SMD | 4 | [link](https://icdayroi.com/tu-tantalum-100uf-16v-smd3528) | In stock per icdayroi stock feed (2026-12-24) | N/A - generic part, shop publishes no datasheet | 1x VSYS, 2x servo 5 V, 1x camera 1.2 V (the AMS1117 needs its series resistance). Polarised: the stripe is positive. [CALIPER CHECK] |
| Passives | C5-C14 | Samsung 22 uF 16 V capacitor | 0805 | 10 | 912 | Tier1-thegioiic | Hand_SMD | 12 | [link](https://www.thegioiic.com/tu-gom-0805-22uf-16v) | In stock: 3036 (2026-12-24); MOQ 5 | [link](https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf) | Buck, boosts, 5 V input, 3.3 V rail. |
| Passives | C17-C22 | Yageo 10 uF 16 V capacitor | 0603 | 6 | 684 | Tier1-thegioiic | Hand_SMD | 10 | [link](https://www.thegioiic.com/tu-gom-0603-10uf-16v) | In stock: 17930 (2026-12-24); MOQ 10 | N/A - generic part, shop publishes no datasheet | Local bulk. [CALIPER CHECK] |
| Passives | C25-C31 | Samsung 1 uF 16 V capacitor | 0603 | 7 | 342 | Tier1-thegioiic | Hand_SMD | 20 | [link](https://www.thegioiic.com/tu-gom-0603-1uf-16v) | In stock: 2240 (2026-12-24); MOQ 20 | [link](https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf) | LDOs, motor driver VINT (two in parallel), EN, LCD and camera reset timing. |
| Passives | C37-C53 | Samsung 100 nF 50 V capacitor | 0603 | 17 | 217 | Tier1-thegioiic | Hand_SMD | 40 | [link](https://www.thegioiic.com/tu-gom-0603-100nf-0-1uf-50v) | In stock: 71470 (2026-12-24); MOQ 20 | [link](https://datasheet.lcsc.com/datasheet/pdf/02336ea48ea44ca18c72517dd3cb7b47.pdf) | Decoupling, buck bootstrap, motor driver charge pump. |
| Passives | R-1K | Resistor 1k 1% | 0603 | 7 | 76 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-1-kohm-0603-1-) | In stock: 12337 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | Feedback, series protection, VIN5 discharge, backlight pull-down. |
| Passives | R-2K2 | Resistor 2.2k 1% | 0603 | 10 | 76 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-2-2-kohm-0603-1-) | In stock: 23300 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | I2C pull-ups, charge current, feedback, cliff sensor loads. |
| Passives | R-10K | Resistor 10k 1% | 0603 | 13 | 76 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-10-kohm-0603-1) | In stock: 64100 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | Straps, enables, pull-downs, buck feedback. |
| Passives | R-100K | Resistor 100k 1% | 0603 | 13 | 76 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-100-kohm-0603-1-) | In stock: 16898 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | Battery and input sense dividers, gate pull-downs, buck enable, AAM and loop resistors. |
| Passives | R-100 | Resistor 100R 1% | 0603 | 5 | 76 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-100-ohm-0603-1-) | In stock: 69486 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | Cliff LEDs, about 20 mA each. Battery protection supply. |
| Passives | R-22 | Resistor 22R 1% | 0603 | 4 | 76 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-22-ohm-0603-1-) | In stock: 31950 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | Camera and LCD clock damping, buck bootstrap. |
| Passives | R-5K1 | Resistor 5.1k 1% | 0805 | 5 | 95 | Tier1-thegioiic | Hand_SMD | 50 | [link](https://www.thegioiic.com/dien-tro-5-1-kohm-0805-1-) | In stock: 3864 (2026-12-24); MOQ 50 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | USB-C CC, thermistor bias, boost feedback. Not stocked in 0603. |
| Passives | R-10 | Resistor 10R 5% | 1206 | 2 | 101 | Tier1-thegioiic | Hand_SMD | 25 | [link](https://www.thegioiic.com/dien-tro-10-ohm-1206-5-) | In stock: 4930 (2026-12-24); MOQ 25 | [link](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf) | IR emitter current, codec supply filter. |
| Drivetrain | U12 | TI DRV8833PWPR dual H-bridge | HTSSOP-16 5.0x4.4 | 1 | 15960 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/drv8833pwpr-ic-dieu-khien-dong-co-co-choi-than-dong-co-buoc-1-5a-16-htssop) | In stock: 15 (2026-12-24) | [link](https://file.thegioiic.com/upload/documents/1734591970_DRV8833PWPR_pdf.pdf) | Runs from the switched battery rail. Sense pins go straight to ground. |
| Drivetrain | M1,M2 | GA12-N20 gear motor with encoder, 6 V 300 rpm, 50:1 | N20, 3 mm D-shaft x 10 mm | 2 | 140000 | Tier1-dientutuyetnga | Offboard_Mechanical | 2 | [link](https://dientutuyetnga.com/products/jga-n20-dong-co-giam-toc-encoder-300rpm) | On sale, shop counter -17: phone to confirm (2026-12-24) | [link](https://www.olimex.com/Products/Robot-CNC-Parts/GearMotors/MG-12V-1-100-DE/resources/Olimex_MG-12V-DE_Datasheet.pdf) | Shop lists 3-6 V, 7 pulses, encoder 3.3 V or 5 V. Ask for the gear ratio (50:1 expected). The photo shows a 6-wire cable in the set: solder its bare end to the main board. Find encoder VCC and GND on the real motor first, because wire colours differ between suppliers. Backup: hshop, 145.000 VND, 189 in stock. [CALIPER CHECK] |
| Drivetrain | TR1,TR2 | Printed TPU 95A tread, 6 g each | Printed loop 11 mm wide | 2 | 4488 | Tier1-Lazada | Offboard_Mechanical | 2 | [link](https://www.lazada.vn/products/pdp-i13455259518.html) | Listed in stock, 250 g spool (2026-12-24) | N/A - generic part, shop publishes no datasheet | Price is the filament used. A full 250 g spool is 187.000 VND. PLA links joined with 1.75 mm filament pins also work, as in the previous robot. [CALIPER CHECK] |
| Actuators | SV1 | SG90 micro servo, 180 deg, plastic gears | 22.5x11.8x22.7 body, 3P 2.54 lead | 1 | 29640 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/sg90-dong-co-servo-180-do-1-2-2-4-kg-cm-4-8-6v) | In stock: 443 (2026-12-24) | N/A - generic part, shop publishes no datasheet | Head tilt. Stall about 0.65 A. Cut the plug off and solder the three wires to the main board. [CALIPER CHECK] |
| Actuators | SV2 | MG90S micro servo, 180 deg, metal gears | 22.8x12.2x28.5, 3P 2.54 lead | 1 | 53000 | Tier1-dientuduchuy | Offboard_Mechanical | 1 | [link](https://dientuduchuy.com/products/servo-mg90s-banh-rang-kim-loai-180-do) | In stock: 17 (2026-12-24) | N/A - generic part, shop publishes no datasheet | Lift arm. Stall assumed 0.8 A. Cut the plug off and solder the three wires to the main board. [CALIPER CHECK] |
| Wiring | J2-J5 | SH1.0 6P side-entry SMD header | SMD P1.0 | 4 | 1083 | Tier1-thegioiic | Hand_SMD | 4 | [link](https://www.thegioiic.com/dau-sh1-0mm-6-chan-dan-smd-nam-ngang) | In stock: 1954 (2026-12-24) | [link](https://file.thegioiic.com/upload/large/13012.jpg) | ToF, left cliffs, right cliffs, head sensors. |
| Wiring | J8 | SH1.0 8P vertical SMD header | SMD P1.0 | 1 | 1482 | Tier1-thegioiic | Hand_SMD | 1 | [link](https://www.thegioiic.com/dau-sh1-0mm-8-chan-dan-smd-thang-dung) | In stock: 131 (2026-12-24) | [link](https://file.thegioiic.com/upload/large/13011.jpg) | LCD. |
| Wiring | W1,W2 | SH1.0 6P cable, 20 cm, two ends | Wire harness | 2 | 4500 | Tier1-dientutuyetnga | Offboard_Mechanical | 2 | [link](https://dientutuyetnga.com/products/sh1-0mm-day-bus-6-pin-dai-20cm-2-dau) | On sale, shop counter -130: phone to confirm (2026-12-24) | N/A - generic part, shop publishes no datasheet | Cut each into two leads: head 12 cm and ToF 8 cm, then two cliff leads of 10 cm. Wire by contact position, never by colour. [CALIPER CHECK] |
| Wiring | W3 | SH1.0 8P cable, 20 cm, two ends | Wire harness | 1 | 5500 | Tier1-dientutuyetnga | Offboard_Mechanical | 1 | [link](https://dientutuyetnga.com/products/sh1-0mm-day-bus-8-pin-dai-20cm-2-dau) | On sale, shop counter -85: phone to confirm (2026-12-24) | N/A - generic part, shop publishes no datasheet | Cut to about 12 cm for the LCD. [CALIPER CHECK] |
| Dock | P1,P2 | Battery spring contact V6, 10x10 mm | 10x10 plate | 2 | 855 | Tier1-thegioiic | Offboard_Mechanical | 10 | [link](https://www.thegioiic.com/lo-xo-tiep-xuc-chan-pin-aa-han-pcb-v6-10x10mm) | In stock: 1201 (2026-12-24); MOQ 10 | N/A - generic part, shop publishes no datasheet | Glued into the printed dock and wired to an old USB cable. No dock PCB. [CALIPER CHECK] |
| Dock | F1 | Bourns MF-NSMF200-2 resettable fuse 2 A | 1206 | 1 | 1482 | Tier1-thegioiic | Offboard_Mechanical | 1 | [link](https://www.thegioiic.com/mf-nsmf200-2-cau-chi-tu-phuc-hoi-1206-6v-2a) | In stock: 2044 (2026-12-24) | [link](https://www.bourns.com/docs/product-datasheets/mfnsmf.pdf) | Soldered in line with the 5 V wire. Protects the exposed contacts. [CALIPER CHECK] |
| Dock | MG1-MG4 | Neodymium magnet 5x2 mm | Disc | 4 | 2052 | Tier1-thegioiic | Offboard_Mechanical | 4 | [link](https://www.thegioiic.com/nam-cham-hinh-tron-5x2mm) | In stock: 223 (2026-12-24) | N/A - generic part, shop publishes no datasheet | 2 robot, 2 dock. [CALIPER CHECK] |
