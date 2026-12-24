"""Frozen wired board -> plain geometry for the KiCad builder. Flat pattern, y down, nose at y=0.
Splits the copper into the three boards (main, overlay top, overlay under) and finds every joint between them."""

import sys, json
from collections import defaultdict, Counter
from copper import *
from layout_file import readst
from design import local, P, BODY, placed_pads
from shapely.geometry import MultiPolygon
from shapely.strtree import STRtree

src, out = sys.argv[1:3]
pl, WR, FL = readst(src)
XW = [l.split() for l in open(src) if l[0] == 'X']
polys = lambda g: [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type == 'Polygon' and q.area > 1e-5]
ring = lambda r: [[round(x, 4), round(y, 4)] for x, y in list(r.coords)[:-1]]


def outl(g):
    return [dict(ext=ring(q.exterior), holes=[ring(i) for i in q.interiors]) for q in polys(g)]


o = dict(
    nets=sorted({v for p in P.values() for v in p['pins'].values() if v}),
    D=D,
    W=W,
    boards={},
    parts=[],
    conn=[],
    wires=[],
    links=[],
)
B = {k: dict(shapes=[], tracks=[], joints=[]) for k in ('main', 'ovt', 'ovu')}
where = lambda l, y: 'main' if l == 1 else 'ovt' if y > 0 else 'ovu'
geo = defaultdict(list)  # copper of the overlays per board: (net,geometry)
# extra VIN strap on the top overlay above the feed bar behind port 4
STRAP = dict(
    poly=R4(41.0, 10.45, 50.75, 11.45),
    pads=[R4(41.1, 10.55, 43.9, 11.35), R4(44.6, 10.55, 47.6, 11.35), R4(48.3, 10.55, 50.6, 11.35)],
)
shp(2, 'VIN', STRAP['poly'], False, 'T')
for q_ in STRAP['pads']:
    shp(1, 'VIN', q_, True, 'T')
    shp(2, 'VIN', q_, True, 'T')
# connectors made from the flex itself
conn = defaultdict(list)
for s in S:
    b = where(s['layer'], s['poly'].centroid.y)
    t = s['tag']
    geo[b].append((s['net'], s['poly']))
    if s['layer'] == 1 and s['ex'] and (t[:1] == 'J' or t in ('DCP', 'DCS')):
        ref, num = t.split('.') if '.' in t else ('J1', '1' if t == 'DCP' else '2')
        x0, y0, x1, y1 = s['poly'].bounds
        conn[ref].append(
            [num, round((x0 + x1) / 2, 4), round((y0 + y1) / 2, 4), round(x1 - x0, 4), round(y1 - y0, 4), s['net']]
        )
        continue
    if s['ex']:
        B[b]['joints'].append((s['net'], s['poly'], t))
        continue
    for q in polys(s['poly']):
        B[b]['shapes'].append(dict(net=s['net'], p=ring(q.exterior)))
o['conn'] = [dict(ref=r, pads=v) for r, v in sorted(conn.items())]
pl['Y1']['y'] = 25.94
pl['C23']['y'] -= 0.1
pl['C35']['y'] = 16.4  # 0.2 mm further from the clamp than in the routing model
for r, q in pl.items():
    o['parts'].append(
        dict(
            ref=r,
            fp=P[r]['fp'],
            val=P[r]['val'],
            mpn=P[r]['mpn'],
            x=q['x'],
            y=q['y'],
            r=int(q['r']),
            pads=[
                [
                    p['num'],
                    round(p['x'], 4),
                    round(p['y'], 4),
                    p['w'],
                    0.6 if P[r]['fp'].startswith('LED_WS2812B-2020') else p['h'],
                    n,
                ]
                for p, n in zip(local(P[r]['fp']), q['nets'])
            ],
        )
    )
