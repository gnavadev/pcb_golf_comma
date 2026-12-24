"""Schematics of the main board (7 sheets) and of the two overlays, written from main/board.json. Plain python."""

import json, os, uuid, glob, re

H = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(H + '/main/board.json'))
BOM = json.load(open(H + '/bom.json')) if os.path.exists(H + '/bom.json') else {}
NS = uuid.UUID('6f1d3c1e-0000-4000-8000-000000000001')
uid = lambda *a: str(uuid.uuid5(NS, '/'.join(map(str, a))))
G = 2.54
gr = lambda v: round(v / 1.27) * 1.27
# ------------------------------------------------------------------ symbols: name -> (prefix, left pins, right pins, half width); pin = (number, name, type)
I, O_, B, PI, PO, PA, OC = 'input', 'output', 'bidirectional', 'power_in', 'power_out', 'passive', 'open_collector'


def mcu():
    f = glob.glob(
        os.path.expanduser(
            '~/.local/share/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/*/files/symbols/MCU_ST_STM32G4.kicad_sym'
        )
    )[0]
    t = open(f).read()
    i = t.find('\t(symbol "STM32G473CEUx"')
    j = t.find('\n\t(symbol "', i + 5)
    b = t[i:j]
    m = re.search(r'\(extends "([^"]+)"', b)
    if m:
        i = t.find(f'\t(symbol "{m.group(1)}"')
        j = t.find('\n\t(symbol "', i + 5)
        b = t[i:j]
    return {n: a for _, a, n in re.findall(r'\(pin (\w+) \w+.*?\(name "([^"]*)".*?\(number "([^"]*)"', b, re.S)}


