"""List the open connections of the power nets from a DRC report. DRC keeps them apart from its errors. usage: open_power.py name.drc.json"""
import json, re, sys
P = 'BAT+ BAT- VSYS VSW +5V_S 5V_S_BOOST +5V_L 3V3_BUCK VIN5 VBUS DOCK_5V PROT_D U8_SW U9_SW U10_SW +1V2_CAM AUD_3V3'.split(); out = []
for v in json.load(open(sys.argv[1], encoding='utf8'))['unconnected_items']:
    m = re.search(r'\[([^\]]+)\]', v['items'][0]['description']); n = m[1].split('/')[-1] if m else '?'
    if n in P: out.append(f'  {n:10s} ' + '  <->  '.join(re.sub(r' ?\[[^\]]*\]', '', i['description'])[:44] + ' @%.1f,%.1f' % (i['pos']['x'], i['pos']['y']) for i in v['items']))
print(len(out), 'open connections on power nets'); print('\n'.join(sorted(out)))
