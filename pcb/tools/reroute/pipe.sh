# Step 1. usage: VIO_PCB=<checkout>/pcb bash pipe.sh    committed board -> pw.kicad_pcb (hand-drawn power copper) + in9.txt (router input) + DRC
: "${VIO_PCB:?}"; K="C:/Program Files/KiCad/10.0/bin/python.exe"
[ -f before.kicad_pcb ] || cp "$VIO_PCB/Vio.kicad_pcb" before.kicad_pcb
"$K" power.py before.kicad_pcb pw.kicad_pcb 2>/dev/null; bash drc3.sh pw & "$K" export9.py pw.kicad_pcb in9.txt 2>/dev/null; wait
python sd.py pw.drc.json track_dangling,via_dangling,silk_overlap,silk_over_copper,silk_edge_clearance,connection_width | cut -c1-300 | head -20
python open_power.py pw.drc.json   # before routing this also lists sense and test pads, which the router connects
