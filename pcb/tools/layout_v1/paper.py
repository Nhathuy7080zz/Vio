"""1:1 paper check and 3:1 assembly drawing as vector PDF. usage: kicad-python paper.py board paper.pdf assembly.pdf"""
import sys, zlib, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; K = 72 / 25.4
WID = {c: .556 for c in 'abcdeghknopqu0123456789'}; WID.update({c: .278 for c in ' .,:;/!ijlt|I[]()'}); WID.update({c: .667 for c in 'ABEKPSVXY&'}); WID.update({c: .722 for c in 'CDHNRUw'}); WID.update({'f': .278, 'r': .333, '-': .333, 'm': .833, 'M': .833, 'W': .944, 'G': .778, 'O': .778, 'Q': .778, 'J': .5, 'F': .611, 'T': .611, 'Z': .611, 's': .5, 'v': .5, 'x': .5, 'y': .5, 'z': .5, 'L': .556, '+': .584, '=': .584, '(': .333, ')': .333, '%': .889})
class PDF:
    def __init__(s): s.pages = []
    def page(s, w, h): s.w, s.h, s.o = w, h, []; s.pages.append(s)if False else None; s.cur = [w, h, s.o]; s.pages.append(s.cur)
    def xy(s, x, y): return f'{x*K:.3f} {(s.h-y)*K:.3f}'
    def poly(s, rings, fill=None, stroke=None, lw=.1):
        if fill: s.o.append('%.2f %.2f %.2f rg' % fill)
        if stroke: s.o.append('%.2f %.2f %.2f RG %.3f w' % (*stroke, lw * K))
        for r in rings: s.o.append(' '.join(s.xy(*p) + (' m' if i == 0 else ' l') for i, p in enumerate(r)) + ' h')
        s.o.append('B*' if fill and stroke else 'f*' if fill else 'S')
    def line(s, x1, y1, x2, y2, lw=.15, c=(0, 0, 0)): s.o.append('%.2f %.2f %.2f RG %.3f w %s m %s l S' % (*c, lw * K, s.xy(x1, y1), s.xy(x2, y2)))
    def text(s, x, y, t, size=3, c=(0, 0, 0), align=0, rot=0, bold=False):
        w = sum(WID.get(q, .6) for q in t) * size * (1.06 if bold else 1); a = math.radians(rot); dx, dy = -align * w / 2 * math.cos(a) - size * .36 * math.sin(a) * (align == 1), align * w / 2 * math.sin(a) + size * .36 * math.cos(a) * (align == 1)
        q = t.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)'); s.o.append('%.2f %.2f %.2f rg BT /F%d %.3f Tf %.4f %.4f %.4f %.4f %.3f %.3f Tm (%s) Tj ET' % (*c, 2 if bold else 1, size * K, math.cos(a), math.sin(a), -math.sin(a), math.cos(a), (x + dx) * K, (s.h - y - dy) * K, q))
    def save(s, f):
        ob = ['<</Type/Catalog/Pages 2 0 R/ViewerPreferences<</PrintScaling/None>>>>', '', '<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>', '<</Type/Font/Subtype/Type1/BaseFont/Helvetica-Bold>>']; kid = []
        for w, h, o in s.pages:
            d = zlib.compress('\n'.join(o).encode('latin1')); ob.append(b'<</Length %d/Filter/FlateDecode>>stream\n' % len(d) + d + b'\nendstream'); ob.append('<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.3f %.3f]/Contents %d 0 R/Resources<</Font<</F1 3 0 R/F2 4 0 R>>>>>>' % (w * K, h * K, len(ob))); kid.append(f'{len(ob)} 0 R')
        ob[1] = '<</Type/Pages/Kids[%s]/Count %d>>' % (' '.join(kid), len(kid)); r = b'%PDF-1.4\n'; off = []
        for i, q in enumerate(ob): off.append(len(r)); r += b'%d 0 obj' % (i + 1) + (q if isinstance(q, bytes) else q.encode('latin1')) + b'endobj\n'
        x = len(r); r += b'xref\n0 %d\n0000000000 65535 f \n' % (len(ob) + 1) + b''.join(b'%010d 00000 n \n' % q for q in off) + b'trailer<</Size %d/Root 1 0 R>>startxref\n%d\n%%%%EOF' % (len(ob) + 1, x); open(f, 'wb').write(r)
