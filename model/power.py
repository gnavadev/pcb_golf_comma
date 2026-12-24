"""Voltage drop and heating of the power nets, solved on the real KiCad copper (0.1 mm grid) of all three boards together.
usage: power.py copper.json net amps_per_port"""

import sys, json, numpy as np, shapely
from shapely.geometry import Polygon
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

C = json.load(open(sys.argv[1]))
net = sys.argv[2]
A = float(sys.argv[3])
h = 0.1
RS = 1.72e-5 / 0.018 * 1.2  # ohm per square: 18 um copper, 60 C (+16 %) and etching loss
idx = 0
R = []
K = []
G = []
node = {}
cells = []
for bn, b in C['boards'].items():
    names = [n for n in b['cu'] if n == net or n.rsplit('_', 1)[0] == net and n.rsplit('_', 1)[-1].isdigit()]
    if not names:
        continue
    g = shapely.unary_union([Polygon(p[0], p[1]).buffer(0) for n in names for p in b['cu'][n]])
    shapely.prepare(g)
    x0, y0, x1, y1 = g.bounds
    nx = int((x1 - x0) / h) + 2
    ny = int((y1 - y0) / h) + 2
    X, Y = np.meshgrid(x0 + h * np.arange(nx), y0 + h * np.arange(ny))
    m = shapely.contains_xy(g, X, Y)
    I = -np.ones(m.shape, int)
    I[m] = np.arange(m.sum()) + idx
    for a, c in ((I[:, :-1], I[:, 1:]), (I[:-1], I[1:])):
        o = (a >= 0) & (c >= 0)
        R += list(a[o])
        K += list(c[o])
        G += [1 / RS] * int(o.sum())
    node[bn] = (x0, y0, I)
    cells.append((bn, X[m], Y[m], idx))
    idx += int(m.sum())


def near(bn, x, y, w, hh):
    x0, y0, I = node[bn]
    a, b = int(np.ceil((x - w / 2 - x0) / h)), int(np.floor((x + w / 2 - x0) / h))
    c, d = int(np.ceil((y - hh / 2 - y0) / h)), int(np.floor((y + hh / 2 - y0) / h))
    q = I[max(c, 0) : d + 1, max(a, 0) : b + 1].ravel()
    return q[q >= 0]


def tie(p, q, r):  # spread a joint over the cells of both sides
    n = max(len(p), len(q))
    if not len(p) or not len(q):
        print('joint without copper')
        return
    for i in range(n):
        R.append(p[i % len(p)])
        K.append(q[i % len(q)])
        G.append(1 / (r * n))


for j in C['joints']:
    if j['net'] == net and j['board'] in node:
        tie(near('main', *j['main']), near(j['board'], *j['over']), 2e-4)
src = np.zeros(idx)
fix = []
loads = []
for t in C['terminals']:
    if t['net'] != net:
        continue
    q = near('main', *t['box'])
    if not len(q):
        print('terminal without copper', t)
        continue
    if t['kind'] == 'ref':
        fix += list(q)
    else:
        src[q] += t['share'] * A / len(q)
        loads.append((t['name'], q))
R = np.array(R + K)
K = np.array(K + list(R[: len(K)]))
G = np.array(G + G)
L = coo_matrix((-G, (R, K)), shape=(idx, idx)).tocsr()
L = L - coo_matrix((np.asarray(L.sum(1)).ravel(), (range(idx), range(idx))), shape=(idx, idx)).tocsr()
fix = np.array(sorted(set(fix)))
big = np.zeros(idx)
big[fix] = 1e6
M = L + coo_matrix((big + 1e-12, (range(idx), range(idx))), shape=(idx, idx)).tocsr()
v = spsolve(M.tocsc(), src)
P = float(v @ src)
print(f'{net}: {A} A per port, {src.sum():.1f} A in all; copper cells {idx}; loss {P:.2f} W')
d = {}
for n, q in loads:
    d.setdefault(n, []).append(v[q].mean())
for n, x in d.items():
    print(f'   drop to {n}: {1000 * np.mean(x):.0f} mV')
o = np.abs(v[R] - v[K]) * G
J = np.zeros(idx)
np.maximum.at(J, R, o)  # current through a cell side, A per 0.1 mm
for bn, X, Y, i0 in cells:
    q = J[i0 : i0 + len(X)] / h
    k = np.argsort(-q)[:4000]
    seen = []
    for i in k:
        if all(abs(X[i] - a) + abs(Y[i] - b) > 2.5 for a, b, _ in seen):
            seen.append((X[i], Y[i], q[i]))
        if len(seen) >= 5:
            break
    print(
        '  ', bn, 'highest current per mm width:', ', '.join(f'{c:.1f} A/mm at ({a:.1f},{b:.1f})' for a, b, c in seen)
    )
