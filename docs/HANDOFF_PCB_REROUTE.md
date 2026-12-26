# Handoff: clean re-route of the main PCB (paused on 2026-12-26)

> **Start with [HANDOFF.md](HANDOFF.md).** It holds the current state and lists what is outdated here.

> **Outdated plan.** After this handoff was written, the user announced changes to parts and architecture, so the PCB will be partly redone in a new session. Take the new parts, placement and pin map from there first.
>
> Still useful: `docs/07_pcb_routing_rules.md`, `pcb/tools/check_routing.py`, `open_power.py`, the router and the traps in section 10. Tied to the old placement: all coordinates in `power.py`, the net groups and widths in `export9.py`, the fault list in section 5 and the questions in section 7.

## 1. Where it stands

**The board file has not changed.** `pcb/Vio.kicad_pcb` is still the audited layout of commit `9dd818f` (DRC 0 errors, 0 unconnected, 0 parity). The re-route exists only as scripts, a rule list and preview pictures. There is no new board to look at in KiCad yet, and nothing here is ready to order.

This handoff, the rules and the scripts are in `main`, in the main project folder and on GitHub.

| Part of the job | State |
|---|---|
| Read the four guides, write the rule list | Done: `docs/07_pcb_routing_rules.md` |
| Measure the old board against the rules | Done: 1014 findings, table in section 3 |
| Style checker | Done: `pcb/tools/check_routing.py` |
| Power copper redrawn by hand | Drawn, **but 16 power connections are open, the battery input among them** (section 5) |
| Signal routing | Tool works, result **not legal**: about 100 of 242 connections still collide |
| Ground stitching, silkscreen, renders, STEP, report | Not started |

## 2. What was asked

The user's request of 2026-12-26, in short:

- Re-route the board cleanly from the guides in `docs/refs/`. No raw autorouter look.
- Keep the outline, holes, antenna area, all connectors and all main ICs where they are. Fixed are: USB, CAM, LCD, BAT, HEAD, TOF, CLIFF, MOT, DOCK, BOOT, RST, all pin headers, U1, motor driver, converters, inductors, audio and IMU. Only 0603/0805 resistors and capacitors may move a little, and only if that straightens a bus, shortens a decoupling loop or removes vias.
- Straight pad exits, 0/45/90 degrees, bundled buses, few vias in rows, no via in a pad except thermal vias in exposed pads, power in copper areas (battery, VSYS, 5 V, 3.3 V, motors), short converter loops, solid ground plane.
- References 0.8 x 0.8 mm with 0.15 mm stroke, readable from two directions, on no pad, via or part body. Pin 1 marks and port labels stay crisp.
- Prove it with DRC and parity against `docs/02_bom.csv` and `docs/01_system_architecture.md`. Export renders of all four copper layers, 3D top and bottom with close-ups (U1 and camera bus, MOT R and LIFT, IMU and AUDIO), and the STEP file.
- Report before and after numbers in Vietnamese. **Do not start Step 3 or Step 4 until the user has seen the new renders.**

Standing rules: docs and labels in English, answers in Vietnamese, do not touch `docs/*.old.*`, order nothing, no attribution lines in commits. The GitHub repository is public.

## 3. Done and checked

**Old board against the new rules** (`check_routing.py`, committed board):

| Measure | Old board |
|---|---|
| Vias | 553 (ground 165, +3V3 36, other nets 352) |
| Vias in a row or column with a neighbour | 49 % |
| Track length | 2491 mm, of which 415 mm on In1 |
| Segments / bends | 2439 / 1526 |
| Steps shorter than 0.18 mm | 220 |
| Pad exits off centre / at an angle | 359 / 102 |
| Track segments on an inner layer | 280 |
| All findings | 1014 |

These are the "before" numbers for the final report.

**Power copper** (`power.py`). It strips all old copper and draws 42 power areas, the USB pair, the gate lines of the battery protection and the thermal vias of U1. In1 becomes straight bands: VIN5 at the top, then BAT+, VBUS, +5V_S and VSW, and +5V_L near U8. VIN5 and +5V_S also have vertical branches. A ground area lies under the USB pair. The rest is the +3V3 plane. In2 is ground only. DRC on this stage: 0 errors. Open connections are expected here because no signal is routed, except for those in section 5.

![In1](img/reroute_wip/power_In1.png)

F.Cu and B.Cu of the same stage: `img/reroute_wip/power_F.png`, `img/reroute_wip/power_B.png`.

