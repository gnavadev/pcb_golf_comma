import pcbnew, sys, json

mm = pcbnew.ToMM
o = {}
for n in ('main', 'overlay_top', 'overlay_under'):
    b = pcbnew.LoadBoard(f'{sys.argv[1]}/hardware/{n}/{n}.kicad_pcb')
    L = []
    no = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(pcbnew.F_Cu):
                continue
            if not p.IsOnLayer(pcbnew.F_Mask):
                no.append(f.GetReference() + '.' + p.GetNumber())
                continue
            s = pcbnew.SHAPE_POLY_SET()
            m = p.GetSolderMaskExpansion(pcbnew.F_Mask)
            p.TransformShapeToPolygon(s, pcbnew.F_Cu, m, 5000, pcbnew.ERROR_INSIDE)
            r = s.Outline(0)
            L.append(
                (
                    f.GetReference(),
                    p.GetNumber(),
                    p.GetNetname(),
                    mm(m),
                    [[mm(r.CPoint(i).x) - 60, mm(r.CPoint(i).y) - 60] for i in range(r.PointCount())],
                )
            )
    o[n] = L
    print('PADS', n, 'with opening', len(L), 'without', len(no), sorted(set(no))[:20])
json.dump(o, open(sys.argv[2], 'w'))
