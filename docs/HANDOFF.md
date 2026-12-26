# Vio handoff: start here

Written 2026-12-26 on top of commit `cf4b3fa`. This is the one entry point for a new session. It says where the project stands, what the user announced, and how to carry out a change of parts. Units are mm. `<repo>` = the checkout, `<KiCad>` = the KiCad 10 install folder.

Vio is a palm-size desktop robot in the style of Anki Vector: ESP32-S31 board, colour LCD face, camera, 8x8 ToF sensor, tracks, a tilting head and a lift.

## 1. Status

| Step | State | Read |
|---|---|---|
| 1. Architecture and BOM | Done. **Will change**, see section 2 | [01](01_system_architecture.md), [02 table](02_bom.md), [02 csv](02_bom.csv), [03 sizes](03_component_dimensions.json) |
| 2. Main PCB rev A | Finished and audited: 58 x 39, 4 layers, 173 parts, DRC 0 errors, 0 open, 0 parity, schematic check 25 of 25. **Not approved, not ordered. Will be partly redone** | [04 schematic](04_step2_gate_report.md), [05 layout](05_step2_layout_report.md) |
| PCB re-route (clean look) | Paused and unfinished. Its plan and coordinates belong to the old placement, so they are outdated | [HANDOFF_PCB_REROUTE](HANDOFF_PCB_REROUTE.md), [07 rules](07_pcb_routing_rules.md) |
| 3. Shell | Finished 2026-12-26. All checks on the computer pass. **Nothing printed, nothing measured.** Will be slightly adjusted | [06](06_step3_shell_report.md), [LAYOUT](../cad/layout/LAYOUT.md) |
| 4. Firmware | **Not started. Must not start without the user's word** | |

## 2. What comes next, and what is not known

The user said on 2026-12-26: parts and architecture change, so part of the PCB must be redone and the shell slightly adjusted. **The user has not said which parts.** Do not guess and do not start editing.

Ask these in one go:

1. Which parts change, and to what (exact name or shop link)? What changes in the architecture (power, buses, functions added or dropped)?
2. Why: price, stock, function, look? This decides what counts as a good replacement.
3. Which of these stay fixed: outline 58 x 39, the two screw holes, connector places and faces, antenna end, robot size (113.5 to 121.5 long, 69.8 wide, 84.0 high)?
4. Is the total of 2.202.467 VND a limit, or may it grow? Do the old bans and must-keep lists (section 3) still hold?
5. Do the rules of the clean re-route ([07](07_pcb_routing_rules.md)) hold for the new board? May a few slow signals use In1? May small parts move by more than 0.5?
6. Does the work move to Altium? On 2026-12-25 the schematic was imported into `pcb/altium/` (local folder). The purpose is not known. All tools in this repository need KiCad files.
7. Which parts are already bought or in hand? Which of them can be measured now?

## 3. Standing decisions and rules of the user

- **Language:** answer in natural, concise Vietnamese. Documents, labels and code comments are in English.
- **Gated steps:** stop after each one and wait. Decisions that are locked in the documents need approval before a change.
- **Looks count too:** clean routing, a cute Vector shape (the back wraps round the head, front wheels larger than the rear ones).
- Stop only programs that you started. Do not save Fusion documents to the cloud without the user's word.
- **Buying:** an agent never orders anything. Parts come from Vietnamese shops or Shopee. No LCSC orders. From JLC only the bare PCB, and the stencil if the user wants it (+81.654 VND, **not** in the total).
- Landed cost counts: price x **Order_Qty** plus freight. A new shop adds about 30.000 VND. Record price, stock, date and link for every new part.
- Banned: dev boards, touch sensors, MAX98357A, ADS1115, 100 rpm motors, anki.bot treads.
- Never drop without asking: 8x8 ToF, encoders, ES8311 with echo loopback, 4 cliff sensors, isolated AHT20, IR send and receive, dock.
- `02_bom.md`, "Options, not applied", already has prices for four alternatives.
- **The repository is public.** No personal data. Never edit or delete `docs/*.old.*`. Commits use the GitHub noreply address and have no attribution lines.
- Stay out of git: `docs/refs/`, `pcb/altium/`, `.gitignore`, `.gitattributes`, environment files, `.serena/`, `*.kicad_prl`, `.history/`. The list is in `.git/info/exclude`, so it protects this computer only, not a fresh clone.
- **Never `git add -A`.** Add files by name. KiCad rewrites `pcb/Vio.kicad_pro` with its own defaults when it opens the project; look at the rules in `git diff` before you commit it.
- Finished work belongs in the main project folder and in `main`, not only in a worktree.

