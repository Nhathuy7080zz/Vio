import re,math,sys
t=open(sys.argv[1],encoding='utf8').read(); B={}; S={}
for l in t.splitlines():
    m=re.match(r'^(\S+) \| .*? \| .*? \| (top|bottom) \| [-\d. ]+ \| \S+ \| \[(.*?)\]',l)
    if m: B[m[1]]=[float(v) for v in m[3].split(',')]; S[m[1]]=m[2]
bad=n0=0; K=lambda r:re.sub(r'\d','',r)
for l in set(t.splitlines()):
    m=re.match(r'^([A-Z]+\d+) \| (top|bottom) \| ([-\d.]+) ([-\d.]+) \| \S+ \| in (\S+)',l)
    if m and m[1]==m[5] and m[1] in B:
        x,y=float(m[3]),float(m[4]); D=lambda r:math.hypot(max(0,B[r][0]-x,x-B[r][2]),max(0,B[r][1]-y,y-B[r][3])); o=D(m[1]); L=[(D(r),r) for r in B if r!=m[1] and S[r]==m[2] and K(r)==K(m[1])]; n0+=1
        if L and min(L)[0]<o+.2: bad+=1; print('ambiguous',m[1],round(o,2),min(L))
print('references',n0,'ambiguous',bad)
