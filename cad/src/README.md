# Rebuild the Vio shell

`W` = the repository folder, written with forward slashes. Needs: Fusion running with its MCP server, host Python with build123d, numpy, scipy and Pillow.

| File | Runs in | Does |
|---|---|---|
| `fusion_lib.py` | Fusion | printed parts as native features from `cad/layout/layout.json`, board STEP and bought parts as `ref_*` components |
| `finishing.py` | Fusion | small edge treatment, one entry per part; edges picked by geometry, failures logged as `FAILED` |
| `export_all.py` | Fusion | STEP and STL per part, full assembly STEP, `cad/vio_shell.f3d`, `cad/export/manifest.json` |
| `verify_exports.py` | host | STEP/STL checks, the whole `cad/layout/check_layout.py` on the exported solids, then file sizes and a search for user names and local paths |
| `slice_check.py` | host | trial slice of every STL with OrcaSlicer and printability notes |
| `render_all.py` | host | `cad/renders/*.png` and the contact sheet `sheet.png` |
| `colors.py`, `printbed.py` | both | one colour per part; how a part is turned for printing |

## Steps, in order

1. Layout (only if a number changed): `python W/cad/layout/make_layout.py`, then `python W/cad/layout/check_layout.py` (about 4 minutes, four processes, under 4 GB in all, writes `check_output.txt`). While designing, look at single tables: `--part static,fits,walls --only rear_cover` takes seconds. `python W/cad/layout/render.py` draws sections and the inside, `render_all.py --model` the outside, both without any export.
2. Build. Script of `fusion_mcp_execute` (`featureType: script`):

```python
def run(_context: str):
    g = {"__file__": "W/cad/src/fusion_lib.py"}
    exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
    g["main"]()                        # into our own new, unsaved document
    # g["rebuild_user_document"]()     # into the saved document "Vio shell"
```

   The MCP call may report a timeout; the script keeps running. Follow `cad/export/build_log.txt`; it is finished when the line `== done` is there. Read the log for `FAILED` and `NOT ONE BODY`.

   **How it works.** Fusion gets slower with every item in a timeline: the same tray takes 1.2 s in an empty document and 13 s after 450 items (the old build needed 25 minutes). So each part is built alone in a small scratch document, written to a local `.f3d` and imported with its whole history. It arrives as one component and one timeline group; sketches and features stay editable. Straight extrusions with the same start share a sketch, a group of cutters is one Combine feature. The part files stay in a cache in the temp folder, so an unchanged part comes back in about a second.

   **Documents.** `main()` works in its own document, found by a tag on the root component, and closes only its own unsaved ones. `rebuild_user_document()` finds the saved "Vio shell" by its data file id, deletes everything in it and builds the new design into it. It refuses if that document is not open or has unsaved changes, and it never saves: closing without saving brings the old design back. After a first run the changes are ours: pass `even_if_modified=True`, for example `rebuild_user_document(parts=["head_rear"], refs=False, even_if_modified=True)` to replace one part. Nothing is written to the cloud and no other document is touched.

3. Export, same way with `export_all.py`: `g["main"]()` from our own document, `g["main"](user_document=True)` from the user's one (it is only read).
4. Check, writes `cad/export/verify_log.txt`, exit code 1 on any failure: `python W/cad/src/verify_exports.py --jobs 4`
5. Trial slice (about 2 minutes, OrcaSlicer needed): `python W/cad/src/slice_check.py`
6. Render (about 20 s per view and process, 1 GB each): `python W/cad/src/render_all.py --jobs 2`. Single views: `--only iso_front,sheet`.

`check_layout.py`, `verify_exports.py`, `render.py` and `render_all.py` accept `--layout <copy.json>`, and the Fusion entry points accept `layout=`, to work from a private copy while the layout is being edited. `VIO_EXPORT_DIR` names another folder with exported STEP files.

## Finishing

The large roundings are in the layout itself (`rprism`: true arcs, one fillet feature on the rim before anything is cut). Fusion adds:

| Part | Edges |
|---|---|
| chassis | 0.8 chamfer round the floor (first layer) |
| rear_cover | 0.35 groove on the split to the chassis |
| battery_lid, battery_strip, deck_bar | 0.25..0.3 chamfer on the visible rim |
| head_front, head_rear | fine groove on the split of the head, outer skin only |
| face_plate, discs | 0.3..0.4 chamfer on the outer rim |
| neck_yoke | outer edges of the cheeks r 0.5 |
| wheels | tyre seat chamfer 0.5, rim and hub r 0.4 |
| tracks | side chamfers, tread lugs between grooves (pitch, width and height from `interfaces.track.tread`), all inside the outer radius, along the path round the two unequal wheels |

## Files

- `cad/export/step/<part>.step`, `cad/export/stl/<part>.stl`: the printed parts. The STL files are turned to the print position (`print_down` of each part in `layout.json`) and centred on a 220 x 220 bed.
- `cad/export/step/vio_full_assembly.step` and `cad/vio_shell.f3d`: all printed parts with the board and the bought parts (`ref_*`). Wires, plugs and screws are not in these two files.
- The bought parts are models from shop data. Nothing was tested on real parts.
