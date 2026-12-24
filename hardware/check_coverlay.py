import json, sys, collections
from shapely.geometry import Polygon, box
from shapely.ops import unary_union as UU
from shapely.strtree import STRtree

root = sys.argv[1]
M = json.load(open(sys.argv[2]))
C = json.load(open(root + '/hardware/main/copper.json'))
W = 51.45
key = {'main': 'main', 'overlay_top': 'ovt', 'overlay_under': 'ovu'}
gm = lambda g: [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type == 'Polygon']
for exp in (0, 0.1):
    for b in M:
        pads = [
            (q[0], q[1], q[2], Polygon([(W - x, y) if b != 'main' else (x, y) for x, y in q[4]]).buffer(0))
            for q in M[b]
        ]
        op = UU([p[3].buffer(exp, join_style=2) for p in pads])
        win = op.buffer(0.2495, join_style=2).buffer(-0.2495, join_style=2).union(op)
        cu = {n: UU([Polygon(o, h).buffer(0) for o, h in l]) for n, l in C['boards'][key[b]]['cu'].items()}
        nets = collections.defaultdict(float)
        pcs = []
        T = STRtree([p[3] for p in pads])
        for n, g in cu.items():
            own = (
                UU(
                    [
                        p[3].buffer(exp + 0.001, join_style=2)
                        for p in pads
                        if p[2].rsplit('_', 1)[0] == n.rsplit('_', 1)[0] or p[2] == n
                    ]
                )
                if True
                else None
            )
            for q in gm(g.intersection(win).difference(own.buffer(0.16) if not own.is_empty else own)):
                if q.area < 0.004:
                    continue
                near = [pads[i] for i in T.query(q.buffer(0.26)) if pads[i][2] != n and pads[i][3].distance(q) < 0.26]
                if near:
                    nets[n] += q.area
                    pcs.append(
                        (
                            round(q.area, 3),
                            n,
                            [round(v, 2) for v in q.centroid.coords[0]],
                            sorted({z[0] for z in near})[:4],
                        )
                    )
        print(
            f'expansion {exp}: {b}: bare foreign copper next to a pad: {len(pcs)} places, {sum(nets.values()):.2f} mm2, nets {len(nets)}'
        )
        if exp == 0:
            c = collections.Counter(r for p in pcs for r in p[3])
            print('   parts', dict(c.most_common(60)))
            print('   largest', sorted(pcs, reverse=True)[:14])
            bad = globals().get('bad', 0) + len(pcs)
# JLCPCB: 0.15 mm from a coverlay opening to a trace that stays covered
near = 0
for b in M:
    pads = [
        (q[0], q[1], q[2], Polygon([(W - x, y) if b != 'main' else (x, y) for x, y in q[4]]).buffer(0)) for q in M[b]
    ]
    op = UU([p[3] for p in pads])
    win = op.buffer(0.2495, join_style=2).buffer(-0.2495, join_style=2).union(op)
    n0 = near
    cu = {n: UU([Polygon(o, h).buffer(0) for o, h in l]) for n, l in C['boards'][key[b]]['cu'].items()}
    for p in pads:
        for n, g in cu.items():
            if (
                n != p[2]
                and g.distance(p[3]) < 0.1495
                and any(
                    q.area > 0.001 and q.distance(p[3]) < 0.1495
                    for q in gm(g.intersection(p[3].buffer(0.2)).difference(win))
                )
            ):
                near += 1
                print('   too close:', b, p[0], p[1], p[2], n)
                break
    print(f'clearance: {b}: openings closer than 0.15 mm to a covered foreign trace: {near - n0} of {len(pads)}')
bad = globals().get('bad', 0) + near
print('COVERLAY', 'ok' if not bad else str(bad) + ' SPOTS')