MC = mcu()
m = lambda *n: [(str(k), MC[str(k)], PI if MC[str(k)][:1] == 'V' else PA if k == 32 else B) if k else None for k in n]
usb = lambda full: (
    [(k, k + n, PA) for k, n in (('A4', ' VBUS'), ('A9', ' VBUS'), ('B4', ' VBUS'), ('B9', ' VBUS'))]
    + [None]
    + [(k, k + n, PA) for k, n in (('A6', ' D+'), ('B6', ' D+'), ('A7', ' D-'), ('B7', ' D-'))]
    + [None]
    + [(k, k + ' GND', PA) for k in ('A1', 'A12', 'B1', 'B12')]
)
SYM = {
    'STM32G473CEU6': (
        'U',
        m(1, 20, 21, 23, 35, 48, 0, 7, 5, 0, 13, 14, 15, 10, 8, 11, 0, 40, 45, 29, 0, 33, 34, 0, 49),
        m(
            46,
            47,
            0,
            30,
            38,
            0,
            43,
            44,
            0,
            41,
            42,
            0,
            36,
            37,
            0,
            32,
            0,
            2,
            3,
            4,
            6,
            9,
            12,
            16,
            17,
            18,
            19,
            22,
            24,
            25,
            26,
            27,
            28,
            31,
            39,
        ),
        17.78,
    ),
    'TPS62162DSGR': (
        'U',
        [('2', 'VIN', PI), ('3', 'EN', I), None, ('1', 'PGND', PI), ('4', 'AGND', PI), ('9', 'EP', PI)],
        [('6', 'VOS', I), None, ('7', 'SW', O_), ('8', 'PG', OC), None, ('5', 'FB', I)],
        8.89,
    ),
    'CH338F': (
        'U',
        [
            ('5', 'VDD33', PI),
            ('19', 'VDD33', PI),
            ('22', 'OVCUR#', I),
            None,
            ('10', 'AVDDK', PA),
            ('28', 'DVDDK', PA),
            None,
            ('9', 'XI', I),
            ('8', 'XO', O_),
            ('20', 'RESET#/CDP', I),
            None,
            ('6', 'DMU', B),
            ('7', 'DPU', B),
            None,
            ('33', 'GND', PI),
        ],
        [
            ('29', 'DM1', B),
            ('30', 'DP1', B),
            ('31', 'DM2', B),
            ('32', 'DP2', B),
            ('15', 'DM3', B),
            ('16', 'DP3', B),
            ('13', 'DM4', B),
            ('14', 'DP4', B),
            ('1', 'DM5', B),
            ('2', 'DP5', B),
            None,
            ('17', '17', PA),
            ('18', '18', PA),
            ('21', '21', PA),
            ('23', '23', PA),
            ('24', '24', PA),
            ('25', '25', PA),
            ('26', '26', PA),
            ('27', '27', PA),
            None,
            ('11', 'DM7', PA),
            ('12', 'DP7', PA),
        ],
        12.7,
    ),
    'TPS259470ARPWR': (
        'U',
        [('5', 'IN', PI), None, ('1', 'EN/UVLO', I), None, ('2', 'OVLO', I), ('3', 'PG', PA), ('4', 'PGTH', I)],
        [('6', 'OUT', PO), None, ('9', 'ILM', PA), ('7', 'DVDT', PA), ('10', 'ITIMER', PA), None, ('8', 'GND', PI)],
        10.16,
    ),
    'TCAN3413DRBR': (
        'U',
        [
            ('3', 'VCC', PI),
            ('5', 'VIO', PI),
            None,
            ('1', 'TXD', I),
            ('4', 'RXD', O_),
            None,
            ('8', 'STB', I),
            ('2', 'GND', PI),
        ],
        [None, None, None, ('7', 'CANH', B), ('6', 'CANL', B)],
        8.89,
    ),
    'TLC59108FIRGYR': (
        'U',
        [
            ('20', 'VCC', PI),
            ('17', 'RESET#', I),
            None,
            ('18', 'SCL', I),
            ('19', 'SDA', B),
            None,
            ('2', 'A0', I),
            None,
            None,
            ('3', 'A1', I),
            ('4', 'A2', I),
            ('5', 'A3', I),
            ('8', 'GND', PI),
            ('13', 'GND', PI),
            ('16', 'GND', PI),
            ('21', 'EP', PI),
        ],
        [
            ('6', 'OUT0', OC),
            ('7', 'OUT1', OC),
            ('9', 'OUT2', OC),
            ('10', 'OUT3', OC),
            ('11', 'OUT4', OC),
            ('12', 'OUT5', OC),
            ('14', 'OUT6', OC),
            ('15', 'OUT7', OC),
            None,
            ('1', 'NC', 'no_connect'),
        ],
        10.16,
    ),
    'TLA2528IRTER': (
        'U',
        [
            ('7', 'AVDD', PI),
            ('10', 'DVDD', PI),
            None,
            ('13', 'SCL', I),
            ('14', 'SDA', B),
            None,
            ('8', 'DECAP', PA),
            ('11', 'ADDR', PA),
            None,
            ('9', 'GND', PI),
            ('17', 'EP', PI),
        ],
        [
            ('15', 'AIN0', I),
            ('16', 'AIN1', I),
            ('1', 'AIN2', I),
            ('2', 'AIN3', I),
            ('3', 'AIN4', I),
            ('4', 'AIN5', I),
            ('5', 'AIN6', I),
            ('6', 'AIN7', I),
            None,
            ('12', 'NC', 'no_connect'),
        ],
        10.16,
    ),
    'DMP3028LFDE': (
        'Q',
        [('1', 'D', PA), ('2', 'D', PA), ('5', 'D', PA), ('6', 'D', PA)],
        [('4', 'S', PA), ('7', 'S', PA), None, ('3', 'G', I)],
        7.62,
    ),
    'TVS1401DRBR': (
        'D',
        [('1', 'IN', PA), ('2', 'IN', PA), ('3', 'IN', PA), ('4', 'IN', PA)],
        [('5', 'GND', PA), ('6', 'GND', PA), ('7', 'GND', PA), ('8', 'GND', PA)],
        7.62,
    ),
    'OSC_24MHz': ('Y', [('4', 'VDD', PI), ('1', 'OE', I), None, ('2', 'GND', PI)], [None, ('3', 'OUT', O_)], 7.62),
    'WS2812B-2020-V6': ('D', [('4', 'VDD', PI), ('3', 'DIN', I), ('2', 'GND', PI)], [None, ('1', 'DOUT', O_)], 7.62),
    'microSD_104031-0811': (
        'J',
        [
            ('4', 'VDD', PI),
            None,
            ('2', 'CD/DAT3', B),
            ('3', 'CMD', B),
            ('5', 'CLK', B),
            ('7', 'DAT0', B),
            ('8', 'DAT1', B),
            ('1', 'DAT2', B),
            None,
            ('6', 'VSS', PI),
            ('SH', 'SHIELD', PA),
        ],
        [],
        10.16,
    ),
    'USB_C_Device_Port': (
        'J',
        usb(1),
        [
            ('A2', 'A2 CAN0H', PA),
            ('A3', 'A3 CAN0L', PA),
            ('A11', 'A11 CAN1H', PA),
            ('A10', 'A10 CAN1L', PA),
            ('B2', 'B2 CAN2H', PA),
            ('B3', 'B3 CAN2L', PA),
            ('B11', 'B11 CAN3H', PA),
            ('B10', 'B10 CAN3L', PA),
            None,
            ('A8', 'A8 SBU1', PA),
            ('B8', 'B8 SBU2', PA),
        ],
        11.43,
    ),
    'USB_C_Host_Port': ('J', usb(0), [('A5', 'A5 CC1', PA), ('B5', 'B5 CC2', PA)], 11.43),
    'Header_2x4_CAN': (
        'J',
        [(str(k), str(k), PA) for k in (1, 3, 5, 7)],
        [(str(k), str(k), PA) for k in (2, 4, 6, 8)],
        5.08,
    ),
    'DC_Jack': ('J', [], [('1', 'CENTRE +12V', PA), None, ('2', 'SLEEVE', PA)], 10.16),
    'Button': ('SW', [('1', '1', PA)], [('2', '2', PA)], 3.81),
    'Wire': ('W', [('1', '1', PA)], [('2', '2', PA)], 5.08),
}
for k, (ref, nm) in {'ovt': ('OV1', 'Overlay_Top'), 'ovu': ('OV2', 'Overlay_Under')}.items():
    pn = sorted({(q[1], q[2]) for q in J['joints_main'] if q[0] == k})
    h = (len(pn) + 1) // 2
    SYM[nm] = ('OV', [(str(a), n, PA) for a, n in pn[:h]], [(str(a), n, PA) for a, n in pn[h:]], 12.7)