## 4. Order of work for a parts change

| # | Step | Done when | Approval |
|---|---|---|---|
| 1 | Decide: answers to section 2, new parts with price and data sheet, effect on pins and power (section 5) | One table old -> new with cost and what it touches | **User approves the list** |
| 2 | `02_bom.csv`, `02_bom.md`, `03`, `01` (pin map section 9, power section 8, wiring section 10) | Totals agree in all files | |
| 3 | Schematic by hand in KiCad, `expected_connections.txt` from the data sheets | `verify_schematic.py` all pass, ERC 0 errors | |
| 4 | Footprints and 3D boxes of new parts | Pads compared with the drawing, pin 1 checked | |
| 5 | Placement. Keep outline, holes, tongues, antenna and connectors if you can | `rules.py` (edited for the new parts) passes, heights inside section 5.3 | **User, if anything the shell uses moves** |
| 6 | Routing | DRC 0 errors, 0 open, 0 parity; style check looked at | **User sees the renders** |
| 7 | Board STEP and PDFs | Files newer than the board | |
| 8 | Shell layout: board numbers, parts, wires (sections 5, 6) | `check_layout.py` passes in full | |
| 9 | Outside view with `render_all.py --model` | Shape is still what the user liked | **User, if the look changes** |
| 10 | Fusion build, export, check of exports, trial slice, pictures | `verify_log.txt` ends with pass, no `NOT ONE BODY` | User decides on Save |
| 11 | Reports `05`, `06`, this file; commit by file name, push | Main folder, `main` and GitHub agree | **Stop. User approves board and shell** |

**In parallel:** 2 and 4 while 3 is under review. Step 8 can start in a private copy as soon as step 5 is fixed, with the STEP of the unrouted board, because the shell needs only outline, holes, connectors and heights. The small test prints and all measuring can start any time for parts that do not change.
**Not in parallel:** two writers in `pcb/`, or KiCad open while a script writes there. Fusion, the layout check and DRC all load the processor: at most 4 processes in all.

## 5. Impact of a change

Sheets are in `pcb/`: **P** `power`, **M** `mcu_usb`, **S** `sensors_audio`, **A** `actuators_connectors`. "Top" in the documents is the face that looks down, "bottom" looks up and carries the ESP32.
Shell symbols are in `cad/layout/`: **ML** `make_layout.py`, **PH** `parts_head.py`, **DA** `datums.py`, **CH** `check_layout.py`, **EX** `extra_checks.py`. Search for the symbol name.

### 5.1 By part