nl = 0
for n, r, q in WR:
    run = [q[0]]

    def flush():
        global run
        if len(run) > 1:
            k = [run[0]]
            for a, b, c in zip(run, run[1:], run[2:]):
                if abs((b[1] - a[1]) * (c[2] - b[2]) - (b[2] - a[2]) * (c[1] - b[1])) > 1e-9:
                    k.append(b)
            k.append(run[-1])
            pts = [[a[1], a[2]] for a in k]
            b = 'main' if run[0][0] == 0 else 'ovt'
            B[b]['tracks'].append(dict(net=n, w=round(2 * r, 3), p=pts))
            geo[b].append((n, LineString(pts).buffer(r)))

    for a, b in zip(q, q[1:]):
        if a[0] != b[0]:
            c = Point(a[1], a[2]).buffer(0.15, 16)
            B['main']['joints'].append((n, c, 'T'))
            B['ovt']['joints'].append((n, c, 'T'))
            geo['ovt'].append((n, c))
            flush()
            run = [b]
        elif abs(a[1] - b[1]) + abs(a[2] - b[2]) > 0.9:
            nl += 1
            o['links'].append(dict(ref=f'R{70 + nl}', net=n, a=[a[1], a[2]], b=[b[1], b[2]]))
            flush()
            run = [b]
        else:
            run.append(b)
    flush()
for k, w in enumerate(XW, 1):
    v = list(map(float, w[5:]))
    o['wires'].append(dict(ref=f'W{k}', net=w[1], a=w[2], b=w[3], len=float(w[4]), p=list(zip(v[::2], v[1::2]))))
# ---- joint numbers: one number per piece of connected overlay copper; the same number on both boards
front2rear = lambda y: RR(YS - ARC - (y - YS)) if False else None


def unfold(y):
    return 2 * YS - ARC - y  # flat y on the front flap -> folded y


num = 0
J = {}
PC = {}


def piece(b, n, q):
    g, f, ids = PC[b]
    return ids[f(next(i for i, (m, h) in enumerate(g) if m == n and h.distance(q) < 1e-3))]


for b in ('ovt', 'ovu'):
    g = geo[b]
    T = STRtree([q for _, q in g])
    par = list(range(len(g)))

    def f(a, par=par):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for i, (n, q) in enumerate(g):
        for j in T.query(q.buffer(1e-4)):
            if j < i and g[j][0] == n and g[j][1].distance(q) < 1e-3:
                par[f(j)] = f(i)
    ids = {}
    PC[b] = (g, f, ids)
    seen = []
    for n, q, t in B[b]['joints']:
        i = next(i for i, (m, h) in enumerate(g) if m == n and h.distance(q) < 1e-3)
        r = f(i)
        if r not in ids:
            num += 1
            ids[r] = num
        c = q.centroid
        if any(m == n and abs(c.x - x) + abs(c.y - y) < 0.02 for m, x, y in seen):
            continue
        seen.append((n, c.x, c.y))
        x0, y0, x1, y1 = q.bounds
        round_ = q.area < 0.9 * (x1 - x0) * (y1 - y0)
        J.setdefault(b, []).append(
            [ids[r], n, round(c.x, 4), round(c.y, 4), round(x1 - x0, 3), round(y1 - y0, 3), round_, t]
        )
    lone = [g[i][0] for i in range(len(g)) if f(i) == i and i not in ids and not any(f(k) == i for k in ids)]
    print(
        b, 'copper pieces', len({f(i) for i in range(len(g))}), 'joints', len(J[b]), 'pieces without any joint:', lone
    )
# the same joint seen from the main board
mj = [(n, q.centroid, q) for n, q, t in B['main']['joints']]
used = set()
MJ = []
for b in J:
    for k, n, x, y, w, h, rd, t in J[b]:
        yy = y if t != 'G' else RR(unfold(y))
        c = min(
            (i for i, (m, p, _) in enumerate(mj) if m == n),
            key=lambda i: (mj[i][1].x - x) ** 2 + (mj[i][1].y - yy) ** 2,
        )
        p = mj[c][1]
        d = ((p.x - x) ** 2 + (p.y - yy) ** 2) ** 0.5
        if d > 0.02:
            print('NO MATCH', b, n, (x, y), 'nearest', round(d, 3))
        used.add(c)
        MJ.append([b, k, n, round(p.x, 4), round(p.y, 4), w, h, rd])