def pins(name):
    _, L, R, w = SYM[name]
    o = {}
    n = max(len(L), len(R))
    top = (n - 1) / 2 * G
    top = round(top / 1.27) * 1.27
    for side, ls in ((-1, L), (1, R)):
        for i, q in enumerate(ls):
            if q:
                o[q[0]] = (side * (w + G), top - i * G, side, q[1], q[2])
    return o, w, top + G, top - n * G


fx = lambda s=1.27, j='', hide=False: (
    f'(effects (font (size {s} {s})){" (justify " + j + ")" if j else ""}{" (hide yes)" if hide else ""})'
)


def libsym(name, pre=''):
    q = f'"{pre}{name}"'
    if name in ('GND', '+3V3', 'VIN', '+12VP', 'PWR_FLAG'):
        g = {
            'GND': '(polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))',
            'PWR_FLAG': '(polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))',
        }.get(
            name,
            '(polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none))) (polyline (pts (xy -0.762 1.27) (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))',
        )
        y = -3.81 if name == 'GND' else 3.81
        pw = '' if name == 'PWR_FLAG' else '(power global)'
        pw = '(power global)'
        ty = PO if name == 'PWR_FLAG' else PI
        return f'(symbol {q} {pw} (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom {"no" if 1 else ""}) (on_board yes) (property "Reference" "#{"FLG" if name == "PWR_FLAG" else "PWR"}" (at 0 {-y} 0) {fx(hide=True)}) (property "Value" "{name}" (at 0 {y} 0) {fx()}) (property "Footprint" "" (at 0 0 0) {fx(hide=True)}) (property "Datasheet" "" (at 0 0 0) {fx(hide=True)}) (property "Description" "" (at 0 0 0) {fx(hide=True)}) (symbol "{name}_0_1" {g if name != "PWR_FLAG" else ""}) (symbol "{name}_1_1" {g if name == "PWR_FLAG" else ""} (pin {ty} line (at 0 0 {270 if name == "GND" else 90}) (length 0) (name "{name}" {fx()}) (number "1" {fx()}))))'
    if name in 'RCL':
        g = {
            'R': '(rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))',
            'C': '(polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.508) (type default)) (fill (type none))) (polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.508) (type default)) (fill (type none)))',
            'L': '(rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type outline)))',
        }[name]
        l = 3.048 if name == 'C' else 1.27
        ps = ''.join(
            f'(pin passive line (at 0 {y} {a}) (length {l}) (name "" {fx()}) (number "{n}" {fx(0.8)}))'
            for n, y, a in (('1', 3.81, 270), ('2', -3.81, 90))
        )
        return f'(symbol {q} (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "{name}" (at 2.54 1.27 0) {fx(j="left")}) (property "Value" "{name}" (at 2.54 -1.27 0) {fx(j="left")}) (property "Footprint" "" (at 0 0 0) {fx(hide=True)}) (property "Datasheet" "" (at 0 0 0) {fx(hide=True)}) (property "Description" "" (at 0 0 0) {fx(hide=True)}) (symbol "{name}_0_1" {g}) (symbol "{name}_1_1" {ps}))'
    o, w, t, b = pins(name)
    body = f'(rectangle (start {-w} {t:.2f}) (end {w} {b:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))'
    if name == 'Wire':
        body = '(arc (start -5.08 0) (mid 0 2) (end 5.08 0) (stroke (width 0.254) (type default)) (fill (type none)))'
    ps = ''.join(
        f'(pin {ty} line (at {x} {y:.2f} {0 if s < 0 else 180}) (length {G}) (name "{nm}" {fx()}) (number "{n}" {fx(1.0)}))'
        for n, (x, y, s, nm, ty) in o.items()
    )
    hide = ' (hide yes)' if name in ('Wire', 'Button') else ''
    return f'(symbol {q} (pin_names (offset 0.762){hide}) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "{SYM[name][0]}" (at 0 {t + 1.27:.2f} 0) {fx()}) (property "Value" "{name}" (at 0 {b - 1.27:.2f} 0) {fx()}) (property "Footprint" "" (at 0 0 0) {fx(hide=True)}) (property "Datasheet" "" (at 0 0 0) {fx(hide=True)}) (property "Description" "" (at 0 0 0) {fx(hide=True)}) (symbol "{name}_0_1" {body}) (symbol "{name}_1_1" {ps}))'


