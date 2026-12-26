# layout_v1: the tools that made the first board from scratch

These scripts placed the parts, routed the tracks and finished `pcb/Vio.kicad_pcb` in Step 2 (58 x 39 mm, finished 2026-12-25). They read the schematic and the footprints, not the finished board.

**Use them when** parts or connections change so much that a new placement is needed. Then the netlist, the pad geometry, the placement and the routes are made again.

**Do not use them when**

- only a few tracks or parts move: edit the board in KiCad, that is faster;
- you want the clean look of `docs/07_pcb_routing_rules.md`: these scripts give a working board that looks like an autorouter (1014 style findings). `pcb/tools/reroute/` was the start of a cleaner router, it is unfinished (`docs/HANDOFF_PCB_REROUTE.md`).

**Never write into `pcb/` directly.** Work in a private copy. Copy a finished board into `pcb/` only after the checks at the end, with KiCad closed. A rebuild loses every edit made in KiCad.

## Before you start

Needs KiCad 10, Git Bash, Python 3.10 or newer with numpy and scipy, and g++ (MSYS2 ucrt64) for the two C++ programs. Run everything in Git Bash:

```bash
export VIO_PCB=<checkout>/pcb                       # required
export KICAD="C:/Program Files/KiCad/10.0"          # only if KiCad is somewhere else, this is the default
mkdir work && cp "$VIO_PCB"/tools/layout_v1/* "$VIO_PCB"/tools/reroute/{rules,irdump,irsolve}.py work/ && cd work
KPY="$KICAD/bin/python.exe"                         # "kicad-python" below. Plain python is your normal one
```

## Test: rebuild the first board

```bash
bash rebuild.sh                                     # about 1 to 2 minutes, writes Vio.kicad_pcb here and runs DRC
"$KPY" compare.py "$VIO_PCB/Vio.kicad_pcb" Vio.kicad_pcb
```

Expected, tested on 2026-12-26 with commit `cf4b3fa`: DRC 0 errors, 0 open, 0 parity, 5 harmless warnings. The same 173 parts, 568 pads, 553 vias, 2439 tracks and 99 copper areas. The only difference is four "+" marks at C1 to C4, which were added in KiCad afterwards.

This test only works while the schematic is the one of the first board. After a parts change it stops with an error or a DRC full of parity faults. That is correct.

## A new layout after a parts change

First finish the schematic: `python pcb/tools/verify_schematic.py` must pass. Then edit the lists below, then run:

| Step | Command in `work/` | Result |
|---|---|---|
| 1. Netlist | `"$KICAD/bin/kicad-cli.exe" sch export netlist --format kicadsexpr -o vio.net "$VIO_PCB/Vio.kicad_sch"` | `vio.net` |
| 2. Start placement | Copy `g5.csv` to `start.csv`. Delete rows of removed parts, add a row for each new one: `ref,side,x_mm,y_mm,angle_deg`. Side `top` faces the battery. Any position is fine for small parts | `start.csv` |
| 3. Unrouted board | `"$KPY" base.py vio.net start.csv base.kicad_pcb` prints `missing []` when every part has a row and a footprint | `base.kicad_pcb` |
| 4. Pad geometry | `"$KPY" geom.py base.kicad_pcb geom.json` then `"$KPY" geom2.py base.kicad_pcb` | `geom.json`, `geom2.json` |
| 5. Build the programs | `for p in sa rt7; do g++ -O3 -march=native -ffast-math -std=c++17 -static -o $p $p.cpp; done` | `sa.exe`, `rt7.exe` |
| 6. Place | `python prep4.py . start.csv in.txt`, then `./sa in.txt new.csv SEED SECONDS 5 0.2 40 2500`. Try several seeds, 60 s or more. It prints the overlap that is left (`ov`) and the parts that touch | `new.csv` |
| 7. Check distances | `python quality.py new.csv` prints the gap in mm between the critical pads. `*` means opposite sides | |
| 8. Vias at power pads | `EXTRA=extra3.json python farm.py new.csv farm.json` | `farm.json` |
| 9. Router input | `FARM=farm.json EXTRA=extra3.json python mkroute3.py new.csv r.txt` | `r.txt` |
| 10. Route | `./rt7 r.txt r.out 120 0 3 1.5` (seconds, quiet, then the cost of thin signals and of wide power tracks on In1: higher keeps them off that layer). Goal: `conflict_nets 0 failed 0`. It stops by itself after 400 rounds, usually within 1 minute. Not at 0: take another seed | `r.out` |
| 11. Finish | `EXTRA=extra3.json bash post.sh farm.json new.csv r.out name`: power copper, more vias, planes, silkscreen, stackup | `name.kicad_pcb` |
| 12. 3D models | `"$KPY" attach.py name.kicad_pcb final.kicad_pcb` | `final.kicad_pcb` |
| 13. DRC | `bash drc2.sh final.kicad_pcb` prints errors, **open connections** and parity | `final.drc.json` |

`many.sh` runs step 10 with several settings at once.

**Re-route a few nets only.** `./rt7 r.txt r2.out 40 0 3 1.5 r.out VIN5,VBUS` keeps every other route.

**Tested on 2026-12-26 with the first board's parts**, DRC with parity each time:

| Trial | DRC errors | Open |
|---|---:|---:|
| Partial re-route of VIN5 and VBUS | 0 | 0 |
| New route on the old placement | 0 | 1 (+3V3 at R55) |
| New placement seed 1, 60 s, `extra3.json` replaced by `[]`, new route | 0 | 0 |
| The same with seed 2 | 2 | 1 |