**Copper resistance of the old board**, as the baseline for step 1 (milliohm): BAT+ to Q1 4.1, BAT- 3.4, VSYS 1.8, VSW to L2 30.7, VSW to U12 24.9, VSW to L1 1.3, 5V_S_BOOST 1.3, +5V_S to SV1 31.7, +5V_S to SV2 21.1, +5V_L 6.2, 3V3_BUCK 1.7, +3V3 to U1 21.4, +3V3 to MOD1 13.3, +3V3 to J5 14.9, VIN5 from D2 to D3 28.2, VIN5 from D1 to D3 26.0, VIN5 from D1 to U2 22.2, VBUS 4.2.

**Reproducible.** The scripts were run again from an empty folder, once by the author and once by an independent reader with only this text. Both runs worked.

## 4. In progress: signal routing

`rt9.cpp` is a new two-layer router with the rules built in: 45 degree steps only, straight pad exits, a bonus for bus lines side by side, a bonus for vias in line. It has no access to the inner layers.

Phase 1 lets nets overlap and makes overlaps more expensive each round. It stops improving after about three rounds and then stays between 80 and 115 colliding connections of 242, with every seed and setting tried (up to 32 rounds). Phase 2 rips up and re-inserts nets, but ran at about one attempt per second. The best run got down to about 30 open connections in two minutes.

The trial picture has 377 vias and 2107 mm of track. **Do not quote these as "after" numbers:** the same trial has more than 300 DRC errors (shorts and crossings).

![Trial, F.Cu](img/reroute_wip/trial_F.png)

Where nets fight most: around U12 and its left pins (x 18 to 24, y 18 to 25), under R39 to R43 (x 14 to 18, y 26 to 31), between U1 and J21 (x 8 to 16, y 28 to 34), and the four motor outputs on B.Cu (x 26 to 31, y 12 to 30).

## 5. Known faults in the work so far

1. **16 power connections are open in the new copper.** The areas have the right shape, but the pad does not join them. This is the list after the trial routing:

   | Net | Open between |
   |---|---|
   | **BAT+** | **J12.1, the battery input, and the In1 area that leads to Q1.3** |
   | VSW | SW1.2 and L1.1; L1.1 and the vias at TP8; the area at U10 and L2.1; TP8 and U12.12 |
   | +5V_S | SV1.2 and its B.Cu area; SV2.2 and its In1 area; SV2.2 and SV1.2; TP10 and its F.Cu area |
   | +5V_L | U8.2 and its area |
   | 3V3_BUCK | L3.2 and TP22 |
   | VIN5 | the area at C5 and the area under C2 (neck between the wire pads of M2) |
   | DOCK_5V | J6.1 and its area |
   | U9_SW, U10_SW | L1.2 and its area; L2.2 and its area |
   | AUD_3V3 | MOD1.8 and its area |

   Likely cause, not proven: many areas end exactly at the pad edge, so the thermal spokes find no copper to land on. Try 0.4 mm of area beyond every pad, or solid pads for the large power pads.
2. **The router does not see these openings.** `export9.py` treats a pad as connected when it lies inside the drawn outline, not when the filled copper touches it. It must use KiCad's connectivity instead.
3. `power.py` itself breaks some rules: four segments of the USB pair are not at 0/45/90 (near (22, 14) and (22.5, 15.5)), and the exits at U14.4, U14.6, U2.8 and U11.1 are not clean. The router cannot repair these.
4. Three VIN5 vias at (33.3, 5.7), (33.3, 6.35) and (33.3, 7.0) overlap pad C38.1 by up to 0.055 mm. Rule 10 forbids this.
5. VIN5 from D1.1 to D3.2 got worse: 36.0 milliohm instead of 26.0, and a local 7.1 A/mm at (33.5, 0.8) instead of 5.2. The band is cut by the BAT+ via at (33.5, 1.4). Move that via or widen the band.
6. `build9.py` still leaves a few odd angles. The trial had 29 style findings.

## 6. Next steps, in order

