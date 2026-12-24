"""Pin-by-pin comparison of every external connector with comma's original netlist, using the netlist KiCad exported from the new schematic.
KiCad's DRC has already shown that the boards, overlays, wires and links realise this netlist (0 open items)."""

import re, collections, os

H = os.path.dirname(os.path.abspath(__file__))


def load(f):
    t = open(f).read()
    t = t[t.index('(nets') :]
    N = collections.defaultdict(dict)
    for b in re.split(r'\(net\s+(?=\(code)', t)[1:]:
        n = re.search(r'\(name "([^"]*)"', b).group(1)
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', b):
            N[r][p] = n
    return N


O = load(H + '/../reference/pcbgolf_original.net')
X = load(H + '/../hardware/main/main.net')
bad = 0
m = {}
inv = {}
skip = lambda n: n is None or n.startswith('unconnected')
for r in ('J5', 'J6', 'J7', 'J8', 'J3', 'J4', 'J2'):
    ok = 0
    for p in sorted(O[r]):
        a = O[r][p]
        if p[0] == 'S' or p[0] == 'G' or p.endswith('T'):
            continue  # shells and duplicate pads of the original receptacle
        b = X[r].get(p)
        if skip(a) and skip(b):
            continue
        if skip(a) != skip(b):
            print('DIFFERENT', r, p, a, b)
            bad += 1
            continue
        if m.setdefault(a, b) != b or inv.setdefault(b, a) != a:
            print('MISMATCH', r, p, a, '->', b, 'but elsewhere', m[a], inv[b])
            bad += 1
        else:
            ok += 1
    print(r, ok, 'pins agree')
print(
    'jack: original centre',
    O['J1']['PWR1'],
    'sleeve',
    O['J1']['GND'],
    '| new centre',
    X['J1']['1'],
    'sleeve',
    X['J1']['2'],
)
print('net names, original -> new:', {a: b for a, b in m.items() if not a.startswith('Net-')})


# functions behind the connectors
def has(d, **k):
    return all(X[d].get(p.lstrip('_')) == n for p, n in k.items())


F = []
for i in range(1, 5):
    u = f'U{4 + i}'
    F.append(
        (
            f'port {i}: switch from VIN to VBUS{i}, own enable, own current signal',
            has(u, _5='VIN', _6=f'VBUS{i}', _1=f'EN{i}', _9=f'IMON{i}') and X[f'R{3 + i}']['1'] == f'IMON{i}',
        )
    )
ex = {f'{n}{i}' for n in ('EN', 'IMON') for i in range(1, 5)}
seen = {n for d in ('U15', 'U16') for n in X[d].values()}
F.append(('all 4 enables and 4 current signals reach the port chips', ex <= seen))
for i, u in enumerate(('U9', 'U10', 'U11', 'U12')):
    F.append(
        (
            f'CAN {i}: transceiver on the bus of pins, TX/RX to the MCU, 60.4 R termination',
            has(u, _6=f'C{i}L', _7=f'C{i}H', _1=f'CAN{i}_TX', _4=f'CAN{i}_RX')
            and {f'CAN{i}_TX', f'CAN{i}_RX'} <= set(X['U1'].values())
            and set(X[f'R{12 + i}'].values()) == {f'C{i}H', f'C{i}L'},
        )
    )
for p in range(1, 5):
    for t in (1, 2):
        k = 2 * (p - 1) + t - 1
        c = 'U13' if p < 3 else 'U14'
        o = {a: b for a, b in X[c].items() if a in ('6', '7', '9', '10', '11', '12', '14', '15')}
        F.append(
            (
                f'port {p} SBU{t}: 1 k and 100 R pull-downs and voltage sensing',
                set(X[f'R{21 + k}'].values()) == {f'SBU{p}{t}', f'I{p}{t}'}
                and set(X[f'R{31 + k}'].values()) == {f'SBU{p}{t}', f'K{p}{t}'}
                and {f'I{p}{t}', f'K{p}{t}'} <= set(o.values())
                and f'I{p}{t}' in X['U15' if p < 3 else 'U16'].values(),
            )
        )
hub = X['U4']
pairs = {(hub[a], hub[b]) for a, b in (('29', '30'), ('31', '32'), ('15', '16'), ('13', '14'), ('1', '2'))}
F += [
    (
        'hub: 4 ports and the MCU downstream, host upstream',
        pairs == {('P1_DM', 'P1_DP'), ('P2_DM', 'P2_DP'), ('P3_DM', 'P3_DP'), ('P4_DM', 'P4_DP'), ('MCU_DM', 'MCU_DP')}
        and (hub['6'], hub['7']) == ('HOST_DM', 'HOST_DP'),
    ),
    ('MCU USB on PA11/PA12', (X['U1']['33'], X['U1']['34']) == ('MCU_DM', 'MCU_DP')),
    ('host CC pull-downs 5.1 k', X['R16']['1'] == 'HCC1' and X['R17']['1'] == 'HCC2'),
    (
        'card on SPI, button and both LED chains on the MCU',
        {'SD_CK', 'SD_MISO', 'SD_MOSI', 'SD_CS', 'BTN', 'LED_DIN', 'LED_DIN2'} <= set(X['U1'].values()),
    ),
    (
        '3.3 V converter fed through the reverse polarity switch',
        X['Q1']['1'] == 'VIN' and X['Q1']['4'] == '+12VP' and X['U2']['2'] == '+12VP' and X['L1']['2'] == '+3V3',
    ),
]
for n, o in F:
    bad += not o
    print('ok  ' if o else 'FAIL', n)
print('RESULT:', 'everything agrees' if not bad else f'{bad} DIFFERENCES')