| Part or feature | Schematic | Board | Shell symbol -> printed parts | Checks |
|---|---|---|---|---|
| Processor U1 | M: U1, C13, C29, C46, R28-R30, SW2, SW3 | Antenna end, thermal vias, nearly all signals | EX `ANTENNA`, ML `antenna_*` -> rear_cover, speaker_lid | verify_schematic; guards |
| Power chips, coils | P: U2, U8-U11, U32, U33, L1-L3, Q1, Q9, Q10. Parts round each converter: list below | Hot loops, copper areas, heights | none if heights stay inside 5.3 | set points in verify_schematic; `rules.py`; guards |
| USB-C J1 | M: J1, U14, C39, R26, R27 | Edge y = 0 | ML `UX0..UZ1`, `USB_HOLE` -> chassis, rear_cover | guards, fits |
| Battery BT1 | P: J12, U11, RT1 | J12 | DA `CELL` -> rear_cover, speaker_lid, perhaps battery_lid | static, fits, assembly |
| Power switch SW1 | P: SW1 (2 wire holes) | Wire holes | ML `SWX`, `SWY` -> chassis | fits |
| Dock P1, P2, magnets | P: D2, J6 | Wire holes | ML `DX`, `DY`, `MGZ` -> chassis | fits |
| LCD DS1 | A: J8, C30, C53, R53-R56 | J8 | PH `LCD0`, `LZ0` (place only, the size is typed: see below) -> head_front, head_rear, face_plate | fits, head, look |
| Camera CAM1 | S: J21, R31, R32, R36-R38, C31, C50-C52; P: U32, U33, C4, C22, C25, C26 | J21, camera bus | PH `CY`, `CZ` -> head_front, face_plate. Cable is solved again | guards, head |
| ToF MOD3 (VL53L8CX) | S: J2, C19, C48, R35 | J2 | ML `TOFX`, `TOFZ` -> chassis | fits, look |
| IMU MOD2 | S: MOD2, C47 | On the board | none | guards |
| Audio MOD1, speaker LS1 | S: MOD1, R50, R51, C20, C21, C49 | 11 wire holes | ML `AUX`, `AUZ`, DA `AUDIO_DZ` -> board_tray, chassis, neck_yoke. DA `SPK_C` -> speaker_lid, rear_cover | fits, static |
| Cliff sensors U22-U25 | S: J3, J4, Q4, Q5, R39-R46 | J3, J4 | ML `CLF`, `CLR`, `CLIFF` -> chassis | guards, fits |
| AHT20 MOD4, IR D20 and U31 | S: J5, Q6, R47-R49 | J5 | PH `AHT_DEG`, `LEDY`, `RXZ` -> head_front, head_rear, aht_lid, face_plate | fits, head |
| Head servo SV1 (SG90) | A: SV1, R57; P: U10, F2 | Wire holes | PH `SB`, `HF`, `SEAT_Y`, `EAR`, DA `SERVO_DEG` -> head_rear, ear_spacer, neck_yoke, disc_right | fits, head, assembly |
| Lift servo SV2 (MG90S) | A: SV2, R58; P: U10, F2 | Wire holes | ML `LSB`, DA `HORN` -> chassis, board_tray, perhaps lift_crank | fits, lift |
| Motors M1, M2 | A: U12, C18, C27, C28, C44, C45, R52 | U12, wire holes M1, M2 | DA `FRONT`, `REAR`, ML `MF` -> chassis, wheels, board_tray | fits, static |
| Outline, holes, thickness | none | Edge, H1, H2 | places in 5.2 -> chassis, neck_yoke, board_tray | all |

Off the board, so without a footprint: MOD3, MOD4, U22-U25, DS1, CAM1, D20, U31, LS1, BT1, TR1, TR2, cables W1-W3, P1, P2, F1, MG1-MG4. SW1, SV1, SV2, M1, M2, RT1 and MOD1 are off the board too, but their references are the wire holes on it. J6 = wire holes of the dock.

**Converters.** U9: L1, D6, C6, C7, R11-R13. U10: L2, D7, C11, C12, R14-R16, R17 (enable). U8: L3, C8, C40 (in), C9, C10 (out), C41, R20 (boost), C42, R18, R19, R59, R21-R25 (feedback), JP1. For another chip also edit: its pins in `expected_connections.txt`; reference voltage and divider nets in the loop "Regulator set points" of `verify_schematic.py`; `loops` and the list below it in `reroute/rules.py`; the lists in the `layout_v1` README if you use those scripts; `01` section 8.