| # | Step | Done when |
|---|---|---|
| 1 | Close the 16 openings, fix faults 2 to 5 | `open_power.py` prints 0 on the routed board; the solver gives real values for all paths, none worse than the baseline in section 3 without a reason |
| 2 | Make the router fast: walk on a 0.1 mm main grid and keep 0.05 mm only for pad exits | 10 or more attempts per second in phase 2 |
| 3 | Replace the hard re-insert by a chain: place one net, push out what it hits, place those again | 0 open, 0 collisions |
| 4 | If it still stalls: draw I2S, camera and motor outputs by hand first, then let the router do the rest | Same |
| 5 | Ground stitching on a grid, extra vias in line at the converters | Stitching vias in rows, `rules.py` passes |
| 6 | Silkscreen: 0.8 mm text, two reading directions, pin 1 marks, port labels. Start from `silk_old.py`. Write `check_silk.py`, it does not exist yet | No text on pads, vias or bodies; every port label and polarity mark visible |
| 7 | Full check: DRC, parity, `verify_schematic.py` (25/25), `check_routing.py`, resistance solver, two independent reviews | 0 DRC errors, 0 unconnected, 0 parity, 0 style findings or each one explained |
| 8 | Renders of F.Cu, In1, In2, B.Cu; 3D top and bottom with the three close-ups; STEP, both PDFs, `docs/05`, `docs/HANDOFF_STEP2_TO_STEP3.md` (six parts moved) | Files match the new board |
| 9 | Report to the user, then **stop** | The user has seen the renders |

Steps 2 and 3 are designed but no code is written. A new bus pitch of 0.4 mm belongs to step 2. Change rule 8 in `docs/07` (0.35 mm) together with it.

## 7. Questions for the user

1. **C45 moves by 1.12 mm.** That is more than "slightly". It frees the pin of U12 that C45 serves (DRV_VCP). The other five moves are 0.1 to 0.45 mm: C10, C12, C37, R47, R58. Is the C45 move fine?
2. **If two layers are not enough:** may a few slow signals use In1, as the old board did with 415 mm? In2 stays a full ground plane either way. Without an answer the plan is no signal on In1.

## 8. How to run it

Needs KiCad 10, Git Bash, g++ (MSYS2 ucrt64), Python with numpy, scipy and Pillow. Work in a private copy:

```bash
export VIO_PCB=<checkout>/pcb
mkdir work && cp "$VIO_PCB"/tools/reroute/* work/ && cd work
bash pipe.sh                                             # power copper + router input + DRC, about 20 s
g++ -O3 -march=native -std=c++17 -static -o rt9 rt9.cpp
./rt9 in9.txt routes.txt 400 1 > log.txt                 # seconds for phase 2, seed. Phase 1 alone takes 1 to 3 minutes
bash post9.sh routes.txt trial                           # board, DRC, style check, pictures
```

With 0 seconds `rt9` stops after phase 1 and prints every collision with its place. Lines such as `O NIT 7` or `O CV 3.5` at the end of `in9.txt` change the number of rounds or the via cost.

Both shell scripts end with `open_power.py`, which lists open connections on power nets.

Resistance: `irdump.py trial.kicad_pcb out.json` with KiCad's Python, then `irsolve.py out.json` with normal Python. Use the routed board, because the +3V3 vias exist only after routing. A value of 9999 or a huge number means the path is open.

## 9. Files

| Path | Content |
|---|---|
| `docs/07_pcb_routing_rules.md` | 22 rules with source and check |
| `pcb/tools/check_routing.py` | Style checker |
| `pcb/tools/reroute/` | `power.py` (copper by hand), `export9.py`, `rt9.cpp`, `build9.py`, viewers, DRC helpers, `rules.py`, `open_power.py`, resistance solver, `silk_old.py` (silkscreen script of the first layout) |
| `pcb/tools/layout_v1/` | The scripts that placed and routed the committed board from scratch, with a README. Start there when a parts change needs a new placement |
| `docs/img/reroute_wip/` | Five preview pictures. Delete them when the final renders exist |
| `docs/refs/` | Four PDF guides. Only in the main project folder, on purpose not in git: they are other people's documents and the repository is public |

## 10. Traps

- `power.py` needs the committed board as input and removes all tracks, vias and areas in its copy. Never point its output at `pcb/Vio.kicad_pcb` before step 7 is done.
- KiCad rewrites `pcb/Vio.kicad_pro` with its own defaults when it opens the project; that state is committed since 2026-12-26 and changes no rule. Close KiCad before a new board goes in.
- "0 DRC errors" does not cover open connections. They are in a separate list, `unconnected_items`. Fault 1 was missed for a while because of this.
- `docs/refs/` is kept out of git only by `.git/info/exclude` on this computer. Never run `git add -A` or `git add docs` in the main folder, or the PDFs end up in a public repository.
- `kicad-cli` crashes with more than about four DRC runs at once.
