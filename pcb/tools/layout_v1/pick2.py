"""Rank candidates by worst via current and worst current density. usage: pick2.py ir.txt..."""
import sys,re
for f in sys.argv[1:]:
    t=open(f).read(); m=re.search(r'sum I2R (\d+)',t)
    if not m: print(f,'no result'); continue
    r=re.findall(r'(\S+?):\S+?>(\S+) ([\d.]+)mR \d+mV via ([\d.]+)A@([\d.]+),([\d.]+)/([\d.]+) dens ([\d.]+)A/mm@([\d.]+),([\d.]+) L(\d)',t)
    v=[f'{e[0]}>{e[1]} {e[3]}A@{e[4]},{e[5]}' for e in r if float(e[3])>(1.0 if e[6]=='0.3' else .7)]; d=[f'{e[0]}>{e[1]} {e[7]}@{e[8]},{e[9]}L{e[10]}' for e in r if float(e[7])>4]
    print(f[-8:-4],m[1]+'mW','| via>1A:',' '.join(v) or 'none','| dens>4A/mm:',' '.join(d) or 'none','| 3V3>U1',[e[2] for e in r if e[1]=='U1.2'][0])