left = [
    (n, round(p.x, 2), round(p.y, 2))
    for i, (n, p, _) in enumerate(mj)
    if i not in used and not any(m == n and abs(p.x - a) + abs(p.y - c) < 0.02 for _, _, m, a, c, *_ in MJ)
]
print('joints on main without partner', left)
o['joints_main'] = MJ
# ---- outlines
bod = []
BODY = dict(BODY, **{'UDFN2020-6_L2.0-W2.0-P0.65-BL-EP': (-1.03, -1.03, 1.03, 1.03)})
for r, q in pl.items():
    pp = [
        R4(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2, p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)
        for p in placed_pads(r, q['x'], q['y'], q['r'])
    ]
    x0, y0, x1, y1 = UU(pp).bounds
    if P[r]['fp'] in BODY:
        a = BODY[P[r]['fp']]
        from_ = [rotp(a[0], a[1], q['r']), rotp(a[2], a[3], q['r'])]
        xs = [q['x'] + z[0] for z in from_]
        ys = [q['y'] + z[1] for z in from_]
        x0, x1, y0, y1 = min([x0] + xs), max([x1] + xs), min([y0] + ys), max([y1] + ys)
    bod.append((r, R4(x0, y0, x1, y1)))
cu = UU([q for _, q in geo['ovt']])
need = cu.buffer(0.31, join_style=2)
bod += [
    (
        l['ref'],
        R4(
            min(l['a'][0], l['b'][0]) - 0.05,
            min(l['a'][1], l['b'][1]) - 0.3,
            max(l['a'][0], l['b'][0]) + 0.05,
            max(l['a'][1], l['b'][1]) + 0.3,
        ),
    )
    for l in o['links']
]
free = (
    R4(0.2, 5.1, W - 0.2, D - 0.45)
    .difference(UU([R4(33.2, D - 1.0, W, D), R4(XDC + 2.55, YN + 0.75, XDC + 5.05, D)]))
    .difference(
        UU(
            [b.buffer(0.1, join_style=2) for _, b in bod]
            + [
                R4(XH - HALF - 0.2, D - 5, XH + HALF + 0.2, D),
                SLOT_U.buffer(0.2),
                SLOPE[0],
                SLOPE[1],
                R4(0, 19.3, 13.8, D),
            ]
        )
    )
)
clash = need.intersection(UU([b for _, b in bod]))
print(
    'overlay margin over part bodies: %.3f mm2' % clash.area,
    [(r, round(need.intersection(b).area, 3)) for r, b in bod if need.intersection(b).area > 0.002],
)
g = free.union(need)
g = (
    g.buffer(-0.25, join_style=2)
    .buffer(0.25, join_style=2)
    .union(need)
    .buffer(0.02, join_style=2)
    .buffer(-0.02, join_style=2)
)
ps = sorted(polys(g), key=lambda q: -q.area)
ps = polys(
    UU(ps).difference(
        UU([b.buffer(0.06, join_style=2) for _, b in bod]).difference(need).union(UU([b for _, b in bod]))
    )
)
keep = [q for q in ps if q.intersects(cu)]
print('smallest overlay copper-to-edge: %.3f' % min(UU(ps).boundary.distance(q) for _, q in geo['ovt']))
print('top overlay outline pieces', [(round(q.area, 1), [round(v, 1) for v in q.bounds]) for q in keep])
clean = lambda q: Polygon(q.exterior, [i for i in q.interiors if Polygon(i).area > 0.05]).simplify(0.01)
o['overlay_free_area'] = round(sum(q.area for q in keep))
cu2 = UU([q for _, q in geo['ovu']])
ou = cu2.buffer(0.33, join_style=2)
fu = UU([R4(0, F(17.9), W, F(7.3))]).difference(R4(XDC - 1.45, F(18.2), XDC + 1.45, F(15.2)))
ou = ou.buffer(0.6, join_style=2).buffer(-0.6, join_style=2).intersection(fu.union(ou))
print('under overlay outline pieces', [(round(q.area, 1), [round(v, 1) for v in q.bounds]) for q in polys(ou)])
OL = {'main': OUT, 'ovt': MultiPolygon([clean(q) for q in keep]), 'ovu': MultiPolygon([clean(q) for q in polys(ou)])}
for b in B:
    if b == 'main':
        B[b]['tracks'] = [t for t in B[b]['tracks'] if t['p'] != [[32.0, 27.3], [32.0, 27.2]]] + [
            dict(net='GND', w=0.1, p=q) for q in ([[32.0, 27.3], [32.0, 26.9]], [[26.1, 27.2], [26.1, 26.9]])
        ]  # reach the two parts moved away from the slit
    o['boards'][b] = dict(outline=outl(OL[b]), shapes=B[b]['shapes'], tracks=B[b]['tracks'], joints=J.get(b, []))
    print(b, {k: len(v) for k, v in o['boards'][b].items()})