So try several seeds and keep the best. One placement and route takes about 3 minutes. These trials prove that the tools run, not that the boards are good: nobody reviewed them, and both new placements break one rule of `rules.py`: a foreign track runs under a metal strip of J2. DRC does not see that, so always run `rules.py` and move such a track in KiCad. **A real parts change has not been tried yet.**

### Lists to edit by hand

The scripts know the first board by its reference and net names. A renamed or removed part stops them with a `KeyError` or `StopIteration`. A new part is placed and routed, but as an ordinary part, until it is in these lists:

| File | What is tied to the old parts |
|---|---|
| `prep4.py` | First line after `refs`: fixed positions of J1, J21, U14, C39. `W`, `H`: pull of each net. `P`: pairs of pads that must be close (decoupling, converter loops). `FIXED` and `region()`: parts that may not move, and the allowed area of each connector. `LBL`, `NAME`: room for printed names. `KO`: areas to keep free (rear tongues, USB pair) |
| `pre.py` | Hand-drawn USB pair from J1 through U14 to U1, and the thermal vias under U1. **Valid only while J1, U14 and U1 stay where they are** |
| `extra3.json` | Hand-drawn switch nodes of U9 and U10 and ground at J21, in board coordinates. **Valid only for the placement in `g5.csv`.** For a new placement start with `[]` |
| `farm.py` | `JOBS`, `SIDE`, `FAR`: vias at each high-current pad |
| `mkroute3.py` | `KMAX`: widest track per net. The metal strips of J2 to J5 |
| `final.py` | `HEAVY`, `LV`: power copper per net. The lists near lines 113 and 212: extra vias per pad |
| `silk.py` | Names of sockets, wire rows and test pads |
| `attach.py` | 3D model of each footprint |
| `pro.py` | Net classes and the JLCPCB limits. DRC uses these values, not those in `pcb/Vio.kicad_pro` |
| `quality.py`, `rules.py` | Pad pairs and placement rules to check |

**Board size.** 58 x 39 mm is written into `base.py`, `farm.py`, `final.py`, `silk.py`, `sa.cpp` (line 23), `rt7.cpp` (`BW`, `BH`), `rules.py`, `layers.py`, `prep4.py` (`region()`) and `paper.py`.

## Checks on a finished board

Run `"$KPY" dump.py board.kicad_pcb dump.txt` first, some checks read it.

| Check | Command |
|---|---|
| DRC, open connections, parity | `bash drc2.sh board.kicad_pcb` |
| Placement rules: heights, antenna, converter loops, connectors, tongues | `"$KPY" rules.py board.kicad_pcb <checkout>/docs/03_component_dimensions.json` |
| Copper resistance and current per via | `"$KPY" irdump.py board.kicad_pcb ir.json`, then `OPENBLAS_NUM_THREADS=1 python irsolve.py ir.json > ir.txt`, `python pick2.py ir.txt` |
| Printed names against nets | `python labels.py dump.txt` |
| Part numbers printed nearer to a neighbour | `python ambig.py dump.txt` |
| Height of every part | Export one STL with parts and one with `--board-only` by `kicad-cli pcb export stl`, then `python heights.py all.stl board.stl dump.txt <checkout>/docs/03_component_dimensions.json` |
| Numbers for the report | `"$KPY" stats.py board.kicad_pcb`, `python sig.py r.out` |
| Pictures of the copper | `"$KPY" layers.py board.kicad_pcb prefix` |
| PDFs for paper check and assembly | `"$KPY" paper.py board.kicad_pcb paper.pdf assembly.pdf` (gives exactly the two files in `pcb/print/`) |

## Stored results of the first board

`g5.csv` is the final placement, `farm5.json` the reserved vias, `extra3.json` the hand-drawn copper, `fin.out` the routes as text (`S net layer x1 y1 x2 y2 width`, `V net x y size`). `fin.out` is router output with one corner moved by 0.1 mm and one VIN5 neck widened.

## Traps

- **"conflict_nets 0" and "0 DRC errors" do not mean finished.** Open connections are a separate number.
- KiCad gives a via the net of a pad it touches. A hand-drawn via under a moved part becomes a short.
- The router checks clearance at grid points only. Diagonal tracks can come 0.006 mm closer. It routes with 0.15 mm, DRC checks 0.14 mm.
- `kicad-cli` crashes with more than about four DRC runs at once. `drc2.sh` starts at most four.
- DRC and ERC cannot see a mirrored connector. Compare pin 1 with the drawing by hand.
- Do not edit a shell script while it runs.
- Do not start any of this from inside `pcb/`.

## Freerouting, the alternative

`"$KPY" dsn.py board.kicad_pcb b.dsn strip` writes the input, `python pro.py "$VIO_PCB/Vio.kicad_pro" b.kicad_pro narrow` the rules. Then:

```bash
java -jar <freerouting.jar> -de b.dsn+b.kicad_pro -do b.ses --gui.enabled=false --usage_and_diagnostic_data.disable_analytics=true --router.autorouter.max_passes=N --router.job_timeout=HH:MM:SS
```

Version 2.6.0 left 19 connections open after 25 minutes on the first placement and drew 89 mm of the 2 A net VSW only 0.15 mm wide. That is why these scripts exist.
