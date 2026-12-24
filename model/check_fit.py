"""Collisions inside the folded assembly, and with every plug, the memory card and the DC barrel inserted at the same time."""

from assembly import *
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
import time

t0 = time.time()


def vol(a, b):
    c = BRepAlgoAPI_Common(a, b).Shape()
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(c, g)
    return g.Mass(), c


bx = lambda x0, x1, y0, y1, z0, z1: BRepPrimAPI_MakeBox(gp_Pnt(x0, -y1, z0), gp_Pnt(x1, -y0, z1)).Shape()
zt = CORE / 2 + FX
M = []
for i, c in enumerate(
    XC
):  # USB-C plug: shell 8.25 x 2.40, 6.65 long, stops at datum A (4.45); cavity for the tongue; largest allowed overmold 12.35 x 6.5
    sh = BRepAlgoAPI_Cut(
        bx(c - 4.125, c + 4.125, -2.2, 4.45, zt - 1.2, zt + 1.2),
        bx(c - 3.42, c + 3.42, -1.0, 4.5, zt - 0.40, zt + 0.40),
    ).Shape()
    M += [
        (f'plug {i + 1} shell', sh),
        (f'plug {i + 1} overmold', bx(c - 6.175, c + 6.175, -22, -2.2, zt - 3.25, zt + 3.25)),
    ]
sh = BRepAlgoAPI_Cut(
    bx(XH - 4.125, XH + 4.125, D - 4.45, D + 2.2, zt - 1.2, zt + 1.2),
    bx(XH - 3.42, XH + 3.42, D - 4.5, D + 1.0, zt - 0.40, zt + 0.40),
).Shape()
M += [
    ('host plug shell', sh),
    ('host plug overmold', bx(XH - 6.175, XH + 6.175, D + 2.2, D + 22, zt - 3.25, zt + 3.25)),
]
zc = PCU + SO + 0.05
M += [('memory card', bx(6.75 - 5.5, 6.75 + 5.5, D - 12.0, D + 2.85, zc + 0.57, zc + 1.26))]
yb = YN + 0.15
M += [
    (
        'DC barrel',
        BRepAlgoAPI_Cut(
            cy(XDC, D + 1.5, ZDC, 5.5, D + 1.5 - yb, (0, 1, 0)), cy(XDC, D + 1.6, ZDC, 2.1, D + 2 - yb, (0, 1, 0))
        ).Shape(),
    ),
    ('DC plug body', cy(XDC, D + 22, ZDC, 10.0, 20.4, (0, 1, 0))),
]
allow = {('memory card', 'J2')}


def run(X, Y, same, tol):
    n = 0
    bX = [bbox(s) for _, s in X]
    bY = bX if same else [bbox(s) for _, s in Y]
    bad = []
    for i, (a, sa) in enumerate(X):
        for j, (b, sb) in enumerate(Y):
            if (
                same
                and j <= i
                or (a, b) in allow
                or any(bX[i][k] >= bY[j][k + 3] - 1e-4 or bY[j][k] >= bX[i][k + 3] - 1e-4 for k in range(3))
            ):
                continue
            n += 1
            v, c = vol(sa, sb)
            if v > tol:
                bad.append((round(v, 4), a, b, [round(z, 2) for z in bbox(c)]))
    return n, sorted(bad, reverse=True)


if __name__ == '__main__':
    In = [(n, s) for n, s, _ in A]
    for t, (n, bad) in (
        ('inside the assembly', run(In, In, True, 0.0005)),
        ('plugs, card and barrel against the assembly', run(M, In, False, 0.0005)),
        ('plugs against each other', run(M, M, True, 0.0005)),
    ):
        print(f'{t}: {n} close pairs, {len(bad)} collisions')
        [print('   ', *q) for q in bad[:40]]
    print('%.0f s' % (time.time() - t0))
