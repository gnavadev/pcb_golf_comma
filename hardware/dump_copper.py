"""Copper of every net on the three boards (as KiCad fills it) -> main/copper.json for the current solver."""

import pcbnew, json, os

H = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(H + '/main/board.json'))
mm = pcbnew.ToMM
o = dict(boards={}, joints=[], terminals=[])
SIDE = [False]
ux = lambda x: round(J['W'] - x if SIDE[0] else x, 4)  # overlays are drawn mirrored (soldered copper side down)
ring = lambda l: [[ux(mm(l.CPoint(i).x) - 60), round(mm(l.CPoint(i).y) - 60, 4)] for i in range(l.PointCount())]
for k, n in (('main', 'main'), ('ovt', 'overlay_top'), ('ovu', 'overlay_under')):
    b = pcbnew.LoadBoard(f'{H}/{n}/{n}.kicad_pcb')
    cu = {}
    SIDE[0] = k != 'main'

    def put(it, net):
        s = pcbnew.SHAPE_POLY_SET()
        if it.GetClass() == 'ZONE':
            s = it.GetFilledPolysList(pcbnew.F_Cu)
        else:
            it.TransformShapeToPolygon(s, pcbnew.F_Cu, 0, 5000, pcbnew.ERROR_INSIDE)
        s.Fracture() if False else None
        for i in range(s.OutlineCount()):
            cu.setdefault(net, []).append([ring(s.Outline(i)), [ring(s.Hole(i, h)) for h in range(s.HoleCount(i))]])

    for t in b.GetTracks():
        put(t, t.GetNetname())
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_Cu:
            put(d, d.GetNetname())
    for z in b.Zones():
        put(z, z.GetNetname())
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() and not f.GetReference().startswith('W'):
                put(p, p.GetNetname())
    o['boards'][k] = dict(cu=cu)
base = lambda n: n.rsplit('_', 1)[0] if n.rsplit('_', 1)[-1].isdigit() and n not in J['nets'] else n
mj = {}
for b, k, n, x, y, w, h, rd in J['joints_main']:
    mj.setdefault(b, []).append((k, n, x, y, w, h))
for b in ('ovt', 'ovu'):
    for j, m in zip(J['boards'][b]['joints'], mj[b]):
        assert j[0] == m[0]
        o['joints'].append(dict(board=b, net=base(j[1]), main=list(m[2:]), over=[j[2], j[3], j[4], j[5]]))
T = o['terminals'].append
for c in J['conn']:
    for num, x, y, w, h, n in c['pads']:
        if c['ref'] == 'J1':
            T(dict(net=n, kind='ref', name='jack', box=[x, y, w, h]))
        elif c['ref'] in ('J5', 'J6', 'J7', 'J8') and n == 'GND':
            T(
                dict(
                    net='GND',
                    kind='load',
                    name=c['ref'],
                    box=[x, y, w, h],
                    share=1 / sum(q[5] == 'GND' for q in c['pads']),
                )
            )
        elif c['ref'] in ('J5', 'J6', 'J7', 'J8') and n.startswith('VBUS'):
            T(dict(net=n, kind='load', name=c['ref'], box=[x, y, w, h], share=1 / sum(q[5] == n for q in c['pads'])))
import math

for f in pcbnew.LoadBoard(H + '/main/main.kicad_pcb').GetFootprints():
    if f.GetReference() in ('U5', 'U6', 'U7', 'U8'):
        for p in f.Pads():
            if p.GetNumber() in '56':
                z = p.GetPosition()
                T(
                    dict(
                        net=p.GetNetname(),
                        kind='load' if p.GetNumber() == '5' else 'ref',
                        name=f.GetReference(),
                        box=[mm(z.x) - 60, mm(z.y) - 60, mm(p.GetSizeX()), mm(p.GetSizeY())],
                        share=1,
                    )
                )
json.dump(o, open(H + '/main/copper.json', 'w'))
print({k: len(v['cu']) for k, v in o['boards'].items()}, len(o['joints']), 'joints', len(o['terminals']), 'terminals')
