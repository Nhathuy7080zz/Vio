# Rebuild the Vio shell

`W` = the repository folder, written with forward slashes. Needs: Fusion running with its MCP server, host Python with build123d, numpy and Pillow.

| File | Runs in | Does |
|---|---|---|
| `fusion_lib.py` | Fusion | document "Vio shell", printed parts as native features from `cad/layout/layout.json`, board STEP and bought parts as `ref_*` components |
| `finishing.py` | Fusion | one finishing entry per part; edges picked by geometry, failures logged as `FAILED` |
| `export_all.py` | Fusion | STEP and STL per part, full assembly STEP, `cad/vio_shell.f3d`, `cad/export/manifest.json` |
| `verify_exports.py` | host | STEP/STL checks, then `cad/layout/check_layout.py` on the exported solids |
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

   It takes about 10 to 15 minutes and the MCP call reports a timeout long before that. The script keeps running; follow `cad/export/build_log.txt`. It is finished when the line `board reference at ...` is there and a small read-only script answers again. Read the log for `FAILED` and `NOT ONE BODY`.

   A full build closes the earlier "Vio shell" document without saving (it holds nothing that is not rebuilt) and starts a new one. Other documents are not touched. To rebuild single parts in the open document: `g["main"](parts=["head_rear"], refs=False)` (slow once the timeline is long).

3. Export, same way:

```python
def run(_context: str):
    g = {"__file__": "W/cad/src/export_all.py"}
    exec(compile(open(g["__file__"]).read(), g["__file__"], "exec"), g)
    g["main"]()
```

4. Check (about 5 minutes on 6 processes), writes `cad/export/verify_log.txt`, exit code 1 on any failure:
   `python W/cad/src/verify_exports.py --jobs 6`
5. Render (about 9 minutes one at a time; each extra process needs about 600 MB):
   `python W/cad/src/render_all.py --jobs 1`
   Single views: `--only iso_front,front`.

All three Python steps accept `--layout <copy.json>`, and the Fusion entry points accept `layout=`, to work from a private copy while the layout is being edited. Set `OPENBLAS_NUM_THREADS=1` when other checks run at the same time.

## Finishing

| Part | Treatment |
|---|---|
| chassis | 45 degree chamfer round the floor and under the shoulders, rounded front and rear face |
| rear_cover | rounded back edge and shoulder tops, 0.4 seam chamfer |
| head_front, head_rear | rounded face rim and back of the head, 0.4 split seam |
| face_plate, ear caps | small chamfer |
| chassis | also fills the rear floor corner to 1.2 wall when the layout leaves less |
| lift_fork | rounded arm edges |
| wheels | hub ring recess, tyre seat chamfer |
| tracks | side chamfers, transverse tread grooves 0.8 deep (inside the tread radius) |