def rings(P, T): return [[T(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())] for i in range(P.OutlineCount()) for o in [P.Outline(i)] + [P.Hole(i, h) for h in range(P.HoleCount(i))]]
def shape(it, lay):
    P = pcbnew.SHAPE_POLY_SET()
    if it.GetClass() in ('PCB_TEXT', 'PCB_FIELD'): it.TransformTextToPolySet(P, 0, 5000, pcbnew.ERROR_INSIDE)
    else: it.TransformShapeToPolygon(P, lay, 0, 5000, pcbnew.ERROR_INSIDE)
    return P
circ = lambda x, y, r: [(x + r * math.cos(a * math.pi / 24), y + r * math.sin(a * math.pi / 24)) for a in range(48)]
def side(pdf, s, X, Y, Z, detail, focus=()):
    """draw one side, seen from that side; X, Y = page position of the board corner"""
    cu, fab, silk = (pcbnew.F_Cu, pcbnew.F_Fab, pcbnew.F_SilkS) if s == 'T' else (pcbnew.B_Cu, pcbnew.B_Fab, pcbnew.B_SilkS); T = (lambda x, y: (X + x * Z, Y + y * Z)) if s == 'T' else (lambda x, y: (X + (58 - x) * Z, Y + y * Z))
    pdf.poly([[T(0, 0), T(58, 0), T(58, 39), T(0, 39)]], stroke=(0, 0, 0), lw=.2)
    for f in b.GetFootprints():
        on = (s == 'B') == f.IsFlipped(); hot = f.GetReference() in focus
        for p in f.Pads():
            if p.IsOnLayer(cu) or p.HasHole():
                if p.IsOnLayer(cu): pdf.poly(rings(shape(p, cu), T), fill=((.75, .45, .2) if hot else (.8, .8, .8) if on or not detail else (.93, .93, .93)))
                if p.HasHole():
                    d = p.GetDrillSize(); q = p.GetPosition(); x, y = mm(q.x), mm(q.y); w, h = mm(d.x) / 2, mm(d.y) / 2
                    if round(f.GetOrientationDegrees()) % 180: w, h = h, w
                    r = min(w, h); pts = [(x + (w - r) * (1 if c[0] >= x else -1) + c[0] - x, y + (h - r) * (1 if c[1] >= y else -1) + c[1] - y) for c in circ(x, y, r)]; pdf.poly([[T(*c) for c in pts]], fill=(1, 1, 1), stroke=(.4, .4, .4), lw=.05)
        if not on: continue
        for g in f.GraphicalItems():
            if g.GetLayer() == fab and g.GetClass() != 'PCB_TEXT': pdf.poly(rings(shape(g, fab), T), fill=((.8, 0, 0) if hot else (.35, .35, .35)))
        q = f.GetCourtyard(pcbnew.F_CrtYd if s == 'T' else pcbnew.B_CrtYd).BBox(); cx, cy = T((mm(q.GetLeft()) + mm(q.GetRight())) / 2, (mm(q.GetTop()) + mm(q.GetBottom())) / 2); w, h = mm(q.GetWidth()) * Z, mm(q.GetHeight()) * Z; r = f.GetReference()
        if detail:
            v = f.GetValue().split(' ')[0]; v = 'DNP' if f.IsDNP() else v.split(' ')[0] + '*' if r in ('R51', 'R56') else '' if r[0] not in 'RCDLUQF' else v; n = max(len(r), len(v)); vert = h > 1.3 * w; a, c = (h, w) if vert else (w, h); z = max(.9, min(2.4, a / (n * .62), c / (2.3 if v else 1.2))); o = z * .55 if v else 0
            pdf.text(cx - (o if vert else 0), cy - (0 if vert else o), r, z, (0, 0, .7), 1, 90 if vert else 0, True)
            if v: pdf.text(cx + (o if vert else 0), cy + (0 if vert else o), v, z * .85, (0, 0, 0), 1, 90 if vert else 0)
    if not detail:
        for g in [g for f in b.GetFootprints() if (s == 'B') == f.IsFlipped() for g in list(f.GraphicalItems()) + ([f.Reference()] if f.Reference().IsVisible() else [])] + list(b.GetDrawings()):
            if g.GetLayer() == silk: pdf.poly(rings(shape(g, silk), T), fill=(0, 0, .6))