print('links', o['links'], 'wires', len(o['wires']), 'connectors', [(c['ref'], len(c['pads'])) for c in o['conn']])
# overlay copper: a net that comes as several separate pieces gets the piece number in its name (the pieces meet on the main board)
for b in J:
    k = defaultdict(set)
    [k[q[1]].add(q[0]) for q in J[b]]
    multi = {n for n, v in k.items() if len(v) > 1}
    g = geo[b]
    for s_ in o['boards'][b]['shapes'] + o['boards'][b]['tracks']:
        if s_['net'] in multi:
            s_['net'] = f'{s_["net"]}_{piece(b, s_["net"], Point(*s_["p"][0]))}'
    for j in o['boards'][b]['joints']:
        if j[1] in multi:
            j[1] = f'{j[1]}_{j[0]}'
    print(b, 'nets in several pieces', sorted(multi))
# ground pours: everywhere except the USB tongues and their folds
y1 = 5.0
o['pours'] = dict(
    main=[
        (
            'GND',
            [
                [
                    [0.1, y1],
                    [W - 0.1, y1],
                    [W - 0.1, D - 0.1],
                    [XDC - 9.1, D - 0.1],
                    [XDC - 9.1, RR(D - 5.1)],
                    [XDC - 6.4, RR(D - 0.1)],
                    [W - 0.1, 48.9],
                    [W - 0.1, D],
                    [W - 0.05, D],
                    [W - 0.05, y1 - 0.05],
                    [0.1, y1 - 0.05],
                ]
            ],
        )
    ]
    if False
    else [
        (
            'GND',
            [
                [[0.1, y1], [W - 0.1, y1], [W - 0.1, D - 0.1], [0.1, D - 0.1]],
                [[0.1, F(4.8)], [W - 0.1, F(4.8)], [W - 0.1, F(27.1)], [0.1, F(27.1)]],
            ],
        )
    ],
    ovt=[],
    ovu=[],
)
gp = [j for j in o['boards']['ovt']['joints'] if j[1].startswith('GND')]
ovg = [max({j[1] for j in gp}, key=lambda n: sum(j[1] == n for j in gp))]
b0 = OL['ovt'].bounds
o['pours']['main'].insert(
    0,
    (
        'VIN',
        [
            [
                [40.5, 9.45],
                [51.2, 9.45],
                [51.2, 12.0],
                [47.9, 12.0],
                [47.9, 15.6],
                [45.9, 15.6],
                [45.9, 24.2],
                [40.7, 24.2],
                [40.7, 12.0],
                [40.5, 12.0],
            ]
        ],
    ),
)
o['pours']['ovt'] = [(n, [[[b0[0], b0[1]], [b0[2], b0[1]], [b0[2], b0[3]], [b0[0], b0[3]]]]) for n in ovg]
n = 0  # one USB joint 0.05 mm further from the trace beside it: JLCPCB wants 0.15 mm from a coverlay opening to a trace
for q, x, y in [(q, 3, 4) for q in o['joints_main'] if q[0] == 'ovu' and q[2] == 'P4_DM'] + [
    (q, 2, 3) for q in o['boards']['ovu']['joints'] if q[1] == 'P4_DM'
]:
    if abs(q[x] - 43.45) < 0.01 and abs(q[y] + 12.6622) < 0.01:
        q[y] = round(q[y] + 0.05, 4)
        n += 1
assert n == 2, n
json.dump(o, open(out, 'w'))
