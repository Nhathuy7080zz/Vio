# PCB routing rules, Vio Rev A main board

These rules come from the four guides in `docs/refs/` (kept on the local machine, not in git) and from the routing request of 2026-12-26. Each rule has a check, so "looks clean" is measured, not argued.

| Source | Short name |
|---|---|
| David L. Jones, *PCB Design Tutorial* | DLJ |
| Texas Instruments SCAA082A, *High-Speed Layout Guidelines* | SCAA |
| Texas Instruments SZZA009, *PCB Design Guidelines for Reduced EMI* | SZZA |
| Toradex, *Layout Design Guide* | TDX |

Checks: **DRC** is `kicad-cli pcb drc` with `pcb/Vio.kicad_pro` and `pcb/Vio.kicad_dru`. **Style** is `pcb/tools/check_routing.py`. **View** is a look at the layer renders in `docs/img/`. `rules.py` and the resistance solver (`irdump.py`, `irsolve.py`) are in `pcb/tools/reroute/`.

> State on 2026-12-26: the re-route is paused, see `docs/HANDOFF_PCB_REROUTE.md`. The committed board does not meet these rules yet. `check_silk.py` is not written.

## Geometry

| # | Rule | Source | Check |
|---|---|---|---|
| 1 | Tracks run at 0, 45 or 90 degrees only. No curves. | DLJ | Style 1 |
| 2 | No corner sharper than 90 degrees. A 90 degree turn is made of two 45 degree bends. A branch leaves a track at 90 degrees. | DLJ, SCAA, TDX | Style 2 |
| 3 | No stair steps: two bends in a row are at least 0.18 mm apart. | DLJ | Style 3 |
| 4 | A track starts at the centre line of its pad and leaves straight along an axis. On a long pad this is the long axis. | DLJ | Style 4 |
| 5 | Signal tracks lie on a 0.05 mm grid. The only exception is a line that has to meet a pad centre. | DLJ | Router |

## Layers and buses

| # | Rule | Source | Check |
|---|---|---|---|
| 6 | F.Cu runs mostly horizontal, B.Cu mostly vertical. | SCAA | Style statistics |
| 7 | No signal on In1 or In2. In2 is one ground plane without cuts. In1 is the +3V3 plane with power areas in straight bands. | DLJ, SCAA | Style 6 |
| 8 | Bus lines of one group run side by side with 0.35 mm pitch (0.2 mm gap). | SCAA | View |
| 20 | A fast signal on F.Cu does not cross the edge of a power area on In1. If it has to, the crossing is listed in the report. | SCAA, TDX | View of F.Cu over In1 |
| 9 | USB D+ and D- are a pair: 0.23 mm wide, 0.15 mm apart, vias side by side, ground on the next layer all the way. | SCAA, TDX | DRC, view |

## Vias

| # | Rule | Source | Check |
|---|---|---|---|
| 10 | No via inside or touching an SMD pad. Thermal vias in exposed pads are allowed. Under U1 the thermal vias still go between the sub-pads, so that they do not draw solder away. | Request | Style 5 |
| 11 | Vias stand in rows and columns. | Request | Style statistics |
| 12 | Every ground and +3V3 pad has its own via next to it. | SCAA, DLJ | DRC, router |
| 13 | A power path that changes layer has at least one 0.3 mm via per ampere. | TDX | Resistance solver |

## Power

| # | Rule | Source | Check |
|---|---|---|---|
| 14 | Battery, 5 V, 3.3 V and motor supply run in copper areas with straight edges and 45 degree corners, not in tracks. | DLJ, TDX | View |
| 15 | Switch nodes stay on B.Cu, short, and away from the feedback pins. | TDX | `rules.py` |
| 16 | No unconnected copper, and no open connection on a power net. | DLJ | DRC, `open_power.py` |
| 21 | Converter loops are short: diode, inductor and capacitors within 5 mm of the converter pins. | TDX | `rules.py` |
| 22 | A decoupling capacitor sits next to its pin, the smallest value closest, with its own ground via. | SCAA, TDX | View |

## Silkscreen

| # | Rule | Source | Check |
|---|---|---|---|
| 17 | References are 0.8 mm high with a 0.15 mm stroke. They read from the bottom or from the right. | Request | `check_silk.py` |
| 18 | No text on a pad, on a via, on a part body or on another text. | DLJ, request | `check_silk.py`, DRC |
| 19 | Pin 1 and polarity marks and all port labels stay visible next to the part. | DLJ, request | View |
