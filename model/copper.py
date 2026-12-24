"""Fixed geometry in the flat pattern: board outline, slots, hand-drawn power copper, USB-C tongues, keep-outs.
Shapes: dict(layer 1=base 2=overlay, net, poly, exposed). An exposed shape present on both layers is a solder joint."""

from design import *
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union as UU

S = []
TERM = []


def shp(l, net, poly, ex=False, tag=''):
    S.append(dict(layer=l, net=net, poly=poly, ex=ex, tag=tag))


def seg(l, net, pts, w, ex=False, tag=''):
    shp(l, net, LineString(pts).buffer(w / 2, cap_style=2, join_style=2), ex, tag)


def R4(x0, y0, x1, y1):
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


F = under
RR = under_rear
START = {'GND': 0.65, 'V': 0.80}
CEND = 3.8
LEND = 5.0
LW = 0.15


def port(c, s, T, U, ref, names):
    """s=+1 front port (nose at y=0), s=-1 host port (nose at y=D). T(d)/U(d): flat y at distance d from the tip, top/underside."""
    X = lambda i: round(c + s * (-2.75 + 0.5 * i), 3)
    n = names
    vb = n['V']

    def contact(i, side, net, kind=None):
        f = T if side == 't' else U
        a = START.get(kind, 1.0)
        shp(
            1,
            net,
            R4(X(i) - 0.125, f(a), X(i) + 0.125, f(CEND)),
            True,
            f'{ref}.' + (f'A{12 - i}' if side == 't' else f'B{i + 1}'),
        )

    for i, net, k in ((0, 'GND', 'GND'), (3, vb, 'V'), (8, vb, 'V'), (11, 'GND', 'GND')):
        contact(i, 't', net, k)
        contact(i, 'u', net, k)
        seg(1, net, [(X(i), U(LEND if s > 0 or net != 'GND' else 6.4)), (X(i), T(5.4 if s > 0 else LEND))], 0.25)
    for i, side, net in n['out']:
        contact(i, side, net)
        f = T if side == 't' else U
        seg(1, net, [(X(i), f(CEND - 0.1)), (X(i), f(LEND))], LW)
    yb = U(YS)
    yt = T(YS)
    if s > 0:
        dm = ('t5', 'u4', 'u6')
    # pair ties through the nose
    if s > 0:
        a, b = n['DM'], n['DP']
        contact(5, 't', a)
        contact(6, 'u', a)
        contact(6, 't', b)
        contact(5, 'u', b)
        seg(1, a, [(X(5), T(CEND - 0.1)), (X(5), yt), (X(4), yb), (X(4), U(LEND))], LW)
        seg(1, a, [(X(6), U(CEND - 0.1)), (X(6), U(LEND))], LW)
        seg(1, b, [(X(6), T(CEND - 0.1)), (X(6), yt), (X(5), yb), (X(5), U(LEND))], LW)
        contact(7, 'u', n['S2'])
        seg(1, n['S2'], [(X(7), U(LEND)), (X(7), T(LEND))], LW)
        contact(4, 't', n['S1'])
        seg(1, n['S1'], [(X(4), T(CEND - 0.1)), (X(4), T(LEND))], LW)
    else:
        a, b = n['DM'], n['DP']
        contact(5, 't', a)
        contact(6, 'u', a)
        contact(6, 't', b)
        contact(5, 'u', b)
        seg(1, a, [(X(5), T(LEND)), (X(5), yt), (X(6), yb), (X(6), U(CEND - 0.1))], LW)
        seg(1, b, [(X(6), T(LEND)), (X(6), yt), (X(7), yb), (X(7), U(4.2)), (X(5), U(4.2)), (X(5), U(CEND - 0.1))], LW)
        contact(7, 't', 'HCC1')
        seg(1, 'HCC1', [(X(7), T(CEND - 0.1)), (X(7), T(LEND))], LW)
        contact(4, 'u', 'HCC2')
        seg(1, 'HCC2', [(X(4), U(CEND - 0.1)), (X(4), T(LEND))], LW)
    if s < 0:
        shp(1, vb, R4(X(8) - 0.125, U(4.6), X(3) + 0.125, U(5.3)))


