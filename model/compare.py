"""Step 2: compare architectures by measured envelope.
Each layout is a set of placed envelopes (mm) taken from part drawings / STEP measurements.
Reports bounding box, score, clashes and how full the component faces are."""

from itertools import combinations

USED = 268  # mm2 of courtyards for the reduced circuit without connectors
# part envelopes (w,d,h)
QT = (8.94, 8.10, 3.16 + 0.60)  # SHOU HAN TYPE-C 24P QT, legs 0.60 under the board face
JJ = (12.0, 8.17, 3.14)  # JAE DX07B024JJ1 mid-mount incl. side legs (body 8.94)
SD = (11.95, 11.4, 1.42)
SEAL = 0.25


def run(name, boxes, faces, note):
    lo = [min(b[1 + 2 * i] for b in boxes) for i in range(3)]
    hi = [max(b[2 + 2 * i] for b in boxes) for i in range(3)]
    d = [h - l for l, h in zip(lo, hi)]
    v = d[0] * d[1] * d[2]
    cl = [
        (a[0], b[0])
        for a, b in combinations(boxes, 2)
        if all(min(a[2 + 2 * i], b[2 + 2 * i]) - max(a[1 + 2 * i], b[1 + 2 * i]) > 1e-6 for i in range(3))
    ]
    print(
        f'{name:34s} {d[0]:6.2f} x {d[1]:6.2f} x {d[2]:5.2f} = {v:7.1f} mm3  score {v + 5000:7.1f} {"OK " if v + 5000 < 7999 else "OUT"}  fill {USED / faces * 100:4.0f}%  clashes {cl or "none"}  {note}'
    )


def bx(n, x, y, z, s):
    return (n, x, x + s[0], y, y + s[1], z, z + s[2])


# A. flat board, real top-mount receptacles, 2 front + 2 back, two facing component levels
def recept(nm, S, L, W, x0):
    b = [bx(f'P{i}', x0[i % 2], 0 if i < 2 else L - S[1], 0, S) for i in range(4)]
    b += [bx('SD', 0, S[1] + 0.3, 0.2, (11.4, 11.95, 1.42)), bx('host', W - S[1], S[1] + 0.3, 0, (S[1], S[0], S[2]))]
    y = S[1] + 0.3 + max(11.95, S[0]) + 0.3
    b += [
        bx('DC', W - 10.5, y, 0.3, (10.5, 5.9, 2.0)),
        bx('board', 0, 0.0, 0.0, (W, 0.01, 0.01)),
        bx('boardend', W - 0.01, L - 0.01, 0, (0.01, 0.01, S[2])),
    ]
    faces = 2 * (L - 2 * S[1]) * W - 11.4 * 11.95 - 2 * S[0] * S[1] - 2 * 10.5 * 5.9
    return b, faces


for nm, S, L in (('A1 real QT receptacles, L=34.5', QT, 34.5), ('A2 real JAE mid-mount, L=36', JJ, 36.0)):
    W = 12.85 + S[0]
    b, f = recept(nm, S, L, W, (0, 12.85))
    run(nm, b, f, 'two crowded levels facing each other')
# B. four real receptacles in one row
W = 38.55 + 8.94
D = 8.1 + 0.3 + 11.4
run(
    'B  real QT in one row',
    [bx(f'P{i}', 12.85 * i, 0, 0, QT) for i in range(4)] + [bx('SD', 10, 8.4, 0.7, SD), bx('host', 0, D - 8.1, 0, QT)],
    2 * (W * 11.7) - 136 - 2 * 72 - 2 * 62,
    '',
)
# C. 2x2 stack of folded tongues, accordion flex (first idea)
run('C  2x2 folded tongues, accordion', [bx('body', 0, 0, 0, (19.55, 18.65, 7.73))], 700, '5 folds, 3 levels')
# D. flat board, four folded tongues in one row, in-plane guide fingers
for D in (22.0, 24.0, 26.0):
    W = 38.55 + 2 * 5.25
    b = [bx(f'P{i}', 5.25 - 3.345 + 12.85 * i, 1.75, 0, (6.69, 4.45, 0.70)) for i in range(4)]
    b += [
        bx('board', 0, 6.2, 0.3, (W, D - 6.2 - 6.2, 0.4)),
        bx('host', 5.25 - 3.345, D - 6.2, 0, (6.69, 4.45, 0.7)),
        bx('SD', 12, D - 11.4, 0.75, SD),
        bx('DCpin', 42, D - 13, 0.0, (2.0, 12, 2.0)),
        bx('buck', 30, 10, 0.75, (3.0, 2.8, 1.5)),
        bx('fingers', 0, 0, 0.3, (1, 6.2, 0.4)),
    ]
    b += [bx('rear', 30, D - 6.2, 0.3, (5, 6.2, 0.4))]
    f = W * (D - 6.2) - 136 - 8.5 * 6.2 - 5.9 * 8.3 - 2 * 5 + 3 * 4.35 * 6.2
    b = [q for q in b if q[0] not in ('x',)]
    run(f'D  flat row of folded tongues D={D:.0f}', b, f, 'one level, one fold line')
