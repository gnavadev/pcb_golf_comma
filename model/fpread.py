"""Read .kicad_mod files into plain pad rectangles (local mm, KiCad axes)."""

import re, math, os

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hardware', 'lib', 'source.pretty')


def parse(s):
    tok = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', s)
    st = [[]]
    for t in tok:
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(t[1:-1] if t[0] == '"' else t)
    return st[0][0]


def get(x, k):
    return [e for e in x if isinstance(e, list) and e and e[0] == k]


def pads(name):
    """-> list of dict(num,kind,x,y,w,h) ; custom pads become several rects with the same num"""
    t = parse(open(os.path.join(LIB, name + '.kicad_mod')).read())
    out = []
    for p in get(t, 'pad'):
        num, kind, shape = p[1], p[2], p[3]
        at = [float(v) for v in get(p, 'at')[0][1:]]
        sz = [float(v) for v in get(p, 'size')[0][1:3]]
        rot = round((at[2] if len(at) > 2 else 0)) % 180
        if not any('Cu' in l for l in get(p, 'layers')[0][1:]):
            continue
        w, h = sz if rot == 0 else sz[::-1]
        if shape == 'custom':
            for g in get(p, 'primitives')[0][1:]:
                if g[0] != 'gr_poly':
                    continue
                pts = [(float(a[1]), float(a[2])) for a in get(g, 'pts')[0][1:]]
                wd = float(get(g, 'width')[0][1]) / 2
                xs = sorted({round(a, 2) for a, _ in pts})
                ys = sorted({round(b, 2) for _, b in pts})

                # slab decomposition of the rectilinear outline
                def inside(x, y):
                    c = False
                    for i in range(len(pts)):
                        (x1, y1), (x2, y2) = pts[i - 1], pts[i]
                        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                            c = not c
                    return c

                for ya, yb in zip(ys, ys[1:]):
                    if yb - ya < 0.02:
                        continue
                    r = [
                        (xa, xb)
                        for xa, xb in zip(xs, xs[1:])
                        if xb - xa > 0.02 and inside((xa + xb) / 2, (ya + yb) / 2)
                    ]
                    if r:
                        xa, xb = r[0][0], r[-1][1]
                        out.append(
                            dict(
                                num=num,
                                kind=kind,
                                x=at[0] + (xa + xb) / 2,
                                y=at[1] + (ya + yb) / 2,
                                w=xb - xa + 2 * wd,
                                h=yb - ya + 2 * wd,
                            )
                        )
            continue
        out.append(dict(num=num, kind=kind, x=at[0], y=at[1], w=w, h=h))
    return out


if __name__ == '__main__':
    import sys

    for n in sys.argv[1:]:
        q = pads(n)
        print(
            n,
            len(q),
            'bbox',
            round(min(p['x'] - p['w'] / 2 for p in q), 2),
            round(max(p['x'] + p['w'] / 2 for p in q), 2),
            round(min(p['y'] - p['h'] / 2 for p in q), 2),
            round(max(p['y'] + p['h'] / 2 for p in q), 2),
        )