**Another LCD.** The shell takes a board of 32.2 x 28.2 at most. The size is typed as numbers in PH: `bought("lcd"`, `bought("lcd_plug"`, `rests`, `rails`, the first two boxes of `windows`, the last cut of `head_rear` and the window (26 x 16) of `face_plate`. Wider: the IR emitter (`LEDY`) is hit first, then the screws `JOIN`. Higher: camera and receiver (`CZ`, `RXZ`) are below, the forehead (0.3 gap, 1.05 wall) is above, so the head must grow (`RB`, `FX`, `HW` in DA, `PLATE` in PH). A trial with 33.4 x 28 gave a collision with the emitter and walls of 0.05 at the screws. Also compare pin order, supply and backlight with J8 and R56. `02_bom.md` already prices a 1.54 inch LCD and expects a wider head, about 4 taller.

The shell symbols give places. The bodies of bought parts are typed in their `bought("name", ...)` call, and cuts beside them often repeat the number: search for the part name too. To add, drop or rename a shell part, also edit `REQUIRED` and `CONNECTS` in CH, its `step(...)` in ML, `connects=[...]` of its wires, and the lists in `LAYOUT.md`.

### 5.2 Board places that the shell uses

Robot X = x + 13, Y = y - 19.5 (x, y as in KiCad). Upper face Z = 34.6, battery face Z = 33.0.

| Feature (board coordinates) | May move or grow by |
|---|---|
| Outline 58 x 39 x 1.6 | Front 1.5, right side 0.2, left side 0.25, rear 0.1. Thickness: slot takes 2.0 at most |
| Screw holes (55.39, 2.52), (55.51, 36.29) | 0.12. A circle of 4.9 stays free on both faces |
| Rear tongues: x 0 to 1.2, y 0.4 to 6.4 and 32.6 to 38.6 | Keep free on both faces |
| J1 USB, centre x 22.65 | 0.3 sideways, 0.25 up |
| J21 camera, x 1.8 to 21.1, mouth y = 39 | 0.8 to the rear, 2 or more to the front. The 75 cable has 3.8 to spare, the limit is 3.0. Moving J21 to the front adds about 1 per mm, to the rear takes 1 per mm |
| J12 battery, x 33.8 to 41.4, y 0.2 to 7.5 | Plug 0.5 to the rear, 2.6 to the front; 2.1 higher |
| J5 head sensors, x 43.3 to 51.3, y = 0 side | Plug 0.57 to the front, 2.15 up |
| J8 LCD, x 31.8 to 35.4, y 23.6 to 33.6, opens up | Plug 0.7 to the front |
| J2 ToF, battery face, x 35.6 to 43.6, y = 0 side | Plug 0.4 to the rear, 1.9 to the front, **0.2 outwards** |
| J4 cliff right, battery face, x 8.4 to 16.4, y = 0 side | Plug 1.6 to the front |
| J3 cliff left, battery face, x 12.4 to 20.4, y = 39 side | Plug 1.6 to the front |
| Wire holes, BOOT, RESET, test pads | Free. Wire ends must follow (limit 1.0). Keep both buttons at x < 41 |
| Antenna, module end x = -6 | 5 of air behind it, no metal and no wire at robot X 0 to 13. The cell has only 0.26 to spare |

**Edit these together, the numbers are typed more than once.** Board position: `board_shape` in `layout.py`, `board=dict(...)` in ML, `BZ0, BZ1` in DA, two places in EX. Outline: `guards` in CH, `fat_board` in EX, tongues in ML. Holes: `posts` and pilot holes in ML, `BS` in PH. Wire holes: `HOLES` in EX and the last point of each `wire(...)` in ML. Sockets: one `plug(...)` box each in ML, plus the wall cut and the wire. The wires of J5, J8 and SV1 and the camera cable of J21 are in PH: `loom(...)`, `flexwire(...)`, `camera_cable()`, `cable_y()`.

### 5.3 Free height over the board

