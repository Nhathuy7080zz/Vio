"""Write design rules and net classes into a kicad_pro. usage: pro.py in.kicad_pro out.kicad_pro"""
import json, sys
d = json.load(open(sys.argv[1], encoding='utf8'))
r = dict(min_clearance=0.14, min_connection=0.15, min_copper_edge_clearance=0.3, min_groove_width=0.0, min_hole_clearance=0.2, min_hole_to_hole=0.25, min_microvia_diameter=0.2, min_microvia_drill=0.1, min_resolved_spokes=1,
         min_silk_clearance=0.0, min_text_height=0.8, min_text_thickness=0.12, min_through_hole_diameter=0.2, min_track_width=0.15, min_via_annular_width=0.125, min_via_diameter=0.45, solder_mask_to_copper_clearance=0.0, use_height_for_length_calcs=True)
d['board'] = {'design_settings': {'rules': r, 'defaults': {}, 'track_widths': [0.0, 0.15, 0.25, 0.4, 0.6, 0.8, 1.2], 'via_dimensions': [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 0.45, 'drill': 0.2}, {'diameter': 0.6, 'drill': 0.3}],
  'diff_pair_dimensions': [{'gap': 0.0, 'via_gap': 0.0, 'width': 0.0}, {'gap': 0.15, 'via_gap': 0.25, 'width': 0.23}]}}
FR = len(sys.argv) > 3   # narrower classes for Freerouting, which cannot neck down a 1.2 mm track
def c(name, w, cl, via, dr, pr, **k):
    q = dict(name=name, clearance=cl, track_width=w, via_diameter=via, via_drill=dr, microvia_diameter=0.3, microvia_drill=0.1, diff_pair_width=0.2, diff_pair_gap=0.15, diff_pair_via_gap=0.25, bus_width=12, wire_width=6, line_style=0, pcb_color='rgba(0, 0, 0, 0.000)', schematic_color='rgba(0, 0, 0, 0.000)', priority=pr, tuning_profile='')
    q.update(k); return q
BATT = ('BAT+', 'BAT-', 'VSYS', 'VSW', '*PROT_D'); POWER = ('VIN5', 'VBUS', '+5V_S', '+5V_L', '*3V3_BUCK', '*5V_S_BOOST', '*DOCK_5V', '*U8_SW', '*U9_SW', '*U10_SW'); MOTOR = ('*MOTOR_?_P', '*MOTOR_?_N', '+1V2_CAM', '*AUD_3V3')
d['net_settings'] = {'meta': {'version': 5}, 'classes': [c('Default', 0.15, 0.14, 0.45, 0.2, 2147483647), c('Battery', 0.8 if FR else 1.2, 0.14, 0.6, 0.3, 0), c('Power', 0.6 if FR else 0.8, 0.14, 0.6, 0.3, 1), c('Motor', 0.4, 0.14, 0.45, 0.2, 2), c('USB', 0.23, 0.14, 0.45, 0.2, 3, diff_pair_width=0.23)],
  'net_colors': None, 'netclass_assignments': None, 'netclass_patterns': [{'netclass': k, 'pattern': p} for k, v in (('Battery', BATT), ('Power', POWER), ('Motor', MOTOR), ('USB', ('*/USB_D+', '*/USB_D-'))) for p in v]}
json.dump(d, open(sys.argv[2], 'w', encoding='utf8', newline='\n'), indent=2)
