"""Folded assembly from the real outlines and part models -> STEP. Prints the measured box and the score.
usage: assembly.py out.step   (axes: X=x, Y=-y, Z up; y=0 is the front edge)"""

import sys, json, re, math
from copper import *
from design import P, rotp
from shapely.geometry import Polygon, MultiPolygon, Point, LineString
from OCP.gp import gp_Pnt, gp_Vec, gp_Ax1, gp_Ax2, gp_Dir, gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace, BRepBuilderAPI_Transform
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.TopLoc import TopLoc_Location
from OCP.STEPControl import STEPControl_Reader
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB

HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hardware')
J = json.load(open(HW + '/main/board.json'))
FX = 0.0705
ZT = CORE + FX
PCU = 0.043
ZC = ZLOW + PCU
SO = 0.03
GAP = 0.02
H = 1.545
PK = (13.0, 20.1)
SL = 0.75  # upper flex at the tongues starts at ZT; copper of the board zone at ZC
polys = lambda g: [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type == 'Polygon' and q.area > 1e-3]


def ring(r, z):
    m = BRepBuilderAPI_MakePolygon()
    for x, y in list(r.coords)[:-1]:
        m.Add(gp_Pnt(x, -y, z))
    m.Close()
    return m.Wire()


def comp(l):
    if len(l) == 1:
        return l[0]
    b = BRep_Builder()
    c = TopoDS_Compound()
    b.MakeCompound(c)
    [b.Add(c, s) for s in l]
    return c


def prism(g, z0, z1):
    o = []
    for q in polys(g):
        q = q.simplify(0.002)
        f = BRepBuilderAPI_MakeFace(ring(q.exterior, z0), True)
        s = BRepPrimAPI_MakePrism(f.Face(), gp_Vec(0, 0, z1 - z0)).Shape()
        for h in q.interiors:
            s = BRepAlgoAPI_Cut(
                s,
                BRepPrimAPI_MakePrism(
                    BRepBuilderAPI_MakeFace(ring(h, z0 - 0.01), True).Face(), gp_Vec(0, 0, z1 - z0 + 0.02)
                ).Shape(),
            ).Shape()
        o.append(s)
    return o


def prof(axis, pts, a, b):  # profile in the (y,z) or (x,z) plane, extruded along the other axis from a to b
    m = BRepBuilderAPI_MakePolygon()
    [m.Add(gp_Pnt(a, -u, z) if axis == 'y' else gp_Pnt(u, -a, z)) for u, z in pts]
    m.Close()
    return BRepPrimAPI_MakePrism(
        BRepBuilderAPI_MakeFace(m.Wire(), True).Face(), gp_Vec(b - a, 0, 0) if axis == 'y' else gp_Vec(0, -(b - a), 0)
    ).Shape()


def ramp(
    g, axis, u0, z0, u1, z1, t=FX
):  # flex strip going from height z0 at u0 to z1 at u1, over every piece of g inside the band
    o = []
    for q in polys(g.intersection(R4(-1, u0, W + 1, u1) if axis == 'y' else R4(u0, -1, u1, D + 1))):
        x0, y0, x1, y1 = q.bounds
        if (x1 - x0 if axis == 'y' else y1 - y0) > 0.05:
            o.append(
                prof(axis, [(u0, z0), (u1, z1), (u1, z1 + t), (u0, z0 + t)], *((x0, x1) if axis == 'y' else (y0, y1)))
            )
    return o


def fold(g, yc, rear):  # half pipe at a folded edge
    o = []
    for q in polys(g):
        x0, _, x1, _ = q.bounds
        ax = gp_Ax2(gp_Pnt(x0, -yc, CORE / 2 + FX), gp_Dir(1, 0, 0))
        c = BRepAlgoAPI_Cut(
            BRepPrimAPI_MakeCylinder(ax, CORE / 2 + FX, x1 - x0).Shape(),
            BRepPrimAPI_MakeCylinder(ax, CORE / 2, x1 - x0).Shape(),
        ).Shape()
        o.append(
            BRepAlgoAPI_Common(
                c,
                BRepPrimAPI_MakeBox(
                    gp_Pnt(x0 - 1, -yc if not rear else -yc - 2, -1), gp_Pnt(x1 + 1, -yc + 2 if not rear else -yc, 2)
                ).Shape(),
            ).Shape()
        )
    return o


