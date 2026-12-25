# Rebuild the Vio shell

`W` = the repository folder, written with forward slashes. Needs: Fusion running with its MCP server, host Python with build123d, numpy and Pillow.

| File | Runs in | Does |
|---|---|---|
| `fusion_lib.py` | Fusion | document "Vio shell", printed parts as native features from `cad/layout/layout.json`, board STEP and bought parts as `ref_*` components |
| `finishing.py` | Fusion | one finishing entry per part; edges picked by geometry, failures logged as `FAILED` |
| `export_all.py` | Fusion | STEP and STL per part, full assembly STEP, `cad/vio_shell.f3d`, `cad/export/manifest.json` |
| `verify_exports.py` | host | STEP/STL checks, `cad/layout/check_layout.py` on the exported solids, then file sizes and a search for user names and local paths |
| `slice_check.py` | host | trial slice of every STL with OrcaSlicer and printability notes |
| `render_all.py` | host | `cad/renders/*.png` |

## Steps, in order

1. Layout (only if a number changed):
   `python W/cad/layout/make_layout.py`
2. Build, as the script of `fusion_mcp_execute` (`featureType: script`):

```python
def run(_context: str):
    g = {"__file__": "W/cad/src/fusion_lib.py"}
    exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
    g["main"]()
```

   It takes about 25 minutes and the MCP call reports a timeout long before that. The script keeps running; follow `cad/export/build_log.txt`. It is finished when the line `== done` is there. Read the log for `FAILED` and `NOT ONE BODY`.

   A full build works in its own new document, found by a tag on the root component. It closes the unsaved document of the build before (it holds nothing that is not rebuilt). A tagged document that somebody has **saved** belongs to that person: it is neither changed nor closed. Other documents are not touched, and nothing is saved to the cloud. To rebuild single parts in the open document: `g["main"](parts=["head_rear"], refs=False)` (slow in the full document: the rear cover alone takes 12 to 15 minutes, all parts in a new document about 25).

3. Export, same way:

```python
def run(_context: str):
    g = {"__file__": "W/cad/src/export_all.py"}
    exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
    g["main"]()
```

4. Check (7 to 10 minutes on 6 processes; needs about 6 GB free), writes `cad/export/verify_log.txt`, exit code 1 on any failure:
   `python W/cad/src/verify_exports.py --jobs 6`
5. Trial slice (about 2 minutes, OrcaSlicer needed):
   `python W/cad/src/slice_check.py`
6. Render (about 9 minutes one at a time; each extra process needs about 600 MB):
   `python W/cad/src/render_all.py --jobs 1`
   Single views: `--only iso_front,front`. Wires, the camera cable, the pushrod and the screws are drawn too; the exploded view leaves them out.

`verify_exports.py` and `render_all.py` accept `--layout <copy.json>`, and the Fusion entry points accept `layout=`, to work from a private copy while the layout is being edited. Set `OPENBLAS_NUM_THREADS=1` when other checks run at the same time.

## Finishing

The outer shape is rounded first, while the hull is still a plain solid; after that the cavity, tunnel and windows are cut. Edge treatments that need the finished part come last.

| Part | Hull | After the cuts |
|---|---|---|
| chassis | | 45 degree chamfer round the floor, rounded front rim |
| rear_cover | r4 on the rear corners of the deck and the fenders | 0.4 groove on the split to the chassis (the only edge there; nothing is rounded at the seam), lead-in of the rear lips, 0.4 chamfer on the neck wall tops |
| head_front | r3 on the corners of the forehead | r1.8 face rim, 0.4 split seam |
| head_rear | r3.8 round the back | 0.4 split seam, outer outline only |
| servo_hood, j12_door, face_plate, ear caps | | small chamfer |
| lift_fork | | rounded arm edges |
| wheels | | hub ring recess, tyre seat chamfer |
| tracks | | side chamfers, transverse tread grooves 0.8 deep (inside the tread radius) |

## Files

- `cad/export/step/<part>.step`, `cad/export/stl/<part>.stl`: 22 printed parts. The STL files are turned to the print position and centred on a 220 x 220 bed; `manifest.json` lists the face that lies on the bed.
- `cad/export/step/vio_full_assembly.step` and `cad/vio_shell.f3d`: all printed parts with the board and the bought parts (`ref_*`). Wires, plugs and screws are not in these two files.
- The bought parts are models from shop data. Nothing was tested on real parts.
