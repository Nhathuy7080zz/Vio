# usage: post.sh farm place route outbase     final + silk + stackup
: "${VIO_PCB:?set VIO_PCB to the pcb folder of a checkout}"; export FARM=$1 EXTRA="${EXTRA:-extra3.json}"
export KICAD="${KICAD:-C:/Program Files/KiCad/10.0}"; KPY="$KICAD/bin/python.exe"; [ -x "$KPY" ] || { echo "KiCad 10 not found: set KICAD to its install folder" >&2; exit 1; }
"$KPY" final.py $2 $3 $4.f.kicad_pcb > $4.log 2>&1 && "$KPY" silk.py $4.f.kicad_pcb $4.kicad_pcb > $4.silk.log 2>&1 && python stack.py $4.kicad_pcb
awk '/pruned|rror/' $4.log; awk '/missing|shown|rror/' $4.silk.log | cut -c1-260