A = []  # name, shape, colour
add = lambda n, l, c: A.append((n, comp(l), c)) if l else print('EMPTY', n)
TOP = OUT.intersection(R4(0, YS, W, D - YS))
tong = UU([R4(c - TW, 0, c + TW, 4.45) for c in XC])
fing = OUT.intersection(R4(0, 0, W, 4.45)).difference(tong.buffer(0.3))
htong = R4(XH - TW, D - 4.45, XH + TW, D)
hy0, hy1 = D - RAMPR, D - 4.45
redge = UU([q for q in polys(OUT.intersection(R4(XH - TW, D - 0.02, W, D + 0.02)))])
rear_low = [
    q.bounds for q in polys(redge) if q.bounds[0] > XH + TW + 0.2
]  # rear edge strips right of the host port that fold as well
flat = (
    TOP.difference(tong)
    .difference(R4(0, 0, W, 0.97))
    .difference(
        UU(
            [R4(c - TW, 4.4, c + TW, RAMPE) for c in XC]
            + [R4(XH - TW, hy0, XH + TW, D)]
            + [R4(a, D - 0.97, b, D) for a, _, b, _ in rear_low]
        )
    )
    .difference(R4(-1, PK[1] - SL, PK[0] + SL, D + 1))
)
corner = R4(PK[0], PK[1] - SL, PK[0] + SL, PK[1])
base = (
    prism(flat, ZLOW, ZLOW + FX)
    + prism(TOP.intersection(tong), ZT, ZT + FX)
    + prism(TOP.intersection(htong), ZT, ZT + FX)
    + prism(TOP.intersection(R4(-1, PK[1], PK[0], D + 1)).union(OUT.intersection(R4(-1, D - 1, PK[0], D))), 0, FX)
)
base += (
    ramp(UU([R4(c - TW, 4.45, c + TW, RAMPE) for c in XC]), 'y', 4.45, ZT, RAMPE, ZLOW)
    + ramp(fing, 'y', YS, ZT, 0.97, ZLOW)
    + ramp(R4(XH - TW, hy0, XH + TW, hy1), 'y', hy0, ZLOW, hy1, ZT)
    + ramp(UU([R4(a, D - 1, b, D - YS) for a, _, b, _ in rear_low]), 'y', D - 0.97, ZLOW, D - YS, ZT)
)
base += ramp(R4(0, PK[1] - SL, PK[0], PK[1]), 'y', PK[1] - SL, ZLOW, PK[1], 0) + ramp(
    R4(PK[0], PK[1], PK[0] + SL, D), 'x', PK[0], 0, PK[0] + SL, ZLOW
)
base += fold(OUT.intersection(R4(0, -0.02, W, 0.02)), YS, False) + fold(redge, D - YS, True)
back = OUT.intersection(R4(0, D - YS, W, D))  # square rear edge where nothing folds
# flaps: folded back to plan coordinates
from shapely.affinity import affine_transform