for p in range(4):
    k = p + 1
    port(
        XC[p],
        1,
        lambda d: d,
        F,
        f'J{5 + p}',
        dict(
            V=f'VBUS{k}',
            DM=f'P{k}_DM',
            DP=f'P{k}_DP',
            S1=f'SBU{k}1',
            S2=f'SBU{k}2',
            out=[
                (1, 't', 'C1H'),
                (2, 't', 'C1L'),
                (9, 't', 'C0L'),
                (10, 't', 'C0H'),
                (1, 'u', 'C2H'),
                (2, 'u', 'C2L'),
                (9, 'u', 'C3L'),
                (10, 'u', 'C3H'),
            ],
        ),
    )
port(XH, -1, lambda d: D - d, lambda d: RR(D - d), 'J3', dict(V='VHOST', DM='HOST_DM', DP='HOST_DP', out=[]))
shp(1, 'GND', R4(XH - 2.875, RR(D - 6.4), XDC - 8.9, RR(D - 5.6)))
# ---- VBUS: eFuse output -> overlay T -> both VBUS lanes
for p in range(4):
    c = XC[p]
    v = f'VBUS{p + 1}'
    for i in (3, 8):
        x = c - 2.75 + 0.5 * i
        r = R4(x - 0.2, 5.3, x + 0.2, 6.3)
        shp(1, v, r, True, 'T')
        shp(2, v, r, True, 'T')
    if p < 3:
        x = XE[p]
        shp(1, v, R4(x - 0.41, 4.3, x - 0.11, 5.25))
        rr = 0.21 if p == 0 else 0.1
        r = R4(x - 1.7, 5.2, x - rr, 6.3)  # port 1 leaves a lane for the converter's supply
        shp(1, v, r)
        r = R4(x - 1.6, 5.3, x - rr - 0.1, 6.2)
        shp(1, v, r, True, 'T')
        shp(2, v, r, True, 'T')
        shp(2, v, R4(c - 1.55, 5.25, x - 0.15, 6.4))
        shp(1, 'VIN', R4(x + 0.08, 4.3, x + 0.38, 5.05))
        shp(1, 'VIN', R4(x + 0.1, 5.0, x + 0.85, 5.5))
        shp(1, 'VIN', R4(x + 0.06, 1.6, x + 0.38, 2.3))
        shp(1, 'VIN', R4(x - 0.95, F(9.4), x + 0.95, 1.75))
        r = R4(x - 0.85, F(9.3), x + 0.85, F(7.7))
        shp(1, 'VIN', r, True, 'U')
        shp(2, 'VIN', r, True, 'U')
        # small pins of the port switch: ground from the nose on both sides, enable and current sense to the rear
        shp(1, 'GND', R4(x - 1.57, F(12.12), x - 1.42, 3.2))
        shp(1, 'GND', R4(x - 1.57, 2.95, x - 0.7, 3.2))
        shp(1, 'GND', R4(x + 1.1, F(12.12), x + 1.3, 3.65))
        shp(1, 'GND', R4(x + 0.65, 2.35, x + 1.2, 3.65))
        shp(1, 'GND', R4(c + 2.7, F(12.12), x + 1.3, F(11.78)))
        g = lambda a: round(a, 1)
        xe = g(x + 1.13)
        xi = g(x - 1.94)
        seg(1, f'EN{p + 1}', [(xe, 4.1), (xe, 6.6)], 0.1)
        seg(1, f'IMON{p + 1}', [(x - 1.1, 3.53), (x - 1.46, 3.53), (x - 1.46, 4.95), (xi, 4.95), (xi, 6.6)], 0.1)
    else:
        shp(1, 'GND', R4(FIX['U8'][0] - 1.15, 8.2, FIX['U8'][0] - 0.65, 9.3))
        shp(2, v, R4(c - 1.55, 5.25, c + 1.45, 6.4))
        x = FIX['U8'][0]
        y = FIX['U8'][1]
        shp(1, v, R4(x + 0.11, 6.4, x + 0.41, y))
        shp(1, v, R4(x + 0.05, 6.2, x + 0.5, 6.6))
        shp(1, v, R4(c + 1.05, 6.2, x + 0.45, 6.6))
