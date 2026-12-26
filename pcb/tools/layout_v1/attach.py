"""Attach the 3D models to a board. usage: kicad-python attach.py in.kicad_pcb out.kicad_pcb"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); L = '${KIPRJMOD}/libs/3d/'; K = '${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/'
M = {'ESP32-S31-WROOM-1': L + 'ESP32-S31-WROOM-1.step', 'USB_C_Receptacle_HRO_TYPE-C-31-M-12': L + 'USB_C_TYPE-C-31-M-12.step', 'XH2.54_1x02_P2.50mm_Horizontal_7.5x7.2mm': L + 'XH2.54_1x02_Horizontal.step', 'FPC_24P_P0.5mm_BottomContact': L + 'FPC_24P_P0.5mm.step',
     'GY-BMI160_18.4x13mm': L + 'GY-BMI160.step', 'L_CD53_5.8x5.2mm': L + 'L_CD53.step', 'SW_Tact_3x4mm_H2.5mm_2P': L + 'SW_Tact_3x4mm.step', 'Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder': L + 'Fuse_1812.step',
     'TP4056_ESOP-8_EP2.41x3.3mm_Hole1.6mm': K + 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm.step', 'DRV8833PWP_HTSSOP-16_Hole1.6mm': K + 'HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm.step'}
n = 0
for f in b.GetFootprints():
    p = M.get(str(f.GetFPID().GetLibItemName()))
    if p: m = pcbnew.FP_3DMODEL(); m.m_Filename = p; f.Models().clear(); f.Models().push_back(m); n += 1
pcbnew.SaveBoard(sys.argv[2], b); print('models attached', n)
