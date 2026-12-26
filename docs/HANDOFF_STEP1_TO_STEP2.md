# Handoff: Step 1 to Step 2 (main PCB)

> **Start with [HANDOFF.md](HANDOFF.md).** It holds the current state and lists what is outdated here.

> Update 2026-12-24: Session 2A is finished. The board is now 58 x 39 mm, J9 and J10 are gone, the total is 2.202.467 VND, and the schematic is in `pcb/`. Read [04_step2_gate_report.md](04_step2_gate_report.md) first. Where this file disagrees, that report is right. The layout is in [05_step2_layout_report.md](05_step2_layout_report.md).

Written 2026-12-24. The user has provisionally locked Step 1. **No KiCad work exists. Start it only when the user says so.** This file holds only what the other documents do not say, or what is easy to miss in them.

## 1. File map

**Read, in this order** (all in `docs/`):

| File | Use it for |
|---|---|
| `01_system_architecture.md` | §8 power tree, §9 pin map, §10 board, wiring and solder order, §11 risks |
| `03_component_dimensions.json` | `components[].footprint` (exact pads or library name), `main_board_count` (side), `estimated_envelope` |
| `02_bom.md`, `02_bom.csv` | Notes column (feedback values, straps, wiring), section "Footprints". The csv is the same table |
| `00_research_notes.md` | §1 only: ESP32-S31 pads, straps, antenna |

These files are the source of truth now. Edit them by hand.

**Ignore:**

| Path | Why |
|---|---|
| `docs\*.old.*` (4 files) | An earlier ESP32-S3 robot. User's files: do not edit or delete |
| `../Anki Vector v18 Pro Max/` (next to the project folder, not in git) | That robot's PCB and CAD. Reference only, never reuse |
| `c5.txt` | Empty stray file, deleted on 2026-12-26 |
| Temp folder of the first sessions | Old generators, patch scripts and backups, deleted on 2026-12-26. The documents are edited by hand |

**Outside sources:** KiCad 10.0 is installed. The ESP32-S31 symbol and footprint are not in it. They are in [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries), as `ESP32-S31-WROOM-1`.

## 2. Locked decisions and bans

- **Board:** one PCB, 54 x 39 mm (40 mm wide at most), 4 layers, 1.6 mm, leaded HASL, 5 bare pieces from JLCPCB. No panel, no sub-boards.
- **Assembly:** all by hand. No JLC PCBA.
- **Paste:** the user's own, planned as SnPb 63/37. Never SnBi on this finish. No stencil in the budget.
- **Parts:** Vietnamese shops or Shopee only, no LCSC orders. The list and its 2.203.721 VND total are locked. The user has verified the VL53L8CX: do not ask for its link.
- **Bans:** dev boards, touch sensors, MAX98357A, ADS1115, 100 rpm motors, anki.bot treads.
- **Never drop:** 8x8 ToF, encoders, ES8311 with echo loopback, 4 cliff sensors on the native ADC, isolated AHT20, IR send and receive, dock.
- **Gate:** stop for approval after Step 2.

## 3. Gotchas

### Placement

1. **The board is tight.** Real KiCad courtyards plus wire holes fill about 79% of the top and 71% of the bottom. That excludes test pads, JP1 and mounting holes. Prove the placement before routing. Trim passives first: their quantities are guesses.
2. **"Top" points down.** In these documents, top faces the battery and bottom faces up. The ESP32-S31 is on the bottom.
3. **Height limits.** Top: 3.0 mm. Bottom: 3.5 mm, because the speaker chamber and head servo sit right above it. The only exception is a strip 31.0 to 41.2 mm from the antenna-end board edge, where J8 and J12 must go.
4. **The battery lies against the top side.** Trim every through-hole tail there (J12, J9, J10, wires).
5. **Keep the ESP32-S31 area clear of holes from the other side:** the 12 BMI160 pins, and the large solder holes under the DRV8833 and TP4056. The module body covers the first 19.5 mm of the board.
6. **No mounting holes are planned anywhere.** Decide how the shell holds the board before placement.
7. **The USB-C position is undecided.** The rear edge is antenna and the front edge is sensor bay, so it must be a long side. There the plug passes just above the track.
8. **The slide switch is off the board.** Its bent legs do not fit. Give it two holes sized for 22 AWG wire.