# ---- VIN: DC pin, eFuse 4, right-hand finger, underside bus
x8, y8, _ = FIX['U8']
XR0, XR1 = XC[3] + HALF + 0.3, W - 0.3
shp(1, 'VIN', R4(x8 - 0.38, y8 + 1.0, x8 - 0.08, 10.2))
shp(1, 'VIN', R4(40.6, 10.0, XR1, 11.9))
shp(1, 'VIN', R4(XR0, F(9.4), XR1, 11.9))
r = R4(XR0 + 0.1, F(9.3), XR1 - 0.1, F(7.7))
shp(1, 'VIN', r, True, 'U')
shp(2, 'VIN', r, True, 'U')
shp(2, 'VIN', R4(XE[0] - 1.1, F(10.2), W - 0.35, F(7.6)))
shp(1, 'VIN', R4(46.5, 11.8, 47.5, 13.4))
shp(1, 'VIN', R4(46.5, 13.4, 47.8, 15.2))
YP0 = D - PIN_TIP - PIN_LEN
YN = D - NDEEP  # inner end of the pin, inner end of the notch
for a, b in ((-2.35, -1.35), (1.35, 2.35)):
    shp(1, 'VIN', R4(XDC + a, 11.8, XDC + b, YN - 0.3))
    shp(
        1,
        'VIN',
        R4(XDC + min(a, b, key=abs), YP0 + 0.2, XDC + (a + b) / 2 + (a + b) / abs(a + b) * 0.3, YN - 0.35),
        True,
        'DCP',
    )
# ---- slots for pin and spring contacts
SLOTS = [R4(XDC - SLOT, YP0 - 0.05, XDC + SLOT, D + 0.0), R4(XDC - NOTCH, YN, XDC + NOTCH, D + 2)]
for y in POGO_Y:
    SLOTS += [
        R4(XDC - 8.1, y - 0.56, XDC - 2.9, y + 0.56)
    ]  # spring pin: body 3.63..8.02 from the axis with 1.0 of its 1.4 mm travel used
SLOT_U = UU(SLOTS)


# ---- GND around the spring contacts and the rear-edge ground links
def carve(a, g=0.3):
    return a.difference(SLOT_U.buffer(g, join_style=2))


XGL = (32.7, XDC - 4.3)
XGR = (XDC + 4.3, W - 0.3)
yg = YN - 1.0
for x0, x1 in (XGL, XGR):
    x00 = max(x0, XDC - 9.0)
    g = carve(R4(x00 if x0 < XDC else x0, yg, x1, D - 0.45))
    shp(1, 'GND', g)
    if x0 < XDC:
        for y in POGO_Y:
            for t in (-1, 1):
                a = R4(XDC - 7.8, y + t * 0.86, XDC - 4.2, y + t * 1.21)
                shp(1, 'GND', a, True, 'DCS')
    else:
        shp(
            1, 'GND', R4(XDC + 3.25, YN + 0.9, XDC + 5.0, D - 1.0), True, 'DCS'
        )  # brass strip 0.64 x 2.0, its edge touches the barrel
shp(1, 'GND', R4(XDC - 9.0, D - 0.6, XDC - 6.3, RR(15.75)))
shp(1, 'GND', R4(XDC + 6.25, D - 0.6, W - 0.3, RR(15.75)))
for x0, x1 in ((XDC - 9.0, XDC - 6.3), (XDC + 5.0, W - 0.4)):
    r = R4(x0 + 0.1, RR(17.4), x1 - 0.1, RR(15.95))
    shp(1, 'GND', r, True, 'G')
    r = R4(x0 + 0.1, F(17.4), x1 - 0.1, F(15.95))
    shp(2, 'GND', r, True, 'G')  # same pads on the overlay tail