POWER = ('GND', '+3V3', 'VIN', '+12VP')


class Sheet:
    def __init__(s, proj, file, title, num, size='A3'):
        s.proj, s.file, s.title, s.num, s.size = proj, file, title, num, size
        s.o = []
        s.used = set()
        s.n = 0
        s.id = uid(proj, file)
        s.path = None

    def u(s):
        s.n += 1
        return uid(s.proj, s.file, s.n)

    def wire(s, *p):
        for a, b in zip(p, p[1:]):
            if a != b:
                s.o.append(
                    f'(wire (pts (xy {a[0]:.2f} {a[1]:.2f}) (xy {b[0]:.2f} {b[1]:.2f})) (stroke (width 0) (type default)) (uuid "{s.u()}"))'
                )

    def dot(s, x, y):
        s.o.append(f'(junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0) (uuid "{s.u()}"))')

    def label(s, n, x, y, a):
        s.o.append(
            f'(global_label "{n}" (shape passive) (at {x:.2f} {y:.2f} {a}) (effects (font (size 1.27 1.27)) (justify {"left" if a in (0, 90) else "right"})) (uuid "{s.u()}"))'
        )

    def text(s, t, x, y, z=1.8, bold=False):
        t = t.replace('\n', '\\n')
        s.o.append(
            f'(text "{t}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {z} {z}){" (bold yes)" if bold else ""}) (justify left top)) (uuid "{s.u()}"))'
        )

    def box(s, t, x0, y0, x1, y1):
        s.o.append(
            f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{s.u()}"))'
        )
        s.text(t, x0 + 1.5, y0 + 1.5, 2.0, True)

    def inst(s, sym, ref, val, x, y, rot=0, fp='', mpn='', rp=(0, 0), vp=(0, 0), just='', dnp=False, pn=()):
        s.used.add(sym)
        pw = ref[0] == '#'
        f = lambda k, v, dx, dy, h=False, j='': (
            f'(property "{k}" "{v}" (at {x + dx:.2f} {y + dy:.2f} {rot if rot == 90 else 0}) {fx(j=j, hide=h)})'
        )
        s.o.append(
            f'(symbol (lib_id "frontfold:{sym}") (at {x:.2f} {y:.2f} {rot}) (unit 1) (exclude_from_sim no) (in_bom {"no" if pw else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{uid(s.proj, ref, "sym")}") {f("Reference", ref, *rp, pw, just)} {f("Value", val, *vp, False, just)} {f("Footprint", ("frontfold:" + fp) if fp else "", 0, 0, True)} {f("Datasheet", "", 0, 0, True)} {f("Description", "", 0, 0, True)} '
            + (f('LCSC', mpn, 0, 0, True) if mpn else '')
            + ' '
            + ' '.join(f'(pin "{n}" (uuid "{uid(s.proj, ref, n)}"))' for n in pn)
            + f' (instances (project "{s.proj}" (path "{s.path}" (reference "{ref}") (unit 1)))))'
        )

    def power(s, n, x, y):
        global PWR
        PWR += 1
        s.inst(n, f'#PWR{PWR:03d}', n, x, y, rp=(0, 0), vp=(0, 3.81 if n == 'GND' else -3.81), pn=('1',))

    def flag(s, n, x, y, lab=None):
        x, y = gr(x), gr(y)
        global PWR
        PWR += 1
        s.inst('PWR_FLAG', f'#FLG{PWR:03d}', 'PWR_FLAG', x, y, vp=(0, -3.81), pn=('1',))
        s.wire((x, y), (x, y + G))
        s.power(n, x, y + G) if n in POWER and n == 'GND' else s.label(n, x, y + G, 270)

    def ic(s, ref, sym, x, y, nets, val, fp='', mpn='', dnp=False, lab=False):
        x, y = gr(x), gr(y)
        o, w, t, b = pins(sym)
        s.inst(sym, ref, val, x, y, fp=fp, mpn=mpn, rp=(0, -t - 1.27), vp=(0, -b + 2.0), dnp=dnp, pn=o)
        DONE.add(ref)
        for side in (-1, 1):
            col = [(n, q) for n, q in o.items() if q[2] == side]
            k = 0
            while k < len(col):
                n, q = col[k]
                net = nets.get(n, '')
                px, py = x + q[0], y - q[1]
                if not net:
                    if q[4] != 'no_connect' or 1:
                        s.o.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid "{s.u()}"))')
                    k += 1
                    continue
                run = [(px, py)]
                j = k + 1
                while (
                    j < len(col)
                    and nets.get(col[j][0], '') == net
                    and abs((y - col[j][1][1]) - run[-1][1] - G) < 0.01
                    and (net in POWER or q[3][:1] in 'AB' or 1)
                ):
                    run.append((x + col[j][1][0], y - col[j][1][1]))
                    j += 1
                ex = px + side * G
                for a, c in run:
                    s.wire((a, c), (ex, c))
                for (a, c), (a2, c2) in zip(run, run[1:]):
                    s.wire((ex, c), (ex, c2))
                for a, c in run[1:-1]:
                    s.dot(ex, c)
                if net == 'GND' and not lab:
                    if len(run) > 1:
                        s.dot(ex, run[-1][1])
                    s.wire((ex, run[-1][1]), (ex, run[-1][1] + 1.27))
                    s.power('GND', ex, run[-1][1] + 1.27)
                elif net in POWER and not lab:
                    if len(run) > 1:
                        s.dot(ex, run[0][1])
                    s.wire((ex, run[0][1]), (ex, run[0][1] - 1.27))
                    s.power(net, ex, run[0][1] - 1.27)
                else:
                    if len(run) > 1:
                        s.dot(ex, run[0][1])
                    s.label(net, ex, run[0][1], 0 if side > 0 else 180)
                k = j

    def two(s, ref, x, y, orient='v'):
        x, y = gr(x), gr(y)
        p = PART[ref]
        a, b = p['pads'][0][5], p['pads'][1][5]
        k = ref[0] if ref[0] in 'RCL' else 'R'
        DONE.add(ref)
        kw = dict(fp=p['fp'], mpn=BOM.get(ref, p['mpn']), pn=('1', '2'))
        if orient == 'v':
            s.inst(k, ref, p['val'], x, y, 0, rp=(2.54, -1.27), vp=(2.54, 1.27), just='left', **kw)
            for net, yy, d in ((a, y - 3.81, -1), (b, y + 3.81, 1)):
                if net == 'GND' and d > 0 or net in POWER and net != 'GND' and d < 0:
                    s.power(net, x, yy)
                else:
                    s.wire((x, yy), (x, yy + d * 1.27))
                    s.label(net, x, yy + d * 1.27, 90 if d < 0 else 270)
        else:
            s.inst(k, ref, p['val'], x, y, 90, rp=(0, -2.54), vp=(0, 2.54), **kw)
            for net, xx, d in ((a, x - 3.81, -1), (b, x + 3.81, 1)):
                s.wire((xx, y), (xx + d * G, y))
                s.label(net, xx + d * G, y, 180 if d < 0 else 0)

    def row(s, refs, x, y, dx=17.78, orient='v'):
        for i, r in enumerate(refs):
            s.two(r, x + i * dx, y, orient)

    def write(s, extra=''):
        lib = '\n'.join(libsym(n, 'frontfold:') for n in sorted(s.used))
        open(f'{H}/{s.proj}/{s.file}.kicad_sch', 'w').write(
            f'(kicad_sch (version 20250114) (generator "frontfold") (generator_version "9.0") (uuid "{s.id}") (paper "{s.size}") (title_block (title "FrontFold: {s.title}") (rev "1") (comment 1 "PCBGolf entry, one copper layer, no vias"))\n(lib_symbols {lib})\n'
            + '\n'.join(s.o)
            + extra
            + '\n)\n'
        )


