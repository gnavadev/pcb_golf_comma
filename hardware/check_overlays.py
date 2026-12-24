"""Lay both overlays copper side down on the main board (from the three .kicad_pcb files only) and compare every joint."""

import pcbnew, os, sys

H = os.path.dirname(os.path.abspath(__file__))
mm = pcbnew.ToMM
bad = 0


def pads(b, ref):
    return [
        (
            d.GetNumber(),
            mm(d.GetPosition().x) - 60,
            mm(d.GetPosition().y) - 60,
            d.GetNetname(),
            mm(d.GetBoundingBox().GetWidth()),
            mm(d.GetBoundingBox().GetHeight()),
        )
        for f in b.GetFootprints()
        if f.GetReference() == ref
        for d in f.Pads()
    ]


M = pcbnew.LoadBoard(H + '/main/main.kicad_pcb')
W = 51.45
D = 32.3
YS = 0.3705
ARC = 3.14159265 * 0.33525
fold = lambda y: (
    y if y < D else (2 * YS - ARC) - (2 * (D - YS) + ARC - y)
)  # pads on the rear flap reach the lower overlay only after folding: where they end up, in front flap coordinates
for ref, n in (('OV1', 'overlay_top'), ('OV2', 'overlay_under')):
    O = pcbnew.LoadBoard(f'{H}/{n}/{n}.kicad_pcb')
    a = [(n_, x, fold(y), *r) for n_, x, y, *r in pads(M, ref)]
    o = pads(O, 'J1')
    left = list(a)
    worst = 0
    k = 0
    for num, x, y, net, w, h in o:
        q = min(left, key=lambda q: abs(q[1] - (W - x)) + abs(q[2] - y))
        d = max(abs(q[1] - (W - x)), abs(q[2] - y))
        left.remove(q)
        worst = max(worst, d)
        base = net.rsplit('_', 1)[0] if net.rsplit('_', 1)[-1].isdigit() else net
        ok = d < 0.011 and q[0] == num and q[3] in (net, base)
        bad += not ok
        k += ok
        if not ok:
            print('  WRONG', n, num, net, (round(x, 2), round(y, 2)), 'lies on', q)
    print(
        f'{n}: {k} of {len(a)} joints meet the right pad face down, largest offset {worst:.3f} mm, {len(left)} left over'
    )
    bad += len(left)
print('OVERLAYS', 'ok' if not bad else f'{bad} WRONG')