shp(1, 'GND', R4(XDC + 4.9, RR(17.6), W - 0.3, RR(15.75)))
shp(
    2, 'GND', R4(2.4, F(17.6), W - 0.35, F(13.4)).difference(R4(XDC - 1.45, F(17.7), XDC + 1.45, F(15.2)))
)  # tail is slotted for the DC pin
for x0, x1 in ((34.0, 36.4), (39.5, 42.0), (44.6, 47.0), (48.4, 50.9)):
    r = R4(x0, F(14.7), x1, F(13.8))
    shp(1, 'GND', r, True, 'U')
    shp(2, 'GND', r, True, 'U')
# ---- underside wiring, drawn by hand: CAN 2/3 bus and D- ties on overlay U, USB pairs and header lines on the flap
UB = {'C3H': 10.5, 'C3L': 10.85, 'C2H': 11.2, 'C2L': 11.55}
LU = 0.13
YDM, YDP = 12.35, 12.65


def bump(net, x, yu):
    for l in (1, 2):
        shp(l, net, Point(x, F(yu)).buffer(0.15, 16), True, 'U')


def run(net, pts, w=0.1, l=1):
    seg(l, net, [(x, F(y)) for x, y in pts], w)


XL = {'C3H': 2.4, 'C3L': 2.05, 'C2H': 1.7, 'C2L': 1.35}
XT = {'C0H': 0.4, 'C0L': 0.6, 'C1L': 0.8, 'C1H': 1.0}  # left finger: CAN 0/1 go down to the header
XU = {'C2H': 13.45, 'C2L': 14.05, 'C3H': 14.65, 'C3L': 15.2}  # finger 0: CAN 2/3 come up
for n, y in UB.items():
    i = {'C2H': 1, 'C2L': 2, 'C3L': 9, 'C3H': 10}[n]
    run(n, [(XL[n], y), (XC[3] - 2.75 + 0.5 * i, y)], LU, 2)
    bump(n, XL[n], y)
    for c in XC:
        x = c - 2.75 + 0.5 * i
        run(n, [(x, 4.9), (x, y)])
        bump(n, x, y)
    k = 'C2H C2L C3H C3L'.split().index(n)
    yy = F(5.4 + 0.2 * (3 - k))
    seg(1, n, [(13.3 + 0.2 * k, 6.6), (13.3 + 0.2 * k, yy), (XU[n], yy), (XU[n], F(y))], 0.1)
    bump(n, XU[n], y)
LANE = lambda f, k: round([13.3, 26.1, 39.0][f] + 0.2 * k, 3)


def up(net, f, k, yu, x):
    seg(1, net, [(x, F(yu)), (LANE(f, k), F(yu)), (LANE(f, k), 6.6)], 0.1)


# order at the fingers, left to right: D+ D- of each pair, which is the order of the hub's pins on both of its sides
for p, c in enumerate(XC):
    a, b = f'P{p + 1}_DM', f'P{p + 1}_DP'
    xs = (c - 0.75, c + 0.25)
    xp = c - 0.25
    for x in xs:
        run(a, [(x, 4.9), (x, YDM)])
        bump(a, x, YDM)
    run(a, [(xs[0], YDM), (xs[1], YDM)], LU, 2)
    if p == 3:
        run(b, [(xp, 4.9), (xp, YDP)])
        up(a, 2, 3, YDM, xs[0])
        up(b, 2, 2, YDP, xp)  # port 4 to the finger on its left
    else:  # ports 2,3 to the finger on their right; port 1 passes below port 2 to finger 1
        f, k, yb, ya = ((1, 2, 13.2, 13.45), (1, 0, 12.7, 12.95), (2, 0, 12.7, 12.95))[p]
        run(b, [(xp, 4.9), (xp, yb)])
        up(b, f, k, yb, xp)
        run(a, [(xs[0], YDM), (xs[0], ya)])
        up(a, f, k + 1, ya, xs[0])
    # ground lanes: 0 on the left, 11 on the right of each port; those enclosed by a USB pair hop over it on the overlay
    for s_, x in ((0, c - 2.75), (1, c + 2.75)):
        hop = (s_ == 1 and p < 3) or (s_ == 0 and p in (1, 3))
        x0, x1 = (x - 0.1, x + 1.35) if s_ else (x - 1.35, x + 0.1)
        if p == 0 and s_ == 0:
            x0, x1 = x - 0.1, x + 1.35
        run('GND', [(x, 4.9), (x, 11.9 if hop else 13.0)], 0.25)
        if hop:
            r = R4(x0, F(11.8), x1, F(12.12))
            shp(1, 'GND', r, True, 'U')
            shp(2, 'GND', r, True, 'U')
            shp(2, 'GND', R4(x0, F(11.78), x1, F(13.5)))
        else:
            r = R4(x0, F(13.45), x1, F(13.95))
            shp(1, 'GND', r, True, 'U')
            shp(2, 'GND', r, True, 'U')
            shp(1, 'GND', R4(x0, F(12.8), x1, F(13.95)))
