import json, sys, collections
d = json.load(open(sys.argv[1])); skip = sys.argv[2].split(',') if len(sys.argv) > 2 else []
print(sys.argv[1], collections.Counter((v['severity'], v['type']) for v in d['violations']), 'unconnected', len(d['unconnected_items']), 'parity', len(d.get('schematic_parity', [])))
for v in d['violations']:
    if v['type'] in skip: continue
    print(v['type'], v['description'].split('(')[-1][:60], ' | '.join(f"{i['description'][:75]}@{i['pos']['x']:.2f},{i['pos']['y']:.2f}" for i in v['items']))