PWR = 0
DONE = set()
PART = {p['ref']: p for p in J['parts']}
for l in J['links']:
    PART[l['ref']] = dict(
        ref=l['ref'],
        fp='R_0402_Bridge',
        val='0R',
        mpn='',
        pads=[['1', 0, 0, 0, 0, l['net']], ['2', 0, 0, 0, 0, l['net']]],
    )
CONN = {c['ref']: {q[0]: q[5] for q in c['pads']} for c in J['conn']}
FPN = {'J1': 'DC_Jack_Edge', 'J3': 'USB_C_Tongue_Host', 'J4': 'Header_2x4_P2.54mm_SMD_Underside'}
nets = lambda r: {q[0]: q[5] for q in PART[r]['pads'] if q[5]}
root = Sheet('main', 'main', 'overview', 1)
root.path = '/' + root.id
T = [
    ('power', 'DC input and 3.3 V supply'),
    ('ports', 'Four device ports with switched power'),
    ('ignition', 'Ignition and relay lines, current and voltage sensing'),
    ('can', 'Four CAN-FD transceivers and debug header'),
    ('usb', 'USB hub and host port'),
    ('mcu', 'Microcontroller, microSD, button, LEDs'),
    ('joints', 'Joints to the overlays, wires and crossings'),
]
SH = {}
for i, (f, t) in enumerate(T):
    q = Sheet('main', f, t, i + 2)
    q.path = f'/{root.id}/{uid("main", "sheet", f)}'
    SH[f] = q


