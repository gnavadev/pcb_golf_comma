"""Build the three one-layer boards (main, overlay_top, overlay_under) from main/board.json. Run inside KiCad's python.
If main/main.net (netlist exported from the schematic) exists, the pads take their nets from it."""

import pcbnew, json, sys, os, re

H = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(H + '/main/board.json'))
LIB = H + '/lib/frontfold.pretty'
mm = pcbnew.FromMM
OX, OY = 60, 60
V2 = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
pt = lambda x, y: V2(x + OX, y + OY)
io = pcbnew.PCB_IO_KICAD_SEXPR()
GROUPS = {}  # footprint name -> pads joined inside the part


def lset(*l):
    s = pcbnew.LSET()
    for k in l:
        s.AddLayer(k)
    return s


CU, MA, PA = pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste


def make_fp(b, name, pads, descr, paste=False, dup=False, lines=()):
    """pads: num,x,y,w,h,round"""
    f = pcbnew.FOOTPRINT(b)
    f.SetFPID(pcbnew.LIB_ID('frontfold', name))
    f.SetLibDescription(descr)
    f.SetReference('REF**')
    f.SetValue(name)
    f.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    for q in (f.Reference(), f.Value()):
        q.SetTextSize(V2(0.5, 0.5))
        q.SetTextThickness(mm(0.08))
        q.SetVisible(False)
    f.Value().SetLayer(pcbnew.F_Fab)
    for num, x, y, w, h, rd in pads:
        d = pcbnew.PAD(f)
        d.SetNumber(str(num))
        d.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        d.SetShape(pcbnew.PAD_SHAPE_CIRCLE if rd else pcbnew.PAD_SHAPE_RECTANGLE)
        d.SetSize(V2(w, h))
        d.SetLayerSet(lset(CU, MA, PA) if paste else lset(CU, MA))
        d.SetFPRelativePosition(V2(x, y))
        f.Add(d)
        if name == 'Overlay_Under_Joints':
            d.SetLocalSolderMaskMargin(mm(-0.0135))  # coverlay opening 0.15 mm away from the next trace
    if dup:
        f.SetDuplicatePadNumbersAreJumpers(True)
    io.FootprintSave(LIB, f)
    return f


def board(name, D):
    b = pcbnew.NewBoard(f'{H}/{name}/{name}.kicad_pcb')
    b.SetCopperLayerCount(1)
    ds = b.GetDesignSettings()
    ds.m_MinClearance = mm(0.0889)
    ds.m_TrackMinWidth = mm(0.0889)
    ds.m_CopperEdgeClearance = mm(0.19)
    ds.m_HoleClearance = mm(0.19)
    ds.SetBoardThickness(mm(0.0705))
    ds.m_MinResolvedSpokes = 1
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(0.0889))
    nc.SetTrackWidth(mm(0.1))
    nets = {}

    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(b, n)
            b.Add(nets[n])
        return nets[n]

    def poly(p, layer, n=None, w=0, fill=True):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        c = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in p:
            c.Append(pt(x, y))
        c.SetClosed(True)
        q = pcbnew.SHAPE_POLY_SET()
        q.AddOutline(c)
        s.SetPolyShape(q)
        s.SetFilled(fill)
        s.SetLayer(layer)
        s.SetWidth(mm(w))
        b.Add(s)
        if n:
            s.SetNet(net(n))

    for o in D['outline']:
        for r in [o['ext']] + o['holes']:
            for a, c in zip(r, r[1:] + r[:1]):
                s = pcbnew.PCB_SHAPE(b)
                s.SetShape(pcbnew.SHAPE_T_SEGMENT)
                s.SetStart(pt(*a))
                s.SetEnd(pt(*c))
                s.SetLayer(pcbnew.Edge_Cuts)
                s.SetWidth(mm(0.05))
                b.Add(s)
    for s in D['shapes']:
        poly(s['p'], CU, s['net'])
    for t in D['tracks']:
        for a, c in zip(t['p'], t['p'][1:]):
            k = pcbnew.PCB_TRACK(b)
            k.SetStart(pt(*a))
            k.SetEnd(pt(*c))
            k.SetWidth(mm(t['w']))
            k.SetLayer(CU)
            k.SetNet(net(t['net']))
            b.Add(k)
    return b, net


