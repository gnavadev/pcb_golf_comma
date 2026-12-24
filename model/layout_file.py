"""Read a layout file: placed parts (P), wires (W) and flipped jumpers (F)."""


def readst(f):
    pl = {}
    cur = None
    W_ = []
    Fl = []
    for l in open(f):
        t = l.split()
        if not t or t[0] == '#':
            continue
        if t[0] == 'P':
            cur = t[1]
            pl[cur] = dict(x=float(t[2]), y=float(t[3]), r=int(t[4]), nets=[])
        elif t[0] == 'W':
            W_.append(
                (
                    t[1],
                    float(t[2]),
                    [(int(t[4 + 3 * i]), float(t[5 + 3 * i]), float(t[6 + 3 * i])) for i in range(int(t[3]))],
                )
            )
        elif t[0] == 'F':
            Fl.append((t[1], int(t[2])))
        else:
            pl[cur]['nets'].append(t[1] if t[1] != '-' else '')
    return pl, W_, Fl