def ic(sh, ref, x, y, sym=None):
    p = PART[ref]
    sh.ic(ref, sym or p['val'], x, y, nets(ref), p['val'], p['fp'], BOM.get(ref, p['mpn']))


def cn(sh, ref, sym, x, y, dnp=False):
    f = FPN.get(ref, 'USB_C_Tongue_' + ref)
    sh.ic(ref, sym, x, y, CONN[ref], f, f, dnp=dnp)


# power
s = SH['power']
s.box('12 V input: edge jack, surge clamp', 20, 30, 150, 130)
cn(s, 'J1', 'DC_Jack', 45, 70)
ic(s, 'D1', 95, 70)
s.two('C35', 130, 70)
s.box('Reverse polarity switch (3.3 V supply only)', 160, 30, 270, 130)
ic(s, 'Q1', 205, 70)
s.two('R1', 240, 95)
s.two('C1', 255, 70)
s.box('3.3 V supply, 1 A', 20, 140, 270, 230)
ic(s, 'U2', 75, 180)
s.two('L1', 125, 175, 'h')
s.row(['C2', 'C4'], 160, 180)
s.text(
    'The port switches take VIN directly; each port has its own switch, current limit and\ncurrent measurement (sheet 3). Total input current is limited by the plug: see README.',
    22,
    240,
)
for i, n in enumerate(('VIN', 'GND', '+12VP', '+3V3', 'VHOST')):
    s.flag(n, 300 + i * 15.24, 60)
