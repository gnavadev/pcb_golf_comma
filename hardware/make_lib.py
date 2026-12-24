"""lib/source.pretty (KiCad / LCSC originals) -> lib/frontfold.pretty (as used: centre-pad size, 0.1 mm courtyard, no silkscreen, local 3D models)."""

import pcbnew, json, os, glob, re

H = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(H + '/main/board.json'))
mm = pcbnew.FromMM
V2 = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
io = pcbnew.PCB_IO_KICAD_SEXPR()
for f in glob.glob(H + '/lib/frontfold.pretty/*.kicad_mod'):
    os.remove(f)
M = {
    'L_Cenker_CKCS201610': 'L_2016_1.0mm',
    'R_0402_Bridge': 'R_0402_1005Metric',
    'C_0402_Bridge': 'C_0402_1005Metric',
    'microSD_HC_Molex_104031-0811': 'SIM-SMD_8P-1040310811',
    'OSC-SMD_4P-L2.0-W1.6-BL_SIT1602BI': 'OSC-SMD_4P-L2.0-W1.6-H0.8-BL_SIT1602BI',
    'UDFN2020-6_L2.0-W2.0-P0.65-BL-EP': 'UDFN2020-6_L2.0-W2.0-H0.6-P0.65-BL-EP',
    'UFQFPN-48_L7.0-W7.0-P0.50-BL-EP5.6': 'UFQFPN-48_L7.0-W7.0-H0.6-P0.50',
    'Texas_RTE_WQFN-16-1EP_3x3mm_P0.5mm_EP1.2x0.8mm': 'WQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm',
    'Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm': 'WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm',
}
done = {}
KEEPALIVE = []
for p in J['parts']:
    n = p['fp']
    if n in done:
        continue
    f = pcbnew.FootprintLoad(H + '/lib/source.pretty', n)
    want = list(p['pads'])
    PL = list(f.Pads())
    GL = list(f.GraphicalItems())
    gone = []
    for d in PL:
        q = d.GetFPRelativePosition()
        x, y = pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
        m = [w for w in want if w[0] == d.GetNumber()]
        if not m:
            gone.append(d)
            continue
        if d.GetShape() == pcbnew.PAD_SHAPE_CUSTOM:
            [want.remove(w) for w in m]
            continue
        w = min(m, key=lambda w: (w[1] - x) ** 2 + (w[2] - y) ** 2)
        want.remove(w)
        t = round(d.GetFPRelativeOrientation().AsDegrees()) % 180 != 0
        sx, sy = (w[4], w[3]) if t else (w[3], w[4])
        if (
            abs(w[1] - x) + abs(w[2] - y) > 0.01
            or abs(sx - pcbnew.ToMM(d.GetSizeX())) + abs(sy - pcbnew.ToMM(d.GetSizeY())) > 0.01
        ):
            d.SetSize(V2(sx, sy))
            d.SetFPRelativePosition(V2(w[1], w[2]))
    fab = []
    for g in GL:
        l = g.GetLayer()
        if l == pcbnew.F_Fab and g.GetClass() == 'PCB_SHAPE':
            fab.append(g.GetBoundingBox())
        elif l != pcbnew.F_Fab:
            gone.append(g)
    bb = [d.GetBoundingBox() for d in PL if d not in gone] + fab
    x0 = min(q.GetLeft() for q in bb)
    x1 = max(q.GetRight() for q in bb)
    y0 = min(q.GetTop() for q in bb)
    y1 = max(q.GetBottom() for q in bb)
    s = pcbnew.PCB_SHAPE(f)
    s.SetShape(pcbnew.SHAPE_T_RECTANGLE)
    g = mm(0.1)
    s.SetStart(pcbnew.VECTOR2I(x0 - g, y0 - g))
    s.SetEnd(pcbnew.VECTOR2I(x1 + g, y1 + g))
    s.SetLayer(pcbnew.F_CrtYd)
    s.SetWidth(mm(0.02))
    f.Add(s)
    f.Reference().SetLayer(pcbnew.F_Fab)
    f.Reference().SetTextSize(V2(0.4, 0.4))
    f.Reference().SetTextThickness(mm(0.06))
    f.Reference().SetPosition(pcbnew.VECTOR2I(0, 0))
    f.Value().SetVisible(False)
    f.SetFPID(pcbnew.LIB_ID('frontfold', n))
    st = M.get(n, n)
    done[n] = os.path.exists(f'{H}/lib/3d/{st}.step')
    if n in ('microSD_HC_Molex_104031-0811', 'SW_SPST_CK_KXT3'):
        f.SetDuplicatePadNumbersAreJumpers(True)
    for g in gone:
        f.Remove(g)
    KEEPALIVE.append((f, gone))
    io.FootprintSave(H + '/lib/frontfold.pretty', f)
    q = f'{H}/lib/frontfold.pretty/{n}.kicad_mod'
    t = open(q).read()
    if done[n]:
        t = re.sub(r'\(model "[^"]*"', '(model "${KIPRJMOD}/../lib/3d/' + st + '.step"', t)
    if n.startswith('OSC'):
        t = re.sub(r'\(offset\s*\(xyz [^)]*\)\s*\)', '(offset (xyz 0 0 0.75))', t)
    open(q, 'w').write(t)
    if n.startswith('UDFN2020'):
        q = f'{H}/lib/frontfold.pretty/{n}.kicad_mod'
        t = open(q).read()
        open(q, 'w').write(t.replace('\n\t(attr', '\n\t(jumper_pad_groups ("4" "7") ("1" "2" "5" "6"))\n\t(attr', 1))
print('without local 3D model:', [k for k, v in done.items() if not v])
