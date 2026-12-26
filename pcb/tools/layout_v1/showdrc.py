import json,collections,sys
d=json.load(open(sys.argv[1],encoding='utf8')); C=lambda s: dict(collections.Counter(v['type'] for v in d['violations'] if (v['severity']=='error')==s))
print(sys.argv[1],'| errors',C(True),'| open',len(d['unconnected_items']),'| parity',len(d['schematic_parity']),'| warnings',C(False))
N=int(sys.argv[2]) if len(sys.argv)>2 else 3
for v in [v for v in d['violations'] if v['severity']=='error'][:N]: print('  ',v['type'],v['description'][-60:],[(i['description'][:55],i['pos']['x'],i['pos']['y']) for i in v['items']][:2])
for v in d['unconnected_items'][:N]: print('   open',[(i['description'][:60],i['pos']['x'],i['pos']['y']) for i in v['items']][:2])