s.box('Supplies that come from outside a chip', 285, 30, 385, 90)
# ports
s = SH['ports']
for i in range(4):
    x = 20 + i * 97
    s.box(f'Port {i + 1}', x, 20, x + 94, 245)
    cn(s, f'J{5 + i}', 'USB_C_Device_Port', x + 45, 70)
    ic(s, f'U{5 + i}', x + 45, 150)
    s.two(f'C{11 + i}', x + 15, 205)
    s.two(f'R{4 + i}', x + 45, 205)
    s.two(f'R{51 + i}', x + 72, 205)
s.text('Current limit 3334 / 1.1 k = 3.0 A. The IMON voltage also reports the port current.', 22, 275)
# ignition
s = SH['ignition']
for j in (0, 1):
    y = 30 + j * 122
    s.box(f'Ports {2 * j + 1} and {2 * j + 2}', 20, y, 400, y + 118)
    ic(s, f'U{13 + j}', 70, y + 45)
    ic(s, f'U{15 + j}', 160, y + 45)
    s.row([('C29', 'C30')[j], f'C{40 + j}', f'C{38 + j}'], 50, y + 100, 25.4)
    for k in range(4):
        r = 21 + 4 * j + k
        s.two(f'R{r}', 245, y + 20 + k * 22, 'h')
        s.two(f'R{r + 10}', 330, y + 20 + k * 22, 'h')
