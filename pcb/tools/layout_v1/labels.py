import re,math,sys
t=open(sys.argv[1],encoding='utf8').read(); fp=t.split('FOOTPRINTS')[1].split('SILKSCREEN TEXT')[0]; tx=t.split('SILKSCREEN TEXT')[1].split('VIAS:')[0]
pads=[];ref=None
for l in fp.splitlines()[2:]:
    m=re.match(r'^(\S+) \| .*? \| .*? \| (top|bottom) \|',l)
    if m: ref,side=m[1],m[2]; continue
    m=re.match(r'^   (\S+) \((.*?)\) (.*?) @ ([-\d.]+) ([-\d.]+) \[',l)
    if m: pads.append((ref,m[1],m[3].split('/')[-1],float(m[4]),float(m[5]),side))
MAP={'GND':('GND',),'3V3':('+3V3','AUD_3V3'),'VCC':('+3V3',),'5V':('+5V_S','DOCK_5V'),'SIG':('SERVO_HEAD','SERVO_LIFT'),'M+':('MOTOR_L_P','MOTOR_R_P'),'M-':('MOTOR_L_N','MOTOR_R_N'),'A':('ENC_L_A','ENC_R_A'),'B':('ENC_L_B','ENC_R_B'),'SDA':('I2C1_SDA',),'SCL':('I2C1_SCL',),'MCK':('I2S_MCLK',),'BCK':('I2S_BCLK',),'DI':('I2S_DOUT',),'WS':('I2S_WS',),'DO':('I2S_DIN',),'EN':('AMP_ENABLE',),'+':('BAT+',),'-':('BAT-',),'VIN':('+3V3',),'CS':('+3V3',),'SAO':('GND',)}
TP={'5VL':'+5V_L','3VB':'3V3_BUCK','3V3':'+3V3','GND':'GND','2V8':'+2V8_CAM','1V2':'+1V2_CAM','VSW':'VSW','5VS':'+5V_S','EN':'EN','JD-':'USB_SERIAL_JTAG_D-','JD+':'USB_SERIAL_JTAG_D+','SCL0':'I2C0_SCL','SDA0':'I2C0_SDA'}
bad=n=0
for l in tx.splitlines():
    m=re.match(r'^(.*?) \| (top|bottom) \| ([-\d.]+) ([-\d.]+) \| \S+ \| (?:in (\S+)|board text)',l)
    if not m: continue
    x,y=float(m[3]),float(m[4])
    if m[5] and m[1] in MAP and m[1]!=m[5]:
        q=min((p for p in pads if p[0]==m[5]),key=lambda p:min(abs(p[3]-x)+.01*abs(p[4]-y),abs(p[4]-y)+.01*abs(p[3]-x))+.001*math.hypot(p[3]-x,p[4]-y) if m[5]!='MOD2' else math.hypot((p[3]-x)*4,p[4]-y)); ok=q[2] in MAP[m[1]]
    elif not m[5] and m[1] in TP: q=min((p for p in pads if p[0].startswith('TP') and p[5]==m[2]),key=lambda p:math.hypot(p[3]-x,p[4]-y)); ok=q[2]==TP[m[1]]
    elif not m[5] and m[1] in '+-': q=min((p for p in pads if p[0]=='J12'),key=lambda p:math.hypot(p[3]-x,p[4]-y)); ok=q[2] in MAP[m[1]]
    else: continue
    n+=1; bad+=not ok
    if not ok: print('MISMATCH',l,q)
print('labels checked',n,'wrong',bad)
