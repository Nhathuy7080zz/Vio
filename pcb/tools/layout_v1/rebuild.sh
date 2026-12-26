# Rebuild the first layout from the stored placement and routes. Run in a private copy of this folder:
#   VIO_PCB=<checkout>/pcb bash rebuild.sh      -> writes Vio.kicad_pcb here, then runs DRC on it
set -e; : "${VIO_PCB:?set VIO_PCB to the pcb folder of a checkout}"; export EXTRA=extra3.json FARM=farm5.json
export KICAD="${KICAD:-C:/Program Files/KiCad/10.0}"; KPY="$KICAD/bin/python.exe"; [ -x "$KPY" ] || { echo "KiCad 10 not found: set KICAD to its install folder" >&2; exit 1; }
[ "$(cd "$VIO_PCB" && pwd)" != "$(pwd)" ] || { echo "run this in a private copy, not in the pcb folder" >&2; exit 1; }
[ -f vio.net ] || "$KICAD/bin/kicad-cli.exe" sch export netlist --format kicadsexpr -o vio.net "$VIO_PCB/Vio.kicad_sch"
"$KPY" final.py g5.csv fin.out stage1.kicad_pcb > stage1.log 2>&1 || { tail -3 stage1.log; exit 1; }   # footprints, tracks, power copper, extra vias, planes
"$KPY" silk.py stage1.kicad_pcb stage2.kicad_pcb > stage2.log 2>&1 || { tail -3 stage2.log; exit 1; }  # names and references
python stack.py stage2.kicad_pcb                                       # JLC04161H-7628 stackup
"$KPY" attach.py stage2.kicad_pcb Vio.kicad_pcb 2>/dev/null            # 3D models
cp "$VIO_PCB/Vio.kicad_dru" . ; bash drc2.sh Vio.kicad_pcb