fl = affine_transform(OUT.intersection(R4(-1, F(30), W + 1, F(YS))), [1, 0, 0, -1, 0, 2 * YS - ARC])
fr = affine_transform(OUT.intersection(R4(-1, RR(D - YS), W + 1, RR(10))), [1, 0, 0, -1, 0, 2 * (D - YS) + ARC])
ZF = FX + 0.02
fl_lo = fl.intersection(R4(-1, 0, W + 1, 6.2))
base += (
    prism(fl_lo, 0, FX)
    + ramp(fl, 'y', 6.2, 0, 7.3, ZF)
    + prism(fl.intersection(R4(-1, 7.3, W + 1, 17.95)), ZF, ZF + FX)
    + ramp(fl, 'y', 17.95, ZF, 18.3, 0)
    + prism(fl.intersection(R4(-1, 18.3, W + 1, 40)), 0, FX)
)
base += (
    prism(fr.intersection(R4(-1, 0, W + 1, 17.95)), ZF, ZF + FX)
    + ramp(fr, 'y', 17.95, ZF, 18.9, 0)
    + prism(fr.intersection(R4(-1, 18.9, W + 1, D)), 0, FX)
)
add('main flex', base, (0.85, 0.55, 0.1))
g = lambda b: UU([Polygon(o['ext'], o['holes']) for o in J['boards'][b]['outline']])
ovt = g('ovt')
add(
    'overlay top',
    prism(
        ovt.difference(UU([R4(c - TW - 0.3, 4, c + TW + 0.3, RAMPE) for c in XC])), ZLOW + FX + GAP, ZLOW + 2 * FX + GAP
    ),
    (0.95, 0.75, 0.25),
)
ovu = affine_transform(g('ovu'), [1, 0, 0, -1, 0, 2 * YS - ARC])
add('overlay under', prism(ovu, 0, FX), (0.95, 0.75, 0.25))
# stiffeners
plate = (
    OUT.intersection(R4(0, 0.42, W, D - 0.42))
    .buffer(-0.15, join_style=2)
    .difference(
        UU(
            [R4(-1, PK[1] - SL - 0.1, PK[0] + SL + 0.1, D + 1), SLOT_U.buffer(0.25, join_style=2)]
            + [R4(XDC - 1.4, YP0 - 0.4, XDC + 1.4, D + 1)]
        )
    )
)
pl_ = polys(plate)
print('steel sheet A pieces', [(round(q.area, 1)) for q in pl_])
add('steel sheet A 0.2 mm', prism(plate, 0.191, 0.391), (0.6, 0.62, 0.65))
add('tape A top', prism(plate.difference(UU([tong, htong])), 0.391, 0.421), (0.9, 0.9, 0.8))
add(
    'tape A bottom',
    prism(plate.intersection(fl.union(fr)).intersection(R4(-1, 7.3, W + 1, 17.95)), 0.161, 0.191),
    (0.9, 0.9, 0.8),
)
front = plate.intersection(R4(0, 0, W, 6.1)).intersection(fl)
add('polyimide filler front', prism(front, FX + 0.03, 0.191), (0.8, 0.5, 0.1))
rearf = plate.intersection(fr).intersection(R4(0, 19.0, W, D))
add('polyimide filler rear', prism(rearf, FX + 0.03, 0.191), (0.8, 0.5, 0.1))
tb = UU([tong.intersection(R4(0, 0.42, W, 4.3)), htong.intersection(R4(0, D - 4.3, W, D - 0.42))]).buffer(
    -0.1, join_style=2
)
add('steel B, tongue cores', prism(tb, 0.421, 0.641), (0.6, 0.62, 0.65))
json.dump(
    [
        dict(
            layer=l,
            name=n,
            polys=[
                dict(
                    ext=[[round(x, 3), round(y, 3)] for x, y in q.exterior.coords[:-1]],
                    holes=[[[round(x, 3), round(y, 3)] for x, y in h.coords[:-1]] for h in q.interiors],
                )
                for q in polys(g)
            ],
        )
        for l, n, g in (
            (1, 'STEEL A 0.2 mm, behind the upper flex', plate),
            (2, 'STEEL B 0.2 mm, in the USB tongues only', tb),
            (3, 'POLYIMIDE 0.09 mm, front: glued in after folding', front),
            (4, 'POLYIMIDE 0.09 mm, rear: glued in after folding', rearf),
        )
    ],
    open(HW + '/main/stiffeners.json', 'w'),
)
# parts
MOD = {}