| Robot X | Upper face: first solid | Tallest part now | Battery face: first solid | Tallest now |
|---|---:|---:|---:|---:|
| 13 to 20 (antenna zone, no metal) | 14.4 | 3.2 | 20.7 | 1.6 |
| 20 to 43 | 5.3 | 3.6 | 9.8 | 3.0 |
| 43 to 57 | 8.5 (head at -22 degrees), 5.2 under the bars of `neck_yoke` | 5.9 (J12) | 11.4 | 3.0 |
| 57 to 65.6 | 5.2 | 3.6 | 7.5 | 2.8 |
| 65.6 to 71 | **4.0** | 3.6 | 9.1 | 0.5 |

Measured at head 0 with nominal sizes and without wires. Motor, switch, dock, servo and cliff wires run under the battery face.

### 5.4 Pins and power

- **No GPIO is free.** What could be won back: GPIO36 (strapping pin, not connected), GPIO60 (strapping pin, high at reset), GPIO33 and 34 (USB-JTAG pads), GPIO58 (UART log), GPIO39 (`TOF_LPN`, not needed with one ToF). GPIO59 is already shared by IR_RX and UART0_RX.
- I2C0: camera 0x30. I2C1: ToF 0x29, codec 0x18, AHT20 0x38, IMU 0x68.
- Tree: USB or dock -> VIN5 -> charger U2 and D3 -> VSYS; battery -> Q1 -> VSYS -> SW1 -> VSW. From VSW: U9 -> +5V_L -> U8 -> +3V3; U10 -> F2 -> +5V_S (servos); U12 (motors).

| Limit | Value | Load now |
|---|---|---|
| U9, U10 (MT3608) | 2 A by shop title | U9 feeds only the 3.3 V buck. U10: one stalled servo 0.65 to 0.8 A (assumed) |
| U8 (MP2315) | 3 A | 0.48 A patrol, 0.82 A with firmware rules, 1.22 A everything at once |
| F2 servo fuse | 0.75 A, trips at 1.5 A | one stalled servo |
| SW1 | 2 A | Whole robot, peaks 2.1 A under 0.6 s |
| Battery | No published rating | 2.1 A allowed peak. Load test at 2.5 A is open |

Keep the two separate boosts: a servo stall must not reset the processor. Read the data sheets before you raise any load.

## 6. How to run the tools

Git Bash, from `<repo>`, KiCad closed. `KPY="<KiCad>/bin/python.exe"`, `CLI="<KiCad>/bin/kicad-cli.exe"`. `python` is the normal host Python. Set `OPENBLAS_NUM_THREADS=1`.

### Board

| Job | Command |
|---|---|
| Schematic against documents | `python pcb/tools/verify_schematic.py` (25 of 25 today) |
| Footprints, 3D boxes | `"$KPY" pcb/tools/make_footprints.py` (rewrites all of `Vio.pretty`: look at `git diff`), `python pcb/tools/make_models.py` |
| ERC | `"$CLI" sch erc --severity-all --format json -o <temp>/erc.json pcb/Vio.kicad_sch` (0 errors and 2 known warnings at U12 today) |
| DRC | `"$CLI" pcb drc --schematic-parity --severity-all --format json -o <temp>/drc.json pcb/Vio.kicad_pcb`. Read `violations`, `unconnected_items` **and** `schematic_parity` (5 silkscreen warnings, 0, 0 today) |
| Placement rules, style | `"$KPY" pcb/tools/reroute/rules.py pcb/Vio.kicad_pcb docs/03_component_dimensions.json` (16 pass today). Style: `"$KPY" pcb/tools/check_routing.py pcb/Vio.kicad_pcb` (1014 findings today) |
| STEP for the shell, 2 s | `"$CLI" pcb export step --subst-models --user-origin 0x0mm -f -o pcb/3d/vio_rev_a_main_board.step pcb/Vio.kicad_pcb` |
| PDFs | `"$KPY" pcb/tools/layout_v1/paper.py pcb/Vio.kicad_pcb pcb/print/vio_rev_a_papercheck_1to1.pdf pcb/print/vio_rev_a_assembly.pdf` |