def ruler(pdf, x, y, n=50):
    pdf.line(x, y, x + n, y, .2); pdf.line(x, y, x, y + n, .2)
    for i in range(n + 1): l = 4 if i % 10 == 0 else 2.6 if i % 5 == 0 else 1.6; pdf.line(x + i, y, x + i, y - l, .1); pdf.line(x, y + i, x - l, y + i, .1)
    for i in range(0, n + 1, 10): pdf.text(x + i, y - 6, str(i), 2.6, align=1); pdf.text(x - 7, y + i, str(i), 2.6, align=1)
A = PDF(); A.page(210, 297)
A.text(15, 16, 'Vio Rev A, 1:1 paper check', 6, bold=True); A.text(15, 23, 'Print at 100 % ("actual size"), not "fit to page". Both rulers must measure 50.0 mm before you trust the rest.', 3.1)
ruler(A, 25, 38); A.text(80, 46, 'Lay these real parts on the red outlines:', 3.4, bold=True)
for i, t in enumerate(('MOD2  BMI160 module: 7-hole and 5-hole rows both line up, chip side visible,', '          SAO at the square pad.', 'J2  one SH1.0 6-pin socket: 6 pins and both tabs on their pads.', 'J21  24-pin camera socket: pins and both side tabs on their pads.', 'J12  XH2.54 battery socket: both pins in the holes, + on the pad marked +.')): A.text(80, 52 + 5 * i, t, 3.1)
A.text(25, 100, 'Side facing the battery (KiCad: top, F.Cu)', 3.6, bold=True); side(A, 'T', 25, 104, 1, False, ('MOD2', 'J2')); A.text(90, 112, 'red = part to check on this side', 3.1); A.text(90, 117, 'MOD2 and J2 are here', 3.1)
A.text(25, 158, 'Side facing up (KiCad: bottom, B.Cu), as you see it with the board turned over', 3.6, bold=True); side(A, 'B', 25, 162, 1, False, ('J21', 'J12')); A.text(90, 170, 'J21 and J12 are here', 3.1); A.text(90, 175, 'Camera cable: contacts towards the board, pin 1 end marked 1', 3.1)
A.text(15, 216, 'Any part off by more than 0.2 mm: do not order, note which part and by how much.', 3.1); A.save(sys.argv[2])
Bp = PDF()
for s, t in (('T', 'side facing the battery (KiCad: top)'), ('B', 'side facing up, with the ESP32-S31 (KiCad: bottom), seen with the board turned over')):
    Bp.page(297, 210); Bp.text(15, 14, f'Vio Rev A assembly, {t}', 5, bold=True); Bp.text(15, 20, 'Scale 3.7:1. Blue = reference, black = value, DNP = leave empty. Diodes: the bar of the symbol is the cathode band. ', 2.8); Bp.text(15, 24.5, 'Chips and sockets: cut corner or triangle = pin 1. Wire holes: the square pad is pin 1. * = R51, R56: measure the pull-ups of the bought audio and LCD modules first.', 2.8); Bp.text(15, 29, '100 uF tantalum capacitors C1 to C4: the stripe on the part is PLUS (the opposite of aluminium capacitors). Put it at the + printed on the board. Reversed, they can burn.', 2.8, (.8, 0, 0), bold=True); side(Bp, s, 40, 34, 3.7, True)
    tp = sorted((f for f in b.GetFootprints() if f.GetReference().startswith('TP') and f.IsFlipped() == (s == 'B')), key=lambda f: int(f.GetReference()[2:]))
    for i, f in enumerate(tp): Bp.text(40 + 44 * (i % 5), 185 + 5 * (i // 5), f.GetReference() + '  ' + f.GetValue().replace('USB_SERIAL_JTAG_', 'JTAG '), 2.8)
Bp.save(sys.argv[3])