def place(b, f, ref, val, x, y, r=0):
    f.SetReference(ref)
    f.SetValue(val)
    f.SetPosition(pt(x, y))
    f.SetOrientationDegrees(r)
    b.Add(f)
    return f


def pour(b, net, n, areas, clear=0.15, prio=0, holes=()):
    for a in areas:
        z = pcbnew.ZONE(b)
        c = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in a:
            c.Append(pt(x, y))
        c.SetClosed(True)
        z.Outline().AddOutline(c)
        for x0, y0, x1, y1 in holes:  # places without fill
            if (
                min(q[0] for q in a) < x0
                and max(q[0] for q in a) > x1
                and min(q[1] for q in a) < y0
                and max(q[1] for q in a) > y1
            ):
                k = pcbnew.SHAPE_LINE_CHAIN()
                [k.Append(pt(*q)) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
                k.SetClosed(True)
                z.Outline().AddHole(k)
        z.SetLayer(CU)
        z.SetNet(net(n))
        z.SetLocalClearance(mm(clear))
        z.SetMinThickness(mm(0.15))
        z.SetThermalReliefGap(mm(0.15))
        z.SetThermalReliefSpokeWidth(mm(0.2))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(prio)
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


NL = {}
if os.path.exists(H + '/main/main.net'):
    t = open(H + '/main/main.net').read()
    t = t[t.index('(nets') :]
    for blk in re.split(r'\(net\s+(?=\(code)', t)[1:]:
        n = re.search(r'\(name "([^"]*)"', blk).group(1)
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', blk):
            NL[(r, p)] = n
    print('netlist from the schematic:', len(NL), 'pins', len(set(NL.values())), 'nets')
BOM = json.load(open(H + '/bom.json')) if os.path.exists(H + '/bom.json') else {}


def setnet(net, d, ref, want):
    n = NL.get((ref, d.GetNumber()), want) if NL else want
    if want and n != want:
        print('NET DIFFERS', ref, d.GetNumber(), 'schematic', n, 'board', want)
    if n:
        d.SetNet(net(n))


# ---------------- main board
b, net = board('main', J['boards']['main'])
miss = []
for p in J['parts']:
    f = pcbnew.FootprintLoad(LIB, p['fp'])
    if not f:
        miss.append(p['fp'])
        continue
    place(b, f, p['ref'], p['val'], p['x'], p['y'], p['r'])
    f.SetFPID(pcbnew.LIB_ID('frontfold', p['fp']))
    want = list(p['pads'])
    for d in list(f.Pads()):
        q = d.GetFPRelativePosition()
        x, y = pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
        m = [w for w in want if w[0] == d.GetNumber()]
        if not m:
            f.Remove(d)
            continue  # land left out on purpose
        if d.GetShape() == pcbnew.PAD_SHAPE_CUSTOM:
            for w in m:
                want.remove(w)
            w = m[0]
        else:
            w = min(m, key=lambda w: (w[1] - x) ** 2 + (w[2] - y) ** 2)
            want.remove(w)
            turned = round(d.GetFPRelativeOrientation().AsDegrees()) % 180 != 0
            sx, sy = (w[4], w[3]) if turned else (w[3], w[4])
            if (
                abs(w[1] - x) + abs(w[2] - y) > 0.01
                or abs(sx - pcbnew.ToMM(d.GetSizeX())) + abs(sy - pcbnew.ToMM(d.GetSizeY())) > 0.01
            ):
                d.SetSize(V2(sx, sy))
                d.SetFPRelativePosition(V2(w[1], w[2]))
        setnet(net, d, p['ref'], w[5])
    if BOM.get(p['ref'], p['mpn']):
        f.SetField('LCSC', BOM.get(p['ref'], p['mpn']))
        f.GetField('LCSC').SetVisible(False)
    if want:
        print('pads not in footprint', p['ref'], [w[0] for w in want])
    if p['ref'] == 'Q1':
        GROUPS[p['ref']] = '("4" "7") ("1" "2" "5" "6")'
NAMES = {
    'J1': ('DC_Jack_Edge', 'edge DC jack: pads 1 = centre pin, 2 = spring contacts'),
    'J3': ('USB_C_Tongue_Host', 'USB-C tongue formed by the folded flex, host side'),
    'J4': ('Header_2x4_P2.54mm_SMD_Underside', '2x4 2.54 mm SMD header lands, not fitted'),
}


def group(b, net, ref, name, val, pads, descr, **k):
    cx = round((min(q[1] for q in pads) + max(q[1] for q in pads)) / 2, 3)
    cy = round((min(q[2] for q in pads) + max(q[2] for q in pads)) / 2, 3)
    f = make_fp(
        b,
        name,
        [(q[0], round(q[1] - cx, 4), round(q[2] - cy, 4), q[3], q[4], q[6] if len(q) > 6 else False) for q in pads],
        descr,
        **k,
    )
    place(b, f, ref, val, cx, cy)
    left = list(pads)
    for d in f.Pads():  # KiCad hands the pads back in its own order: match by place and number
        z = d.GetPosition()
        x, y = pcbnew.ToMM(z.x) - OX, pcbnew.ToMM(z.y) - OY
        q = min((q for q in left if str(q[0]) == d.GetNumber()), key=lambda q: (q[1] - x) ** 2 + (q[2] - y) ** 2)
        left.remove(q)
        if abs(q[1] - x) + abs(q[2] - y) > 0.01:
            print('pad moved', ref, q, x, y)
        setnet(net, d, ref, q[5])
    return f


for c in J['conn']:
    n, t = NAMES.get(c['ref'], (f'USB_C_Tongue_{c["ref"]}', 'USB-C tongue formed by the folded flex, device port'))
    f = group(b, net, c['ref'], n, n, c['pads'], t)
    f.SetDNP(c['ref'] == 'J4')
OVN = {'ovt': ('OV1', 'overlay_top', 'Overlay_Top'), 'ovu': ('OV2', 'overlay_under', 'Overlay_Under')}
for k, (ref, _, nm) in OVN.items():
    group(
        b,
        net,
        ref,
        nm + '_Joints_Main',
        nm,
        [[q[1], q[3], q[4], q[5], q[6], q[2], q[7]] for q in J['joints_main'] if q[0] == k],
        'solder joints to the '
        + nm.replace('_', ' ').lower()
        + ': pads with the same number are joined by the overlay',
        paste=True,
        dup=True,
    )
for l in J['links']:
    f = pcbnew.FootprintLoad(LIB, 'R_0402_Bridge')
    place(
        b,
        f,
        l['ref'],
        '0R',
        (l['a'][0] + l['b'][0]) / 2,
        (l['a'][1] + l['b'][1]) / 2,
        0 if l['a'][1] == l['b'][1] else 90,
    )
    f.SetFPID(pcbnew.LIB_ID('frontfold', 'R_0402_Bridge'))
    for d in f.Pads():
        setnet(net, d, l['ref'], l['net'])
    f.SetField('LCSC', BOM.get(l['ref'], ''))
    f.GetField('LCSC').SetVisible(False)
    GROUPS[l['ref']] = '("1" "2")'
pads = {}
for f in b.GetFootprints():
    for d in f.Pads():
        pads.setdefault(f'{f.GetReference()}.{d.GetNumber()}', []).append(d)
for w in J['wires']:
    e = []
    for q, (x, y) in ((w['a'], w['p'][0]), (w['b'], w['p'][-1])):
        d = min(pads[q], key=lambda d: (d.GetPosition() - pt(x, y)).EuclideanNorm())
        z = d.GetPosition()
        e.append((pcbnew.ToMM(z.x) - OX, pcbnew.ToMM(z.y) - OY))
    f = group(
        b,
        net,
        w['ref'],
        'Wire_' + w['ref'],
        '0.1mm wire',
        [['1', *e[0], 0.2, 0.2, w['net'], True], ['2', *e[1], 0.2, 0.2, w['net'], True]],
        'ends of an insulated 0.1 mm wire, soldered onto the pads below',
    )
    GROUPS[w['ref']] = '("1" "2")'


def finish(b, name, groups={}):
    b.SetLayerName(
        pcbnew.B_Cu, 'No_copper'
    )  # KiCad cannot save a board with one copper layer: the second one stays empty
    fn = f'{H}/{name}/{name}.kicad_pcb'
    pcbnew.SaveBoard(fn, b)
    if groups:
        t = open(fn).read()
        out = []
        n = 0
        for blk in re.split(r'(?=\n\t\(footprint )', t):
            m = re.search(r'\(property "Reference" "([^"]+)"', blk) if blk.startswith('\n\t(footprint') else None
            if m and m.group(1) in groups:
                blk = blk.replace('\n\t\t(attr', '\n\t\t(jumper_pad_groups ' + groups[m.group(1)] + ')\n\t\t(attr', 1)
                n += 'jumper_pad_groups' in blk
            out.append(blk)
        open(fn, 'w').write(''.join(out))
        print('jumper groups written', n, 'of', len(groups))
    print(name, 'saved:', len(b.GetFootprints()), 'footprints', len(b.GetTracks()), 'tracks')


for n, ar in J.get('pours', {}).get('main', []):
    pour(
        b, net, n, ar, 0.15, 5 if n == 'VIN' else 0, ((19.5, 12.95, 19.9, 13.35),)
    )  # narrow gap between R23, R33 and U13
# stiffeners and fold lines, on the drawing layers
LY = [pcbnew.User_1, pcbnew.User_2, pcbnew.User_3, pcbnew.User_4]
ls = b.GetEnabledLayers()
for l in LY:
    ls.AddLayer(l)
b.SetEnabledLayers(ls)
W_, D_ = J['W'], J['D']


def line(a, c, l):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a))
    s.SetEnd(pt(*c))
    s.SetLayer(l)
    s.SetWidth(mm(0.05))
    b.Add(s)