- Every schematic symbol needs the fields `BOM_Line` (= Designator_Group) and `MPN` (= Exact_Part_Name).
- For a trial copy `pcb/` (without `altium/`, `.history/`) and `docs/01*` to `03*` into a temp folder with the same tree. A board under another name needs its `.kicad_pro` and `.kicad_dru` under that name, else DRC uses other limits.
- `reroute/rules.py` holds references, outline and places of the old board. It stops with a `KeyError` when one of its parts is gone. A part without a height in `03` does not fail: it is only listed after "heights unknown". Edit the script and `03` first.
- `verify_schematic.py` holds fixed lists that follow the parts: values, fixed costs, drawn footprints, renamed signals, pull-downs, unfitted parts, test pads, camera order, set points. It reads only the total from `02_bom.md`, so compare that table by eye.

| Way to route | Use when |
|---|---|
| Edit in KiCad: "Update PCB from Schematic", move, route | A few parts, same areas. Keeps everything else |
| `pcb/tools/layout_v1/` ([README](../pcb/tools/layout_v1/README.md)) | Many parts change. Rebuilt the old board exactly; one placement and route takes about 3 minutes. Edit its lists first. Looks like an autorouter. Not yet tried with changed parts |
| `pcb/tools/reroute/` | The clean look of `07`. **Unfinished:** 16 power connections open, about 100 of 242 signals collide |

### Shell

| # | Job | Command | Time |
|---|---|---|---:|
| 1 | Edit numbers | Sections 5.1 and 5.2 | |
| 2 | Build the layout | `python cad/layout/make_layout.py` | 3 to 6 s, 84 s when the camera cable is solved again |
| 3 | Quick look | `python cad/layout/check_layout.py --part guards,static,fits` | under 1 min |
| | One printed part | add `--only chassis`, parts `static,fits,walls` | 11 s |
| 4 | Full check | `python cad/layout/check_layout.py` writes `check_output.txt` | 257 s |
| 5 | Outside view | `python cad/src/render_all.py --model --only iso_front` | 20 s |
| 6 | Build in Fusion | Section 9 | 443 s for all, 31 to 69 s per few parts |
| 7 | Export from Fusion | `export_all.py`, same way | not logged |
| 8 | Check the exports | `python cad/src/verify_exports.py --jobs 4` | 434 s |
| 9 | Trial slice, pictures | `python cad/src/slice_check.py`, `python cad/src/render_all.py --jobs 2` | 2 min, 20 s per view |

For a trial, copy `cad/` (without `export`) and `pcb/3d` into a temp folder with the same tree. `make_layout.py --out` still writes the cache `flex.json` in place. Dry run already made: a cell of 7 instead of 6 thickness moves the walls by itself, but wires, plug room and typed boxes stay, so the check then names 5 collisions.

What to print again follows from the printed parts in 5.1. Nothing, if parts on the board only move inside 5.3 and no socket moves. J2, J3, J4: `chassis`. J5, J12, screw holes: `chassis`, `neck_yoke`. Board more than 1.5 longer: `board_tray`, `chassis`, `neck_yoke`.

## 7. Corrected sizes and outdated statements

The ToF is a **VL53L8CX** module in the BOM (MOD3), in `01`, on socket J2 and in the shell. "VL53L0X" was a mistake in `06` and is corrected. The VL53L5CX is only the backup in `01`.

`03_component_dimensions.json` was corrected on 2026-12-26 with the values below. The full web addresses stand in its `dimension_source` fields. The shell already uses these sizes. **None is measured on a real part.**

