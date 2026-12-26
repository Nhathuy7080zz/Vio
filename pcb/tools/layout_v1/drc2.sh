# usage: drc2.sh board...   DRC, at most 4 at once, each board in its own folder d_<name>
: "${VIO_PCB:?set VIO_PCB to the pcb folder of a checkout}"; H=$(pwd); export KICAD="${KICAD:-C:/Program Files/KiCad/10.0}"; KPY="$KICAD/bin/python.exe"; [ -x "$KPY" ] || { echo "KiCad 10 not found: set KICAD to its install folder" >&2; exit 1; }
i=0; for f in "$@"; do i=$((i+1)); [ $((i%4)) -eq 1 ] && wait; n=$(basename $f .kicad_pcb); ( d=$H/drc_$n; rm -rf $d; mkdir $d; cp -r "$VIO_PCB"/*.kicad_sch "$VIO_PCB"/*lib-table "$VIO_PCB"/libs $d/; cp $f $d/Vio.kicad_pcb; cp "$VIO_PCB/Vio.kicad_dru" $d/
 python pro.py "$VIO_PCB/Vio.kicad_pro" $d/Vio.kicad_pro; cd $d && "$KICAD/bin/kicad-cli.exe" pcb drc --schematic-parity --severity-all --format json -o ../$n.drc.json Vio.kicad_pcb >/dev/null 2>&1 ) & done; wait
for f in "$@"; do python showdrc.py $(basename $f .kicad_pcb).drc.json; done