### Footprints

9. **ESP32-S31 hidden pads** carry USB, I2S, the motors, three encoder lines and six camera bits. One bad joint kills a feature. Do not put open vias in those pads. The datasheet allows one reflow pass, so the module goes on first and is not reheated.
10. **J2-J5 are side-entry, J8 is vertical.** The shop shows the vertical drawing on both pages. Keep vias and bare copper away from the two metal strips under each socket.
11. **BMI160 pin order** in `03` is seen from the component side. The module lies on its back, so do not mirror it. Its 5-hole row needs oval holes.
12. **J21 top-contact and bottom-contact sockets mirror the pin order.**

### Schematic gaps found during close-out (not solved in 01-03)

13. **The camera's 24-pin order is in no document.** Get it from the module drawing before drawing J21.
14. **CAM_D0-D7 are sensor pins Y2-Y9,** not Y0-Y7. RESETB and PWDN have no GPIO: tie PWDN low and give RESETB an RC pull-up.
15. **Camera I/O voltage.** At 2.8 V, the sensor's high level (about 2.52 V, scaled from its datasheet) clears the S31's 2.475 V threshold by only 45 mV. The datasheet allows I/O up to 3.3 V. Consider feeding DOVDD and the I2C0 pull-ups from the 3.26 V rail, and keep 2.8 V for the analog supply only.
16. **ToF lead J2 has six wires, but only five have a job:** 3.3 V, GND, SDA, SCL and LPn. The sixth is probably INT, which has no GPIO. Poll the sensor, or reuse GPIO39. Check how the module straps NCS in I2C mode.
17. **BMI160 supply.** A seller rates VIN from 3.2 V, and the rail is 3.26 V. Feed the 3V3 pin and VIN together.

## 4. Waiting on the user or on hardware

| Item | Needed before |
|---|---|
| Which face of the camera cable has bare contacts | Layout |
| Stencil: yes or no (+81.654 VND, recommended for the hidden pads) | PCB order |
| Paste alloy confirmed as SnPb 63/37 | Soldering |
| ESP32-S31 module in hand | PCB order |
| 1:1 paper print checked against the real BMI160, J21 and one SH1.0 socket | PCB order |
| ToF range test in the real home | Design freeze |
| JLC coupon expires 2027-01-21 | PCB order |

## 5. Final sanity check

Run on 2026-12-24 17:02. **Overall: PASS. `01`, `02` and `03` are in sync.**

| Check | Pass | Fail |
|---|---:|---:|
| `validate8.py`: pin map, BOM rules, stock, power, envelope | 54 | 0 |
| `sync.py`: independent cross-check of `01`, `02` md, `02` csv and `03`, plus the pin map against Espressif's own KiCad symbol | 35 | 0 |
| `links.py`: live links | 119 | 0 |
| Documents identical to a fresh regeneration | 4 | 0 |
| `*.old.*` files unchanged | 4 | 0 |

`sync.py` first failed on two real errors, both fixed before this run: resistor and capacitor footprint names in `03` that do not exist in KiCad, and a "two sensors" line in `00`. The old 62% board fill figure in `01` and `03` was also corrected with the KiCad courtyard numbers.

**What this does not prove:** no part has been measured, no schematic or layout exists, and nothing has been ordered.

SHA-256 (first 12 digits) of the checked files. If one differs, it was edited after this run:

| File | Hash |
|---|---|
| `00_research_notes.md` | `7fe1bcdc70e6` |
| `01_system_architecture.md` | `847be47bfdd7` |
| `02_bom.md` | `1f5a8226a6ba` |
| `02_bom.csv` | `25a541793959` |
| `03_component_dimensions.json` | `fbca31f5208d` |