def note(t, x, y, l):
    q = pcbnew.PCB_TEXT(b)
    q.SetText(t)
    q.SetPosition(pt(x, y))
    q.SetLayer(l)
    q.SetTextSize(pcbnew.VECTOR2I(mm(1), mm(1)))
    q.SetTextThickness(mm(0.12))
    q.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    b.Add(q)


for k, s_ in enumerate(json.load(open(f'{H}/main/stiffeners.json'))):
    l = LY[s_['layer'] - 1]
    b.SetLayerName(l, ('Stiff_A_steel', 'Stiff_B_steel', 'Filler_front', 'Filler_rear')[k])
    note(s_['name'], W_ + 1, 8 + 3 * k, l)
    for q in s_['polys']:
        for r in [q['ext']] + q['holes']:
            for a, c in zip(r, r[1:] + r[:1]):
                line(a, c, l)
for y, t in (
    (0.3705, 'front fold starts'),
    (0.3705 - 1.0532, 'front fold ends: 180 deg around the 0.6 mm core'),
    (D_ - 0.3705, 'rear fold starts'),
    (D_ - 0.3705 + 1.0532, 'rear fold ends: 180 deg around the 0.6 mm core'),
):
    line((-1, y), (W_ + 1, y), pcbnew.Dwgs_User)
    note(t, W_ + 1.5, y + (0.5 if 'starts' in t and 'front' in t or 'rear fold ends' in t else -0.5), pcbnew.Dwgs_User)