| Part | Old | Now | Source |
|---|---|---|---|
| SG90 | 32.2 x 11.8 x 27.0 | 32.3 x 12.2 x 30.7. 27 is only the turret | TowerPro table, dimensioned drawing TA0132 |
| MG90S | 32.2 x 12.2 x 28.5 | 32.1 x 12.4 x 32.5, turret 28.4 | TowerPro table |
| N20 motor | 30.3, encoder board 17.3 x 10.5 | 30.5, encoder board 14.5 x 12, 4.5 out of one flat side | Drawing on the shop page, CGM12-N20VA |
| Cell 603450 | 50 x 34 x 6 | up to 52 x 34.5 x 6 with protection board | Other sellers of the cell; the shop says 50 x 34 x 6 |
| Switch | no lever size | lever 3.9 x 3.9, travel 2.2 | Shop drawing 64655 |

Not proven, so only noted in `03`: LCD board up to 32.2 x 28.2 with a pin header on its back that must go; camera block about 8.4 x 7.7 from a photo (the shell takes 9.0 wide, 8.6 high only with the lens slightly lower). M2 heads are DIN 7985, 4.0 x 1.6. The package texts of SV1 and SV2 in `02_bom.md`, `02_bom.csv` and `03` still show the old sizes.

| Document | No longer true | Now |
|---|---|---|
| `HANDOFF_STEP2_TO_STEP3` sections 2, 6, 7 | Upper face Z 32.6, battery face 31.0, USB centre 34.2, plugs J2 to J4 at 28 to 31 | All +2.0: 34.6, 33.0, 36.2, plugs 29.7 to 33.0 |
| same, section 1 | Board, parts and arrangement locked | The user announced changes |
| same, sections 6 and 7 | BOOT and RESET need a hole; cell under the board; servo beside J8 | Reached with the rear cover off; cell upright behind the head; servo in the head |
| `01` sections 1, 10; `03` `estimated_envelope` | Robot 120 x 65 x 81, height stack, chamber, front bay | L 113.5 / 121.5 / 118.2 (lift low / middle / high), W 69.8, H 84.0; see `LAYOUT.md` |
| `01` section 6 | IR emitter on top of the head | Behind the face plate |
| `01` section 7 | Speaker faces up, 5.9 cm3 | Behind the battery bay, facing back and 22 degrees up, 3.6 cm3 |
| `05` intro, section 10 | Waits for approval to order | Will be partly redone. Do not order it |
| `HANDOFF_STEP1_TO_STEP2` | Board 54 x 39, total 2.203.721 VND | 58 x 39, 2.202.467 VND |
| `LAYOUT.md`, `06` | Slice 162 g; balance 262 g; magnets outside the BOM | 159 g; 261 g; BOM has 4 magnets (MG1-MG4) |

## 8. Open approvals and points

**Needs the user's yes:** the new parts list, then the new layout, then the shell. Besides that:
1. IR emitter behind the face plate instead of on top of the head.
2. Items outside the BOM: screws, 1.0 steel wire, XH 2-pin extension lead with inline plugs, foam, soft tube, double-sided tape, glue. Quantities in `LAYOUT.md`, "Screws to buy". The magnets are in the BOM.

**Measure before printing:** ToF board first (its seat is in the chassis, the longest print), then both servos with horn, motors, cell, LCD, camera. Order in `LAYOUT.md`.

**Before the PCB is ordered** (all open, all apply to the new board too; settings in `05`, section 10)
- 1:1 paper check with the real BMI160 module, one SH1.0 socket, J21 and J12.
- Camera cable with a meter: contacts 2 and 15 must beep together, as described in `05`. If not, J21 may have to be mirrored: stop.
- ESP32-S31 module in hand, stencil yes or no, SnPb 63/37 paste, battery load test at 2.5 A. The JLC coupon ends **2027-01-21**, else about 158.000 VND more.

**For Step 4 later:** the left track is driven by the large front wheel, the right one by the small rear wheel. The right motor must turn **1.333 times** as fast. Encoder counts per mm: 13.9 left, 18.6 right.

## 9. Fusion