# ---- debug header 2x4 2.54 mm on the underside (SMD header, not fitted); seen from above: column 0 on the right, L row to the rear
JX, JY = 19.1, 22.2
JC = [JX + 2.54 * (k - 1.5) for k in range(4)]  # CAN 0 on the left, L row toward the front
for k in range(4):
    for t, s_ in (('L', -1), ('H', 1)):
        shp(
            1,
            f'C{k}{t}',
            R4(JC[k] - 0.5, F(JY + s_ * 2.525 - 1.35), JC[k] + 0.5, F(JY + s_ * 2.525 + 1.35)),
            True,
            f'J4.{2 * k + (1 if t == "L" else 2)}',
        )
yL, yH = JY - 2.525, JY + 2.525
for j, (n, x) in enumerate(
    (
        ('C3H', XL['C3H']),
        ('C3L', XL['C3L']),
        ('C2H', XL['C2H']),
        ('C2L', XL['C2L']),
        ('C1H', XT['C1H']),
        ('C1L', XT['C1L']),
        ('C0L', XT['C0L']),
        ('C0H', XT['C0H']),
    )
):
    k = int(n[1])
    yr = 16.1 + 0.25 * j
    top = [(x, F(UB[n]))] if k > 1 else [(x, 5.6)]
    end = (
        [(JC[k], F(yr)), (JC[k], F(yL))]
        if n[2] == 'L'
        else [(JC[k] + 1.07, F(yr)), (JC[k] + 1.07, F(yH)), (JC[k], F(yH))]
    )
    if n == 'C0H':
        end = [(JC[0] - 0.85, F(yr)), (JC[0] - 0.85, F(yH)), (JC[0], F(yH))]  # outermost lane, left of the header
    seg(1, n, top + [(x, F(yr))] + end, 0.1)
# ---- CAN 0/1 bus on the top overlay behind the ports, with taps from every port and from the header lanes on the left finger
BUS = {'C1H': 7.25, 'C1L': 7.6, 'C0L': 7.95, 'C0H': 8.3}


def tbump(n, x, y):
    for l in (1, 2):
        shp(l, n, Point(x, y).buffer(0.15, 16), True, 'T')


for n, y in BUS.items():
    i = {'C1H': 1, 'C1L': 2, 'C0L': 9, 'C0H': 10}[n]
    xl = XT[n] + 0.15
    x4 = round(XC[3] - 2.75 + 0.5 * i, 3)
    seg(1, n, [(XT[n], 5.6), (XT[n], y)], 0.1)
    tbump(n, xl, y)
    for q in XC[:3]:
        seg(1, n, [(q - 2.75 + 0.5 * i, 4.9), (q - 2.75 + 0.5 * i, y)], 0.1)
        tbump(n, q - 2.75 + 0.5 * i, y)
    if n[1] == '1':
        seg(2, n, [(xl, y), (x4, y)], 0.1)
        seg(1, n, [(x4, 4.9), (x4, y)], 0.1)
        tbump(n, x4, y)
    else:  # port 4: hop at the port, pass between its VBUS bridge and its switch
        yy, xv = (6.55, 42.8) if n == 'C0L' else (6.75, 43.0)
        seg(1, n, [(x4, 4.9), (x4, 5.3)], 0.1)
        tbump(n, x4, 5.3)
        seg(2, n, [(x4, 5.3), (x4, yy), (xv, yy), (xv, y), (xl, y)], 0.1)
