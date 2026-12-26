import sys,math,collections
for f in sys.argv[1:]:
    L=collections.Counter(); I=0; V=collections.Counter()
    for l in open(f):
        t=l.split(); n=t[1].split('/')[-1]
        if t[0]=='S':
            d=math.hypot(float(t[3])-float(t[5]),float(t[4])-float(t[6])); L[n]+=d
            if t[2]=='1' and float(t[7])<.4: I+=d
        else: V[n]+=1
    cam=[L[k] for k in ('CAM_D0','CAM_D1','CAM_D2','CAM_D3','CAM_D4','CAM_D5','CAM_D6','CAM_D7','CAM_HREF','CAM_VSYNC')]
    print(f[-7:-4],'total',round(sum(L.values())),'vias',sum(V.values()),'thin on In1',round(I),'| PCLK',round(L['CAM_PCLK']+L['CAM_PCLK_J'],1),V['CAM_PCLK'],'XCLK',round(L['CAM_XCLK']+L['CAM_XCLK_J'],1),'cam data %.0f..%.0f'%(min(cam),max(cam)),'EN',round(L['EN']),'SCLK',round(L['LCD_SCLK']+L['LCD_SCLK_J']),'VBAT_SENSE',round(L['VBAT_SENSE']),'CLIFF',round(L['CLIFF_LEFT']),round(L['CLIFF_RIGHT']),'MCLK',round(L['I2S_MCLK']))