def model(fp):
    if fp in MOD:
        return MOD[fp]
    t = open(f'{HW}/lib/frontfold.pretty/{fp}.kicad_mod').read()
    m = re.search(r'\(model "([^"]+)"(.*?)\n\t\)', t, re.S)
    path = m.group(1).replace('${KIPRJMOD}/..', HW)
    v = lambda k: [float(z) for z in re.search(r'\(' + k + r'\s*\(xyz ([^)]*)\)', m.group(2)).group(1).split()]
    r = STEPControl_Reader()
    if r.ReadFile(path) != 1 and not os.path.exists(path):
        print('NO MODEL', fp, path)
        MOD[fp] = None
        return None
    r.TransferRoots()
    s = r.OneShape()
    T = gp_Trsf()
    rx, ry, rz = v('rotate')
    ox, oy, oz = v('offset')
    for a, d in ((rx, gp_Dir(1, 0, 0)), (ry, gp_Dir(0, 1, 0)), (rz, gp_Dir(0, 0, 1))):
        if a:
            q = gp_Trsf()
            q.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), d), -math.radians(a))
            T.PreMultiply(q)
    q = gp_Trsf()
    q.SetTranslation(gp_Vec(ox, oy, oz))
    T.PreMultiply(q)
    MOD[fp] = s.Moved(TopLoc_Location(T))
    return MOD[fp]


def bbox(s):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, b, False, False)
    a, c = b.CornerMin(), b.CornerMax()
    return [a.X(), a.Y(), a.Z(), c.X(), c.Y(), c.Z()]


TOPS = []
allp = list(J['parts']) + [
    dict(
        ref=l['ref'],
        fp='R_0402_Bridge',
        x=(l['a'][0] + l['b'][0]) / 2,
        y=(l['a'][1] + l['b'][1]) / 2,
        r=0,
        pads=[['1', -0.5, 0, 0.5, 0.5, ''], ['2', 0.5, 0, 0.5, 0.5, '']],
    )
    for l in J['links']
]
for p in allp:
    s = model(p['fp'])
    if s is None:
        continue
    mb = bbox(s)
    xs = [q[1] - q[3] / 2 for q in p['pads']] + [q[1] + q[3] / 2 for q in p['pads']]
    ys = [-q[2] - q[4] / 2 for q in p['pads']] + [-q[2] + q[4] / 2 for q in p['pads']]
    if not getattr(model, p['fp'].replace('-', '_'), 0):
        setattr(model, p['fp'].replace('-', '_'), 1)
        e = [mb[0] - min(xs), mb[1] - min(ys), mb[3] - max(xs), mb[4] - max(ys)]
        print(
            f'  {p["fp"][:44]:44s} model {mb[3] - mb[0]:.2f} x {mb[4] - mb[1]:.2f} z {mb[2]:.3f}..{mb[5]:.3f}  centre offset to pads {(e[0] + e[2]) / 2:+.2f} {(e[1] + e[3]) / 2:+.2f}'
        )
    z = (PCU if p['ref'] == 'J2' else ZC) + SO - mb[2]
    T = gp_Trsf()
    T.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), math.radians(p['r']))
    q = gp_Trsf()
    q.SetTranslation(gp_Vec(p['x'], -p['y'], z))
    q.Multiply(T)
    m_ = s.Moved(TopLoc_Location(q))
    A.append(
        (
            p['ref'],
            m_,
            (0.15, 0.15, 0.17)
            if p['ref'][0] in 'UQLYD'
            else (0.75, 0.75, 0.78)
            if p['ref'][0] in 'JS'
            else (0.35, 0.3, 0.28),
        )
    )
    b = bbox(m_)
    TOPS.append((p['ref'], R4(b[0], -b[4], b[3], -b[1]), b[5]))
# DC jack: centre pin with two flats, two spring pins, brass strip
cy = lambda x, y, z, d, l, ax: BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, -y, z), gp_Dir(*ax)), d / 2, l).Shape()
pin = BRepAlgoAPI_Common(
    cy(XDC, D - PIN_TIP, ZDC, 2.0, PIN_LEN, (0, 1, 0)),
    BRepPrimAPI_MakeBox(gp_Pnt(XDC - 2, -D - 1, ZDC - H / 2), gp_Pnt(XDC + 2, 0, ZDC + H / 2)).Shape(),
).Shape()
A.append(('J1 centre pin', pin, (0.85, 0.7, 0.3)))
for k, y in enumerate(
    POGO_Y
):  # 0985-0 in the plugged state: plunger 0.483, body 0.940 (knurl 1.067), flange 1.092; tail cut off
    xf = XDC - 2.75 - 5.274
    A.append(
        (
            f'J1 spring pin {k + 1}',
            comp(
                [
                    cy(xf, y, ZDC, 1.092, 0.305, (1, 0, 0)),
                    cy(xf + 0.305, y, ZDC, 0.94, 4.089, (1, 0, 0)),
                    cy(xf + 4.394, y, ZDC, 0.483, 0.88, (1, 0, 0)),
                ]
            ),
            (0.9, 0.75, 0.3),
        )
    )