# ---- USB pairs on the top side, drawn straight to the hub (fixed at FIX['U4'], turned so that the host pair faces the rear port)
HX, HY, _ = FIX['U4']
USB = []
for f, side, L in ((1, -1, ('P2_DP', 'P2_DM', 'P1_DP', 'P1_DM')), (2, 1, ('P3_DP', 'P3_DM', 'P4_DP', 'P4_DM'))):
    for k, n in enumerate(L):
        x = LANE(f, k)
        y = HY + (1.4 - 0.4 * k if side < 0 else -1.4 + 0.4 * k)
        USB.append((n, x, y))
        b_ = 0.4
        seg(1, n, [(x, 6.5), (x, y - b_), (x - side * b_, y), (HX + side * 2.2, y)], 0.1)
# ---- supply for the 3.3 V converter: along the front strip on the top overlay, from the VIN bar to the reverse-polarity switch
# (now taken from port switch 1, right next to it)
seg(1, 'VIN', [(12.0, 5.445), (11.765, 5.445), (11.765, 6.9)], 0.17)
seg(1, 'VIN', [(11.765, 6.9), (11.765, 9.6), (7.0, 9.6)], 0.2)


# ---- wires that cross the front strip on the top overlay: each row starts and ends at a joint; rows are nested so that none cross
def hop(n, a, ov, b):
    tbump(n, *a)
    tbump(n, *b)
    seg(2, n, [a] + ov + [b], 0.1)


for n, x in (('SBU11', 4.9), ('SBU12', 6.4)):
    seg(1, n, [(x, 4.9), (x, 8.65)], 0.1)
for n, x in (('IMON1', 9.8), ('EN1', 12.9)):
    seg(1, n, [(x, 6.6), (x, 8.65)], 0.1)
