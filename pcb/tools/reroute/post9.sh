# Step 3. usage: VIO_PCB=<checkout>/pcb bash post9.sh routes.txt name [-v]    router output -> name.kicad_pcb, DRC, style check, name_F.png, name_B.png
: "${VIO_PCB:?}"; K="C:/Program Files/KiCad/10.0/bin/python.exe"; "$K" build9.py pw.kicad_pcb in9.txt $1 $2.kicad_pcb 2>/dev/null
bash drc3.sh $2 & "$K" "$VIO_PCB/tools/check_routing.py" $2.kicad_pcb ${3:-} 2>/dev/null > $2.lint & for l in F B; do "$K" view.py $2.kicad_pcb ${2}_$l.png $l 0 0 58 39 32 2>/dev/null & done; wait
python sd.py $2.drc.json silk_overlap,silk_over_copper,silk_edge_clearance,connection_width | cut -c1-230 | head -25; cat $2.lint
python open_power.py $2.drc.json