print('missing footprints:', miss)
finish(b, 'main', GROUPS)
NL = {}  # the overlays have their own schematics
mx = lambda x: round(J['W'] - x, 4)
mp = (
    lambda p: [[mx(x), y] for x, y in p]
)  # KiCad shows a board from its copper side; the overlays are soldered copper side down, so they are drawn mirrored left to right
for k, (ref, name, nm) in OVN.items():
    S_ = J['boards'][k]
    M_ = dict(
        outline=[dict(ext=mp(o['ext']), holes=[mp(h) for h in o['holes']]) for o in S_['outline']],
        shapes=[dict(s, p=mp(s['p'])) for s in S_['shapes']],
        tracks=[dict(t, p=mp(t['p'])) for t in S_['tracks']],
    )
    b, net = board(name, M_)
    q = pcbnew.PCB_TEXT(b)
    q.SetText('Seen from the copper side. Soldered copper side down onto the main board: turn it over left to right.')
    q.SetPosition(pt(0, min(y for o in M_['outline'] for _, y in o['ext']) - 1.5))
    q.SetLayer(pcbnew.Dwgs_User)
    q.SetTextSize(pcbnew.VECTOR2I(mm(1), mm(1)))
    q.SetTextThickness(mm(0.12))
    q.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    b.Add(q)
    group(
        b,
        net,
        'J1',
        nm + '_Joints',
        nm,
        [[q[0], mx(q[2]), q[3], q[4], q[5], q[1], q[6]] for q in S_['joints']],
        'joints of the ' + nm.replace('_', ' ').lower(),
        paste=True,
    )
    for n, ar in J.get('pours', {}).get(k, []):
        pour(b, net, n, [mp(a) for a in ar])
    finish(b, name)
