# usage: VIO_PCB=<checkout>/pcb bash drc3.sh name...    DRC of name.kicad_pcb with the project rules -> name.drc.json. At most 4 at once.
: "${VIO_PCB:?set VIO_PCB to the pcb folder of a checkout}"; H=$(pwd)
for n in "$@"; do ( d=$H/drc_$n; mkdir -p $d; cp -r "$VIO_PCB"/*.kicad_sch "$VIO_PCB"/*lib-table "$VIO_PCB"/libs $d/; cp $n.kicad_pcb $d/Vio.kicad_pcb; cp "$VIO_PCB/Vio.kicad_dru" "$VIO_PCB/Vio.kicad_pro" $d/; cd $d && "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe" pcb drc --schematic-parity --severity-all --format json -o ../$n.drc.json Vio.kicad_pcb >/dev/null 2>&1 ) & done; wait