hop('EN1', (12.9, 8.65), [], (25.0, 8.65))
hop('IMON1', (9.8, 8.65), [(12.2, 8.65), (12.55, 9.0), (13.25, 9.0), (13.4, 8.85), (24.25, 8.85)], (24.4, 9.0))
hop(
    'SBU12',
    (6.4, 8.65),
    [(8.9, 8.65), (9.25, 9.0), (12.1, 9.0), (12.3, 9.2), (13.35, 9.2), (13.5, 9.05), (18.6, 9.05)],
    (18.75, 9.2),
)
hop(
    'SBU11',
    (4.9, 8.65),
    [
        (5.5, 8.65),
        (5.85, 9.0),
        (8.9, 9.0),
        (9.1, 9.2),
        (12.0, 9.2),
        (12.2, 9.4),
        (13.45, 9.4),
        (13.6, 9.25),
        (18.05, 9.25),
    ],
    (18.2, 9.4),
)
seg(
    1,
    'SBU41',
    [(43.45, 4.9), (43.45, 6.6), (43.36, 6.7), (43.36, 7.8), (43.21, 7.95), (40.1, 7.95), (39.95, 8.1), (39.95, 8.65)],
    0.1,
)
hop('SBU41', (39.95, 8.65), [], (32.6, 8.65))
seg(
    1,
    'SBU42',
    [
        (44.95, 4.9),
        (44.95, 6.8),
        (44.8, 6.95),
        (43.72, 6.95),
        (43.57, 7.1),
        (43.57, 8.0),
        (43.42, 8.15),
        (40.45, 8.15),
        (40.3, 8.3),
        (40.3, 9.0),
    ],
    0.1,
)
hop('SBU42', (40.3, 9.0), [], (33.6, 9.0))
seg(
    1,
    'EN4',
    [(44.2, 7.75), (43.9, 7.75), (43.78, 7.87), (43.78, 8.2), (43.63, 8.35), (41.15, 8.35), (41.0, 8.5), (41.0, 8.65)],
    0.1,
)
hop('EN4', (41.0, 8.65), [(41.0, 9.2), (40.85, 9.35)], (36.9, 9.35))
seg(1, 'IMON4', [(46.3, 8.27), (47.05, 8.27), (47.4, 8.6), (47.8, 8.6)], 0.1)
hop('IMON4', (47.05, 8.27), [(47.05, 10.2), (41.3, 10.2), (41.0, 9.9)], (37.6, 9.9))
seg(1, 'EN3', [(38.6, 6.6), (38.6, 6.95), (38.15, 7.4), (38.15, 8.9)], 0.1)
seg(
    1, 'GND', [(44.2, 8.72), (41.6, 8.72), (41.25, 9.07), (41.0, 9.2), (40.2, 9.9), (40.2, 13.0)], 0.15
)  # ground of port switch 4 and its capacitor
seg(
    1,
    'GND',
    [
        (47.0, 5.0),
        (47.0, 6.7),
        (47.9, 7.6),
        (48.27, 7.6),
        (48.42, 7.75),
        (48.42, 9.1),
        (48.27, 9.25),
        (47.1, 9.25),
        (46.75, 8.9),
        (46.4, 8.73),
    ],
    0.12,
)
# ---- host USB pair: the hub has D- and D+ the other way round, so D+ hops over D-
seg(1, 'HOST_DM', [(29.45, 27.4), (29.45, 26.2), (31.75, 23.9), (32.65, 23.9), (33.0, 23.55), (33.0, 23.1)], 0.1)
seg(1, 'HOST_DP', [(28.95, 27.4), (28.95, 26.5)], 0.1)
hop('HOST_DP', (28.95, 26.5), [(29.6, 26.5), (30.25, 25.85)], (30.3, 25.85))
seg(1, 'HOST_DP', [(30.3, 25.85), (32.05, 24.1), (33.2, 24.1), (33.4, 23.9), (33.4, 23.1)], 0.1)
# ---- 24 MHz from the oscillator beside the hub to the MCU: over the USB lines, then along the street above the MCU
hop(
    'CLK24',
    (34.0, 24.2),
    [(29.6, 24.2), (29.4, 24.0), (29.4, 22.2), (29.2, 22.0), (15.7, 22.0), (15.55, 22.15)],
    (15.55, 26.85),
)
# the card socket (1.42 high) sits in a pocket 0.36 below the rest of the board; the flex slopes down over 0.75 mm: no parts and no joints there
SLOPE = [R4(0, 19.35, 13.75, 20.1), R4(13.0, 19.35, 13.75, D)]
STREET = [
    R4(0, 19.2, 13.9, 20.15),
    R4(13.2, 21.5, 25.2, 23.1),
    R4(24.2, 21.5, 25.0, 27.6),
    R4(13.2, 20.0, 15.6, D),
    R4(45.8, 15.0, W, D),
]  # no loose parts here: room for the overlay, and the closed right-hand corner
# ---- outline (flat pattern)
RAMPE, RAMPR, SLIT = (
    5.05,
    4.85,
    0.4,
)  # the tongues drop to the low floor between 4.45 and 5.05 from their tips; the slits beside them reach just as far


def pocket(c, front=True):
    q = []
    for a, b in ((-HALF, -TW), (TW, HALF)):
        q.append(R4(c + a, F(4.55), c + b, 4.55) if front else R4(c + a, D - 4.55, c + b, RR(D - 4.55)))
        x = c - TW - SLIT if a < 0 else c + TW
        q.append(R4(x, 4.5, x + SLIT, RAMPE) if front else R4(x, D - RAMPR, x + SLIT, D - 4.5))
    return q