s.row(['R20', 'R57'], 150, 130)
s.text(
    'Each SBU line can be pulled down by 1 k (ignition) or 100 R (relay). The converters read the line behind its 1 k resistor,\nso a line is readable whenever its own ignition pull-down is off.',
    22,
    277,
)
# CAN
s = SH['can']
for i in range(4):
    x = 20 + (i % 2) * 170
    y = 25 + (i // 2) * 85
    s.box(f'CAN {i}', x, y, x + 160, y + 80)
    ic(s, f'U{9 + i}', x + 45, y + 35)
    s.two(f'R{12 + i}', x + 105, y + 35)
    s.two(f'C{15 + i}', x + 140, y + 35)
s.box('Debug header, 2.54 mm, not fitted', 20, 200, 180, 260)
cn(s, 'J4', 'Header_2x4_CAN', 85, 230, True)
# USB
s = SH['usb']
s.box('Host port', 20, 25, 130, 150)
cn(s, 'J3', 'USB_C_Host_Port', 70, 65)
s.two('R16', 95, 120)
s.two('R17', 115, 120)
s.box('Hub', 140, 25, 390, 220)
ic(s, 'U4', 200, 85)
ic(s, 'Y1', 310, 60, 'OSC_24MHz')
s.two('C37', 350, 65)
s.row(['C6', 'C10', 'C8', 'C9', 'R18', 'R19'], 160, 175, 30.48)
s.text(
    'Port 5 of the hub goes to the microcontroller. The unused seventh port is tied to ground.\nR18/R19 hold the hub in reset until a host supplies VBUS.',
    22,
    230,
)
# MCU
s = SH['mcu']
s.box('Microcontroller', 20, 20, 200, 205)
ic(s, 'U1', 110, 95)
s.box('Decoupling', 20, 210, 200, 260)
s.row(['C7', 'C23', 'C24', 'C25', 'C28'], 35, 235, 30.48)
s.box('microSD (SPI)', 210, 20, 400, 85)
ic(s, 'J2', 260, 50, 'microSD_104031-0811')
s.two('C31', 330, 50)
s.box('Status LEDs: two chains', 210, 90, 400, 205)
for i in range(5):
    ic(s, f'D{2 + i}', 250 + (i % 2) * 85, 110 + (i // 2) * 32)
s.box('Button', 210, 210, 400, 250)
p = PART['SW1']
s.ic('SW1', 'Button', 290, 235, {'1': 'BTN', '2': 'GND'}, p['val'], p['fp'], p['mpn'])
# joints
s = SH['joints']
s.box(
    'Solder joints to the two overlay sheets: pads with the same number are one piece of overlay copper',
    20,
    20,
    260,
    190,
)
for ref, nm, x in (('OV1', 'Overlay_Top', 85), ('OV2', 'Overlay_Under', 200)):
    k = 'ovt' if ref == 'OV1' else 'ovu'
    s.ic(ref, nm, x, 95, {str(q[1]): q[2] for q in J['joints_main'] if q[0] == k}, nm, nm + '_Joints_Main', lab=True)
s.box('Insulated 0.1 mm wires, soldered by hand, and one 0-ohm crossing', 270, 20, 400, 190)
for i, w in enumerate(J['wires']):
    s.ic(w['ref'], 'Wire', 335, 38 + i * 13, {'1': w['net'], '2': w['net']}, '0.1mm wire', 'Wire_' + w['ref'])
for i, l in enumerate(J['links']):
    s.two(l['ref'], 335, 38 + 13 * len(J['wires']) + i * 13 + 4, 'h')
miss = [r for r in list(PART) + list(CONN) if r not in DONE]
print('parts drawn', len(DONE), 'not drawn:', miss)
for q in SH.values():
    q.write()
ex = ''
for i, (f, t) in enumerate(T):
    x, y = 30 + (i % 3) * 120, 60 + (i // 3) * 60
    ex += f'\n(sheet (at {x} {y}) (size 100 40) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (stroke (width 0.2) (type solid)) (fill (color 0 0 0 0)) (uuid "{uid("main", "sheet", f)}") (property "Sheetname" "{t}" (at {x} {y - 1} 0) {fx(1.6, "left bottom")}) (property "Sheetfile" "{f}.kicad_sch" (at {x} {y + 41} 0) {fx(1.2, "left top")}) (instances (project "main" (path "/{root.id}" (page "{i + 2}")))))'
root.text('FrontFold: comma PCBGolf entry', 30, 20, 4, True)
root.text(
    'Three one-layer flex boards: main, overlay_top and overlay_under. This project is the main board and carries every part.\nNets with the same name are connected between the sheets.',
    30,
    32,
    2,
)
root.write(ex + f'\n(sheet_instances (path "/" (page "1")))')
open(H + '/lib/frontfold.kicad_sym', 'w').write(
    '(kicad_symbol_lib (version 20241209) (generator "frontfold") (generator_version "9.0")\n'
    + '\n'.join(libsym(n) for n in list(SYM) + list('RCL') + ['GND', '+3V3', 'VIN', '+12VP', 'PWR_FLAG'])
    + '\n)\n'
)
for k, nm, pj in (('ovt', 'Overlay_Top', 'overlay_top'), ('ovu', 'Overlay_Under', 'overlay_under')):
    pn = sorted({(q[0], q[1]) for q in J['boards'][k]['joints']})
    h = (len(pn) + 1) // 2
    SYM[nm + '_Sheet'] = ('J', [(str(a), n, PA) for a, n in pn[:h]], [(str(a), n, PA) for a, n in pn[h:]], 12.7)
    q = Sheet(pj, pj, nm.replace('_', ' ').lower(), 1, 'A4')
    q.path = '/' + q.id
    q.ic('J1', nm + '_Sheet', 130, 95, {str(a): n for a, n in pn}, nm, nm + '_Joints', lab=True)
    q.text(
        'One symbol pin per piece of copper; every joint pad of a piece carries the same number.\nThe same numbers appear on the main board. A net in several pieces has the piece number in its name; the pieces meet on the main board.',
        20,
        15,
    )
    q.write('\n(sheet_instances (path "/" (page "1")))')
    pr = f'{H}/{pj}/{pj}.kicad_pro'
    d = json.load(open(pr)) if os.path.exists(pr) else {}
    d.setdefault('erc', {}).setdefault('rule_severities', {})['isolated_pin_label'] = 'ignore'
    json.dump(d, open(pr, 'w'), indent=2)  # every pin of an overlay is a net of its own on purpose
t = open(H + '/lib/frontfold.kicad_sym').read().rstrip().rstrip(')')
open(H + '/lib/frontfold.kicad_sym', 'w').write(
    t + '\n'.join(libsym(n + '_Sheet') for n in ('Overlay_Top', 'Overlay_Under')) + '\n)\n'
)
for pj in ('main', 'overlay_top', 'overlay_under'):
    open(f'{H}/{pj}/sym-lib-table', 'w').write(
        '(sym_lib_table\n  (version 7)\n  (lib (name "frontfold")(type "KiCad")(uri "${KIPRJMOD}/../lib/frontfold.kicad_sym")(options "")(descr "FrontFold symbols"))\n)\n'
    )
