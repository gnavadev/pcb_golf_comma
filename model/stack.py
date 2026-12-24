"""Height proof of the low-floor assembly: every zone, bottom to top, against the box height (mm). z=0 is the lowest face.
Only the USB tongues stand on the full core; the rest of the board lies on one 0.2 mm steel sheet, the card socket directly on the floor."""

from copper import *

H = float(os.environ.get('H', '1.545'))
PI, CU, CV, AD, SO = (
    0.025,
    0.018,
    0.0275,
    0.03,
    0.03,
)  # polyimide, copper, coverlay, thin tape, solder under a part (thicker than the coverlay the body rests on)
FX = PI + CU + CV
bad = 0


def zone(name, L, room=None, low=None):
    global bad
    z = 0
    print(f'\n{name}')
    for n, t in L:
        print(f'   {z:6.3f} .. {z + t:6.3f}  {n}')
        z += t
    lim = H if room is None else room
    ok = z <= lim + 1e-6 and (low is None or z >= low)
    bad += not ok
    print(f'   top {z:.3f}  limit {lim:.3f}  spare {lim - z:+.3f}  {"ok" if ok else "PROBLEM"}')
    return z


low = zone(
    'Board zone, lowest level: under-overlay, flap, steel',
    [('overlay under', FX), ('gap', 0.02), ('flap', FX), ('tape', AD), ('steel sheet A', 0.20), ('tape', AD)],
    ZLOW + 1e-9,
)
zone(
    'Fingers between the ports: flap, filler, steel',
    [('flap', FX), ('tape', AD), ('polyimide filler', 0.09), ('steel sheet A', 0.20), ('tape', AD)],
    ZLOW + 1e-9,
)
zone(
    'USB tongue core between the two flex layers (must be close to %.2f)' % CORE,
    [
        ('tape', AD),
        ('polyimide filler', 0.09),
        ('steel sheet A', 0.20),
        ('tape', AD),
        ('steel B, tongues only', 0.20),
        ('tape', AD),
    ],
    CORE + 1e-9,
    CORE - 0.03,
)
zone(
    'USB tongue over the contacts (USB-C: 0.70 +-0.05)',
    [('contact copper', CU), ('polyimide', PI), ('core', CORE), ('polyimide', PI), ('contact copper', CU)],
    0.75,
    0.65,
)
ZC = ZLOW + PI + CU
print(
    f'\nParts on the board zone, copper top {ZC:.3f}, solder {SO}. Heights are the largest value of the data sheet or 3D model available; not all come from a data sheet'
)
PARTS = [
    ('MCU U1', 0.65),
    ('hub U4', 0.90),
    ('eFuse U5-U8', 1.00),
    ('CAN U9-U12', 1.00),
    ('port expander U13/U14', 1.00),
    ('ADC U15/U16', 0.80),
    ('regulator U2', 0.80),
    ('inductor L1 (1.0 mm type)', 1.00),
    ('clamp D1', 1.00),
    ('PFET Q1', 0.65),
    ('oscillator Y1', 0.80),
    ('LED WS2812B-2020', 0.90),
    ('button SW1 KXT3', 0.65),
    ('0603 capacitors', 0.95),
    ('0402 capacitors', 0.70),
    ('0402 resistors', 0.40),
]
for n, h in PARTS:
    z = ZC + SO + h
    ok = z <= H + 1e-6
    bad += not ok
    print(f'   {n:32s} {h:.2f} -> {z:.3f}  spare {H - z:+.3f} {"" if ok else "TOO HIGH"}')
z = PI + CU + SO + 1.471
ok = z <= H + 1e-6
bad += not ok
print(
    f'   card socket 1.42 plus its 0.05 feet, on the flex on the floor -> {z:.3f}  spare {H - z:+.3f} {"" if ok else "TOO HIGH"}'
)
for n, d in (('spring pins Mill-Max 0985, widest 1.092 +0.051', 1.143), ('DC centre pin 2.0 mm with two flats', 1.545)):
    lo, hi = ZDC - d / 2, ZDC + d / 2
    ok = lo >= -1e-6 and hi <= H + 1e-6
    bad += not ok
    print(f'   {n}: {lo:.3f} .. {hi:.3f} {"ok" if ok else "OUTSIDE"}')
lo = ZC + SO
ok = lo + 0.64 <= H and lo < ZDC < lo + 0.64
bad += not ok
print(f'   brass strip at the barrel: {lo:.3f} .. {lo + 0.64:.3f}, barrel axis {ZDC} {"ok" if ok else "PROBLEM"}')
pocket = R4(-1, 19.35, 13.75, D + 1)
u = [
    s['net']
    for s in S
    if s['poly'].bounds[3] < -0.2 and s['layer'] == 1 and s['poly'].intersects(R4(-1, F(D + 1), 13.75, F(19.35)))
]
fl = OUT.intersection(R4(-1, F(D + 1), 13.75, F(19.35))).area
print('   flap under the card pocket: %.2f mm2, copper' % fl, u, 'ok' if fl < 0.01 else 'PROBLEM')
bad += fl >= 0.01
print('\nRESULT:', 'FITS in %.2f' % H if not bad else f'{bad} PROBLEMS')