A.append(
    (
        'J1 brass strip',
        BRepPrimAPI_MakeBox(
            gp_Pnt(XDC + 2.78, -(D - 1.1), ZC + SO), gp_Pnt(XDC + 4.78, -(YN + 1.0), ZC + SO + 0.64)
        ).Shape(),
        (0.85, 0.7, 0.3),
    )
)


# insulated wires, lying on the overlay and over the parts they cross
def surf(x, y):
    return max(
        [
            ZLOW + 2 * FX + GAP
            if not (x < PK[0] + SL and y > PK[1] - SL)
            else FX
            if x < PK[0] and y > PK[1]
            else ZLOW + FX
        ]
        + [t for r_, b, t in TOPS if b.buffer(0.08 if r_ == 'J2' else 0.16).contains(Point(x, y))]
    )


hi = []
laid = []
WP = {}
for w in J['wires']:
    under = lambda x, y: max([0] + [z_ for q_, z_ in laid if abs(q_[0] - x) < 0.115 and abs(q_[1] - y) < 0.115])
    pt = [(x, y, max(surf(x, y) + 0.055, under(x, y) + 0.105 if under(x, y) else 0)) for x, y in w['p']]
    laid += [((x, y), z) for x, y, z in pt]
    k = [pt[0]]
    for a, b, c in zip(pt, pt[1:], pt[2:]):
        if (
            abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9
            or abs(a[2] + c[2] - 2 * b[2]) > 1e-6
            or abs(b[2] - a[2]) > 1e-6
        ):
            k.append(b)
    k.append(pt[-1])
    WP[w['ref']] = k
    l = []
    for a, b in zip(k, k[1:]):
        v = gp_Vec(b[0] - a[0], -(b[1] - a[1]), b[2] - a[2])
        l.append(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(a[0], -a[1], a[2]), gp_Dir(v)), 0.05, v.Magnitude()).Shape())
    hi.append((w['ref'], round(max(q[2] for q in k) + 0.05, 3)))
    A.append((w['ref'] + ' wire ' + w['net'], comp(l), (0.8, 0.1, 0.1)))
print('highest point of each wire', hi)
print('highest parts', sorted([(round(t, 3), r) for r, _, t in TOPS], reverse=True)[:8])


def write(out):
    # write
    doc = TDocStd_Document(TCollection_ExtendedString('XmlOcaf'))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for n, s, c in A:
        l = st.AddShape(s, False)
        TDataStd_Name.Set_s(l, TCollection_ExtendedString(n))
        ct.SetColor(l, Quantity_Color(*c, Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    wr = STEPCAFControl_Writer()
    wr.Transfer(doc, STEPControl_AsIs)
    wr.Write(sys.argv[1])
    b = bbox(comp([s for _, s, _ in A]))
    d = [b[3 + i] - b[i] for i in range(3)]
    v = d[0] * d[1] * d[2]
    print('model box %.3f x %.3f x %.3f = %.1f mm3 -> score %.1f' % (*d, v, 5000 + v))
    print('z range %.3f .. %.3f' % (b[2], b[5]))
    for n, s, _ in A:
        q = bbox(s)
        if (
            q[2] < b[2] + 0.001
            or q[5] > b[5] - 0.02
            or q[0] < b[0] + 0.001
            or q[3] > b[3] - 0.001
            or q[1] < b[1] + 0.001
            or q[4] > b[4] - 0.001
        ):
            print('   at the edge of the box:', n, [round(z, 3) for z in q])


if __name__ == '__main__':
    write(sys.argv[1])