OUT = UU(
    [
        R4(0, 0, W, D),
        R4(0, F(18.4), XSPLIT, 0),
        R4(14.05, F(FE_L), 24.35, F(14.9)),
        R4(0, F(FE_R), W, 0),
        R4(XH - TW, D, W, RR(RE)),
    ]
)
OUT = OUT.difference(UU([q for c in XC for q in pocket(c)] + pocket(XH, False)))
OUT = OUT.difference(
    __import__('shapely.geometry').geometry.Polygon(
        [(13.0, 20.1), (13.0, 19.82), (13.12, 19.70), (13.75, 19.70), (13.75, 20.1)]
    )
)  # relief cut where the two slopes of the card pocket meet
OUT = OUT.difference(UU(SLOTS)).difference(
    R4(XDC - NOTCH - 1.4, D - 0.0, XDC + NOTCH + 1.4, RR(RE) - (-0))
)  # underside is open below the DC jack
FOLDS = [(F(YS), YS), (D - YS, RR(YS if False else D - YS))]
YCH = float(os.environ.get('CHAN', '10.0'))  # crossing channel between ports and parts: y 7.2..YCH
# ---- keep-outs for loose parts (top side)
KEEP = (
    [R4(0, 0, W, 4.95)]
    + [R4(c - 3.3, 4.9, c + 3.3, 7.2) for c in XC]
    + [
        R4(0, 4.9, 40.4, YCH),
        R4(40.4, 4.9, XC[3] + 4, 7.2),
        R4(XH - HALF - 0.4, D - 7.0, XH + HALF + 0.4, D),
        R4(XDC - 7.4, YN - 1.1, W, D),
        R4(XDC - 9.3, D - 3.2, W, D),
        R4(XDC - 2.6, 11.8, XDC + 2.6, YN),
        R4(40.4, 9.9, W, 12.0),
        R4(48.5, 0, W, 12.0),
    ]
)
for i in range(3):
    FIX[f'C{11 + i}'] = (XE[i] + 0.55, 5.95, 270)
FIX['C14'] = (42.45, 9.3, 0)
for q in placed_pads('C14', *FIX['C14']):
    if q['net'] == 'VIN':
        shp(1, 'VIN', R4(q['x'] - 0.25, 9.25, q['x'] + 0.25, 10.05))
if __name__ == '__main__':
    print('outline', OUT.geom_type, OUT.bounds, 'area', round(OUT.area), 'valid', OUT.is_valid)
    bad = 0
    for l in (1, 2):
        A = [s for s in S if s['layer'] == l]
        for i, a in enumerate(A):
            for b in A[:i]:
                if a['net'] != b['net']:
                    d = a['poly'].distance(b['poly'])
                    if d < 0.0999:
                        bad += 1
                        print(
                            'close',
                            l,
                            a['net'],
                            a['tag'],
                            b['net'],
                            b['tag'],
                            round(d, 3),
                            [round(v, 2) for v in a['poly'].bounds],
                        )
    for s in S:
        if s['layer'] == 1:
            e = s['poly'].difference(OUT.buffer(-0.195)).area
            if e > 1e-3:
                bad += 1
                print('edge', s['net'], s['tag'], [round(v, 2) for v in s['poly'].bounds], round(e, 3))
    pp = [q for r, f in FIX.items() for q in placed_pads(r, *f)]
    for q in pp:
        b = R4(q['x'] - q['w'] / 2, q['y'] - q['h'] / 2, q['x'] + q['w'] / 2, q['y'] + q['h'] / 2)
        for s in S:
            if s['layer'] == 1 and s['net'] != q['net'] and b.distance(s['poly']) < 0.15:
                bad += 1
                print('pad', q['ref'], q['num'], q['net'], 'vs', s['net'], s['tag'], round(b.distance(s['poly']), 3))
        if not OUT.buffer(-0.25).contains(b):
            bad += 1
            print('pad off', q['ref'], q['num'], [round(v, 2) for v in b.bounds])
    print(len(S), 'shapes; problems', bad)
