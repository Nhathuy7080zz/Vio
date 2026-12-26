"""Write the JLC04161H-7628 stackup into a board file. usage: stack.py board.kicad_pcb"""
import sys
f = sys.argv[1]; t = open(f, encoding='utf8').read(); assert '(stackup' not in t and t.count('\n\t(setup\n') == 1
P = '(color "FR4 natural") '
L = [('F.SilkS', '(type "Top Silk Screen") (color "White")'), ('F.Paste', '(type "Top Solder Paste")'), ('F.Mask', '(type "Top Solder Mask") (color "Green") (thickness 0.015)'),
     ('F.Cu', '(type "copper") (thickness 0.035)'), ('dielectric 1', f'(type "prepreg") {P}(thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02)'), ('In1.Cu', '(type "copper") (thickness 0.0152)'),
     ('dielectric 2', f'(type "core") {P}(thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02)'), ('In2.Cu', '(type "copper") (thickness 0.0152)'),
     ('dielectric 3', f'(type "prepreg") {P}(thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02)'), ('B.Cu', '(type "copper") (thickness 0.035)'),
     ('B.Mask', '(type "Bottom Solder Mask") (color "Green") (thickness 0.015)'), ('B.Paste', '(type "Bottom Solder Paste")'), ('B.SilkS', '(type "Bottom Silk Screen") (color "White")')]
s = '\t\t(stackup\n' + ''.join(f'\t\t\t(layer "{n}" {p})\n' for n, p in L) + '\t\t\t(copper_finish "HAL SnPb")\n\t\t\t(dielectric_constraints no)\n\t\t)\n'
open(f, 'w', encoding='utf8', newline='\n').write(t.replace('\n\t(setup\n', '\n\t(setup\n' + s, 1))