- `cad/vio_shell.f3d` in the repository is the current model, Vector style.
- The user's cloud document "Vio shell" (lineage `OU8brurdQMWrOd3ZVOxFlg`) holds the Vector-style shell **only if the user pressed Save on 2026-12-26**. Otherwise it still holds the first shell. Ask, or look at it, before you build into it.
- Rebuild: Fusion and its MCP server must run. The script and the two entry points are in [cad/src/README.md](../cad/src/README.md): `main()` builds into an own new document, `rebuild_user_document()` into "Vio shell". A few parts: `rebuild_user_document(parts=["chassis"], refs=True, even_if_modified=True)`.
- `refs=True` also brings in the new board STEP. `refs=False` leaves the old board in the document.
- Finished when `cad/export/build_log.txt` ends with `== done`. Two `FAILED` chamfers are known (floor edge of the chassis, seam of `head_rear`), they only change the look.

## 10. Traps

- "0 DRC errors" does not cover open connections. They are in `unconnected_items`.
- `kicad-cli` crashes with more than about four DRC runs at once.
- No check sees a mirrored connector. J21 was wrong once and everything passed. Compare pin 1 with the drawing.
- DRC does not see tracks under the metal strips of J2 to J5. `rules.py` does.
- A via gets the net of the pad it touches, so a via under a moved part becomes a short.
- If only ML and DA get a new board position, Fusion moves the board and the check does not. `layout.py` has its own copy.
- A socket that moved only in the STEP file is not reported. Move its `plug(...)` box, wall cut and wire by hand.
- `guards`, `HOLES`, `ANTENNA` and `fat_board` describe the old board. Update them, or a correct new board fails.
- The board in the STEP file is 1.52 thick and its upper parts float 0.09. The real one is 1.6 +-0.16; trust `fat_board` (1.76).
- OpenCASCADE returns nothing for faces that coincide, so "0 overlap" from an own script proves nothing. Overlap or keep apart by 0.1.
- An edit of `datums.py` makes Fusion rebuild every printed part.
- The MCP call times out while Fusion goes on working. Do not start it again, follow `build_log.txt`. The full assembly export can stand still for up to 10 minutes.
- `export_all.py` first deletes all STEP and STL files in `cad/export`. After a broken export restore them with git.
- `rebuild_user_document()` never saves and refuses when the document is closed or changed. Closing without saving brings the old design back.
- `git clean -fdx` would delete `docs/refs/` and `pcb/altium/`. They exist only in the main project folder on this computer, not in worktrees or on GitHub.

## 11. Map of the repository

| Path | Content |
|---|---|
| `docs/00` to `07` | Research, architecture, BOM, sizes, reports of Step 2 and 3, routing rules. `*.old.*` = previous project, never touch. `HANDOFF_*.md` = older handoffs, background detail |
| `docs/refs/` (local) | PCB guides, data sheets and shop drawings, work notes and reviews of Step 3 |
| `pcb/Vio.*`, `pcb/*.kicad_sch` | KiCad project: root sheet and four sheets |
| `pcb/libs/`, `pcb/3d/`, `pcb/print/` | Own footprints and models, board STEP, paper check and assembly PDF |
| `pcb/tools/` | Checks and generators; `layout_v1/` made the present board, `reroute/` is the paused clean router |
| `cad/layout/` | Source of truth for the shell: numbers, layout builder, checks, `LAYOUT.md` (assembly, screws, printing) |
| `cad/src/` | Fusion build, export, verification, slicing, pictures |
| `cad/export/`, `cad/renders/`, `cad/vio_shell.f3d` | Results: 25 parts as STEP and STL, logs, 18 pictures, Fusion model |

## 12. Tools on this computer

KiCad 10 with the Freerouting 2.6.0 plugin, Java 27, Fusion with its MCP server (it answers only while Fusion runs), OrcaSlicer, host Python with build123d, numpy, scipy and Pillow, g++ from MSYS2 ucrt64, Git Bash.
