"""FrontFold: single source for geometry, parts and nets (mm, KiCad axes: x right, y down = toward the rear, view from above)."""

import json, sys
from fpread import pads as fp_pads

# ---------- geometry ----------
PITCH = 12.85
HALF = 4.25
OUTL = 1.4
OUTR = 3.0
W = round(3 * PITCH + 2 * HALF + OUTL + OUTR, 3)  # 51.45
import os

D = float(os.environ.get('DEPTH', '28.4'))
XC = [OUTL + HALF + PITCH * i for i in range(4)]  # device port centres
XF = [round(XC[i] + PITCH / 2, 3) for i in range(3)]  # fingers between ports
XE = [round(x - 0.3, 3) for x in XF]  # eFuse centres: off-centre so that four traces pass on the right
YA = 4.45
TW = 3.345  # USB-C datum A (plug shell stops here); tongue half width; tips at y=0 and y=D
XH = 29.2  # host port centre
XDC = 43.3
ZDC = 0.7725
NOTCH = 2.95
NDEEP = 8.3
PIN_TIP = 1.0
PIN_LEN = 12.0
SLOT = 1.05
ZLOW = 0.421  # underside of the upper flex behind the ports (low floor); only the USB tongues stand on the full core
POGO_Y = [
    D - 2.3,
    D - 6.1,
]  # two Mill-Max 0985-0 spring pins on the left (1.09 wide, 6.4 A each derated), lying in slots; a fixed brass strip on the right
T_FLEX = 0.0705
CORE = 0.60  # 25 PI + 18 Cu + 27.5 coverlay ; steel 0.30 + steel 0.20 + adhesives 0.10
ZTOP = CORE + 2 * T_FLEX - 0.0275  # top of base copper in the folded assembly
RN = CORE / 2 + T_FLEX / 2
ARC = 3.14159265 * RN
YS = CORE / 2 + T_FLEX
RAMP = (6.2, 7.3)  # underside flap rises from z=0 to clear the overlay
FE_L = 26.5
FE_M = 17.0
FE_R = 15.0
XSPLIT = 23.4
XJ4 = 14.9
RE = 15.4  # ends of front flap (left/right part) and of rear flap (folded y)


def under(yu):
    return YS - ARC - (yu - YS)  # flat y of an underside point below top position yu (front fold)


def under_rear(yu):
    return (D - YS) + ARC + ((D - YS) - yu)


# ---------- parts: ref -> (footprint, value, lcsc/mpn, {pin:net}) ----------
P = {}


def add(ref, fp, val, mpn, **k):
    P[ref] = dict(fp=fp, val=val, mpn=mpn, pins={str(a).lstrip('_'): b for a, b in k.items()})


BR = __import__('os').environ.get('BRIDGE', '1') == '1'  # 0402 parts leave room for one wire underneath
R = 'R_0402_Bridge' if BR else 'R_0201_0603Metric'
C = 'C_0402_Bridge' if BR else 'C_0201_0603Metric'
C4 = 'C_0402_Bridge' if BR else 'C_0402_1005Metric'
C6 = 'C_0603_1608Metric'
RA = 'R_Array_Convex_4x0402'
import os

SDCFG = os.environ.get('SDCFG', 'B')  # A: SD on USART1, CAN3 on PB12/13 ; B: SD on SPI2, CAN3 on PA8/PA15
MCU = {
    1: '+3V3',
    5: 'CLK24',
    7: 'NRST',
    20: '+3V3',
    21: '+3V3',
    23: '+3V3',
    35: '+3V3',
    48: '+3V3',
    49: 'GND',
    36: 'GND',
    37: 'GND',  # PA13/PA14 (debug port, unused) tied low: way out for the centre pad's ground
    46: 'CAN0_RX',
    47: 'CAN0_TX',
    43: 'CAN1_RX',
    44: 'CAN1_TX',
    41: 'CAN2_RX',
    42: 'CAN2_TX',
    25: 'CAN3_RX',
    26: 'CAN3_TX',
    33: 'MCU_DM',
    34: 'MCU_DP',
    30: 'SD_CK',
    31: 'SD_MOSI',
    32: 'SD_MISO',
}
if SDCFG == 'B':
    for k in (25, 26, 30, 31, 32):
        MCU.pop(k)
    MCU.update({26: 'SD_CK', 27: 'SD_MISO', 28: 'SD_MOSI', 30: 'CAN3_RX', 38: 'CAN3_TX'})
if SDCFG == 'C':  # card on SPI1 (PA5-7), CAN3 on PA8/PA15
    for k in (25, 26, 30, 31, 32):
        MCU.pop(k)
    MCU.update({13: 'SD_CK', 14: 'SD_MISO', 15: 'SD_MOSI', 30: 'CAN3_RX', 38: 'CAN3_TX'})
# I2C to the port chips: SDA on PB7, SCL on PC6 (I2C4) or PA15 (I2C1)
# I2C1 on PA13/PA14 (debug pins, not brought out on the original either): next to the port chips. Ground of the centre pad leaves through PA10
MCU.update({36: 'SCL', 37: 'SDA', 32: 'GND'})
SCLP = ['36']
POOL = [
    k
    for k in (8, 9, 10, 11, 18, 19, 24, 25, 26, 27, 28, 29, 2, 3, 4, 6, 39, 22, 31, 12, 17, 16, 45, 40)
    if k not in MCU
]
an = []
ADC_OK = []
MCU.update(
    dict(zip(POOL[::-1], ['BTN', 'LED_DIN', 'SD_CS', 'SD_D2', 'SD_D1', 'LED_DIN2']))
)  # card lines DAT1/DAT2 idle high through the MCU's own pull-ups
P['U1'] = dict(
    fp='UFQFPN-48_L7.0-W7.0-P0.50-BL-EP5.6',
    val='STM32G473CEU6',
    mpn='C1342773',
    pins={str(k): v for k, v in MCU.items()},
)
P['U2'] = dict(
    fp='Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm',
    val='TPS62162DSGR',
    mpn='C40256',
    pins={'1': 'GND', '2': '+12VP', '3': '+12VP', '4': 'GND', '5': 'GND', '6': '+3V3', '7': 'SW5', '9': 'GND'},
)
P['L1'] = dict(fp='L_Cenker_CKCS201610', val='2.2uH 1.7A', mpn='C337891', pins={'1': 'SW5', '2': '+3V3'})
HUB = {
    5: '+3V3',
    19: '+3V3',
    6: 'HOST_DM',
    7: 'HOST_DP',
    9: 'CLK24',
    10: 'VCORE_A',
    28: 'VCORE_D',
    20: 'HUB_RST',
    22: '+3V3',
    33: 'GND',
}
HP = [(1, 2), (11, 12), (13, 14), (15, 16), (29, 30), (31, 32)]
for (a, b), n in (((29, 30), 'P1'), ((31, 32), 'P2'), ((15, 16), 'P3'), ((13, 14), 'P4'), ((1, 2), 'MCU')):
    HUB[a] = n + '_DM'
    HUB[b] = n + '_DP'
HUB[11] = HUB[12] = 'GND'  # one unused USB pair tied low: way out for the centre pad's ground
P['U4'] = dict(
    fp='QFN-32_L4.0-W4.0-P0.40-TL-EP2.7', val='CH338F', mpn='C42387425', pins={str(k): v for k, v in HUB.items()}
)
for i in range(4):
    n = i + 1
    P[f'U{5 + i}'] = dict(
        fp='VQFN-10_L2.0-W2.0-P0.45-TL',
        val='TPS259470ARPWR',
        mpn='C3662799',
        pins={
            '1': f'EN{n}',
            '2': 'GND',
            '3': 'GND',
            '4': 'GND',
            '5': 'VIN',
            '6': f'VBUS{n}',
            '8': 'GND',
            '9': f'IMON{n}',
        },
    )
    P[f'R{4 + i}'] = dict(fp=R, val='1.1k 1%', mpn='', pins={'1': f'IMON{n}', '2': 'GND'})
    P[f'C{11 + i}'] = dict(fp=C4, val='1uF 25V', mpn='', pins={'1': 'VIN', '2': 'GND'})
    P[f'U{9 + i}'] = dict(
        fp='VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm',
        val='TCAN3413DRBR',
        mpn='C22445415',
        pins={
            '1': f'CAN{i}_TX',
            '2': 'GND',
            '3': '+3V3',
            '4': f'CAN{i}_RX',
            '5': '+3V3',
            '6': f'C{i}L',
            '7': f'C{i}H',
            '8': 'GND',
            '9': 'GND',
        },
    )
    P[f'R{12 + i}'] = dict(fp=R, val='60.4', mpn='', pins={'1': f'C{i}H', '2': f'C{i}L'})
    P[f'C{15 + i}'] = dict(fp=C, val='100nF', mpn='', pins={'1': '+3V3', '2': 'GND'})
# two port chips per pair of ports, on the I2C bus: U15/U16 enable, current and SBU sensing; U13/U14 SBU pull-downs (1k ignition, 100R relay)
NQ = ['6', '7', '9', '10', '11', '12', '14', '15']
NA = ['15', '16', '1', '2', '3', '4', '5', '6']
for j in (0, 1):
    a, b = 2 * j + 1, 2 * j + 2
    d = {
        '2': 'GND',
        '3': 'GND',
        '4': 'GND',
        '5': 'GND',
        '8': 'GND',
        '13': 'GND',
        '16': 'GND',
        '17': '+3V3',
        '18': 'SCL',
        '19': 'SDA',
        '20': '+3V3',
        '21': 'GND',
    }
    if j:
        d['2'] = '+3V3'
    o = (
        [(2, 1), (1, 1), (1, 2), (2, 2)] if j == 0 else [(3, 1), (3, 2), (4, 1), (4, 2)]
    )  # SBU lines from left to right as they arrive at the chip
    d.update(
        {
            q: f'{t}{o[k][0]}{o[k][1]}'
            for q, t, k in (
                ('15', 'K', 0),
                ('14', 'I', 0),
                ('12', 'K', 1),
                ('11', 'I', 1),
                ('10', 'I', 2),
                ('9', 'K', 2),
                ('7', 'I', 3),
                ('6', 'K', 3),
            )
        }
    )
    P[f'U{13 + j}'] = dict(fp='Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm', val='TLC59108FIRGYR', mpn='', pins=d)
    d = {'7': '+3V3', '8': f'DECAP{j}', '9': 'GND', '10': '+3V3', '13': 'SCL', '14': 'SDA', '17': 'GND'}
    if j:
        d['11'] = 'DECAP1'  # address 17h; the other one leaves the pin open: 10h
    # the ADC reads each SBU line behind its 1k resistor (true line voltage whenever that ignition pull-down is off)
    d.update({q: f'I{o[k][0]}{o[k][1]}' for k, q in enumerate(('6', '5', '4', '3'))})
    d.update(
        dict(
            zip(
                ('2', '1', '16', '15'), ('IMON2', 'IMON1', 'EN1', 'EN2') if j == 0 else ('IMON3', 'EN4', 'IMON4', 'EN3')
            )
        )
    )
    P[f'U{15 + j}'] = dict(
        fp='Texas_RTE_WQFN-16-1EP_3x3mm_P0.5mm_EP1.2x0.8mm', val='TLA2528IRTER', mpn='C2866175', pins=d
    )
    P[f'C{38 + j}'] = dict(fp=C, val='1uF 6.3V', mpn='', pins={'1': f'DECAP{j}', '2': 'GND'})
    P[f'C{40 + j}'] = dict(fp=C, val='1uF 6.3V', mpn='', pins={'1': '+3V3', '2': 'GND'})
for p in range(1, 5):
    for t in (1, 2):
        k = 2 * (p - 1) + t - 1
        for base, val, pre in ((21, '1k', 'I'), (31, '100', 'K')):
            P[f'R{base + k}'] = dict(fp=R, val=val, mpn='', pins={'1': f'SBU{p}{t}', '2': f'{pre}{p}{t}'})
    P[f'R{50 + p}'] = dict(fp=R, val='100k', mpn='', pins={'1': f'EN{p}', '2': 'GND'})


def two(ref, fp, val, a, b, mpn=''):
    P[ref] = dict(fp=fp, val=val, mpn=mpn, pins={'1': a, '2': b})


two('R1', R, '10k', 'QG', 'GND')
two('R16', R, '5.1k', 'HCC1', 'GND')
two('R17', R, '5.1k', 'HCC2', 'GND')
two('R18', R, '4.7k', 'VHOST', 'HUB_RST')
two('R19', R, '10k', 'HUB_RST', 'GND')
two('R20', R, '2.2k', '+3V3', 'SCL')
two('R57', R, '2.2k', '+3V3', 'SDA')
two('C1', C6, '10uF 25V', '+12VP', 'GND')
two('C2', C6, '22uF 10V', '+3V3', 'GND')
two('C35', C6, '10uF 25V', 'VIN', 'GND')
two('C36', C6, '10uF 25V', 'VIN', 'GND')
two('C4', C4, '10uF 10V', '+3V3', 'GND')
two('C6', C4, '1uF', '+3V3', 'GND')
two('C7', C4, '1uF', '+3V3', 'GND')
two('C8', C4, '1uF', 'VCORE_A', 'GND')
two('C9', C, '100nF', 'VCORE_D', 'GND')
two('C10', C, '100nF', '+3V3', 'GND')
for r in ('C23', 'C24', 'C25'):
    two(r, C, '100nF', '+3V3', 'GND')
two('C26', C4, '1uF', '+3V3', 'GND')
two('C27', C4, '10uF 10V', '+3V3', 'GND')
two('C28', C, '100nF', 'NRST', 'GND')
two('C29', C, '100nF', '+3V3', 'GND')
two('C30', C, '100nF', '+3V3', 'GND')
two('C31', C4, '10uF 10V', '+3V3', 'GND')
two('C34', C4, '1uF', 'VHOST', 'GND')
two('C37', C, '100nF', '+3V3', 'GND')
P['Q1'] = dict(
    fp='UDFN2020-6_L2.0-W2.0-P0.65-BL-EP',
    val='DMP3028LFDE',
    mpn='C461077',
    pins={'1': 'VIN', '2': 'VIN', '5': 'VIN', '6': 'VIN', '3': 'QG', '4': '+12VP', '7': '+12VP'},
)
# 1.0 mm max height (SOD-123FL is 1.1 and breaks the 1.8 box); +-14 V bidirectional; TI: the thermal pad must float, so it gets no copper
P['D1'] = dict(
    fp='VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm',
    val='TVS1401DRBR',
    mpn='C1849891',
    pins={'1': 'VIN', '2': 'VIN', '3': 'VIN', '4': 'VIN', '5': 'GND', '6': 'GND', '7': 'GND', '8': 'GND'},
)
P['Y1'] = dict(
    fp='OSC-SMD_4P-L2.0-W1.6-BL_SIT1602BI',
    val='24MHz CMOS osc',
    mpn='C725986',
    pins={'1': '+3V3', '2': 'GND', '3': 'CLK24', '4': '+3V3'},
)
LEDN = [
    ('LED_DIN', 'LD1'),
    ('LD1', ''),
    ('LED_DIN2', 'LD3'),
    ('LD3', 'LD4'),
    ('LD4', ''),
]  # two chains, one on each side of the USB lanes
NLED = 5  # one per port / CAN bus (blue = port power, green = ignition, red = relay, white flicker = CAN traffic) + 1 status
for k in range(NLED):
    P[f'D{2 + k}'] = dict(
        fp='LED_WS2812B-2020_PLCC4_2.0x2.0mm',
        val='WS2812B-2020-V6',
        mpn='C52917434',
        pins={'4': '+3V3', '2': 'GND', '3': LEDN[k][0], **({'1': LEDN[k][1]} if LEDN[k][1] else {})},
    )
P['J2'] = dict(
    fp='microSD_HC_Molex_104031-0811',
    val='microSD 104031-0811',
    mpn='C585350',
    pins={
        '1': 'SD_D2',
        '2': 'SD_CS',
        '3': 'SD_MOSI',
        '4': '+3V3',
        '5': 'SD_CK',
        '6': 'GND',
        '7': 'SD_MISO',
        '8': 'SD_D1',
        'SH': 'GND',
    },
)
two('SW1', 'SW_SPST_CK_KXT3', 'KXT311LHS', 'BTN', 'GND', 'C221820')
DROP = ['C27', 'C26', 'C36', 'C34']
for r in DROP:
    P.pop(r)
# ---------- fixed placements (x,y,rot; rot = KiCad degrees, counter-clockwise on screen) ----------
FIX = {'J2': (6.75, D - 6.35, 180)}
for i in range(3):
    FIX[f'U{5 + i}'] = (XE[i], 3.3, 180)
FIX['U8'] = (round(XC[3] + 1.0, 3), 8.5, 0)
FIX['R7'] = (47.9, 8.1, 90)
FIX['Y1'] = (32.9, 26.1, 270)
BODY = {
    'VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm': (-1.5, -1.5, 1.5, 1.5),
    'LED_WS2812B-2020_PLCC4_2.0x2.0mm': (-1.0, -1.0, 1.0, 1.0),
    'SW_SPST_CK_KXT3': (-1.5, -1.0, 1.5, 1.0),
    'microSD_HC_Molex_104031-0811': (-6.0, -5.75, 6.0, 5.75),
}
NEAR = {
    'C15': ('U9', '3'),
    'C16': ('U10', '3'),
    'C17': ('U11', '3'),
    'C18': ('U12', '3'),
    'C2': ('L1', '2'),
    'C1': ('U2', '2'),
    'C6': ('U4', '5'),
    'C10': ('U4', '19'),
    'C8': ('U4', '10'),
    'C9': ('U4', '28'),
    'C7': ('U1', '20'),
    'C23': ('U1', '23'),
    'C24': ('U1', '35'),
    'C25': ('U1', '48'),
    'C26': ('U1', '21'),
    'C27': ('U1', '48'),
    'C29': ('U13', '20'),
    'C30': ('U14', '20'),
    'C38': ('U15', '8'),
    'C39': ('U16', '8'),
    'C40': ('U15', '7'),
    'C41': ('U16', '7'),
    'C31': ('J2', '4'),
    'C37': ('Y1', '4'),
    'C28': ('U1', '7'),
    'R4': ('U5', '9'),
    'R5': ('U6', '9'),
    'R6': ('U7', '9'),
    'R7': ('U8', '9'),
    'L1': ('U2', '7'),
}
NEAR = {a: b for a, b in NEAR.items() if a in P}
# interchangeable connections: groups of slots, each slot = [(ref,pin),...]
SWAP = [
    [[('U1', str(p))] for p in POOL],
    [[(u, q)] for u in ('U13', 'U14') for q in NQ],
    [[(u, q)] for u in ('U15', 'U16') for q in NA],
    [[('U1', q)] for q in SCLP],
    [[('U14', q)] for q in '2345'],
    [[('U4', str(a)), ('U4', str(b))] for a, b in ((1, 2), (11, 12))],
    # CAN1 and CAN3 share one controller, as on the original
    [
        [('U1', a), ('U1', b)]
        for a, b in ((('46', '47'), ('41', '42')) if SDCFG == 'A' else (('46', '47'), ('43', '44')))
    ],
    [
        [('U1', a), ('U1', b)]
        for a, b in ((('43', '44'), ('25', '26')) if SDCFG == 'A' else (('41', '42'), ('30', '38')))
    ],
]
if SDCFG != 'A':
    _p = P['U1']['pins']
    _p.update(
        {'43': 'CAN2_RX', '44': 'CAN2_TX', '41': 'CAN3_RX', '42': 'CAN3_TX', '30': 'CAN1_RX', '38': 'CAN1_TX'}
    )  # chips stand in the order CAN 0,2,3,1: no crossings to the MCU
FIX['U4'] = (32.4, 21.0, 90)
FIX['D1'] = (48.4, 13.35, 0)
FIX['C35'] = (47.4, 16.0, 270)
NEED_ADC = ['LED_DIN', 'LED_DIN2']
NOT_ADC = [('U1', k) for k in ('2', '3', '4', '6', '16', '25')]  # the LED lines need a timer output with DMA


# ---------- helper ----------
def rotp(x, y, r):
    r = int(r) % 360
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[r]


_c = {}
EPLAND = {
    'UFQFPN-48_L7.0-W7.0-P0.50-BL-EP5.6': ('49', 3.0),
    'QFN-32_L4.0-W4.0-P0.40-TL-EP2.7': ('33', 1.3),
    'VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm': ('9', 0),
    'DHVQFN-16_L3.5-W2.5-P0.50-BL-EP': ('17', 0),
    'Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm': ('21', 1.0, dict(x=-0.45, y=0, w=0.7, h=1.4)),
    'Texas_RTE_WQFN-16-1EP_3x3mm_P0.5mm_EP1.2x0.8mm': ('17', 0.8),
}


def local(fp):
    if fp == 'TP':
        return [dict(num='1', kind='smd', x=0, y=0, w=0.9, h=0.9)]
    if fp not in _c:
        q = fp_pads(fp)
        if fp in EPLAND:
            n, z = EPLAND[fp][:2]
            q = [
                p if p['num'] != n else dict(p, **(EPLAND[fp][2] if len(EPLAND[fp]) > 2 else dict(w=z, h=z)))
                for p in q
                if p['num'] != n or z
            ]
        if fp.startswith('QFN-32_L4.0'):
            q = [
                p for p in q if p['num'] not in ('3', '4')
            ]  # unused USB pair: no pads, the hub's reset line passes there
        _c[fp] = q
    return _c[fp]


def placed_pads(ref, x, y, r):
    o = []
    for p in local(P[ref]['fp']):
        a, b = rotp(p['x'], p['y'], r)
        w, h = (p['w'], p['h']) if int(r) % 180 == 0 else (p['h'], p['w'])
        o.append(
            dict(
                ref=ref, num=p['num'], net=P[ref]['pins'].get(p['num'], ''), x=x + a, y=y + b, w=w, h=h, kind=p['kind']
            )
        )
    return o


if __name__ == '__main__':
    from collections import Counter

    n = Counter(v for p in P.values() for v in p['pins'].values())
    print(len(P), 'parts', len(n), 'nets; single-pin nets:', sorted(k for k, c in n.items() if c == 1))
    a = 0
    for r, p in P.items():
        q = local(p['fp'])
        a += (max(t['x'] + t['w'] / 2 for t in q) - min(t['x'] - t['w'] / 2 for t in q) + 0.2) * (
            max(t['y'] + t['h'] / 2 for t in q) - min(t['y'] - t['h'] / 2 for t in q) + 0.2
        )
    print('courtyard area incl. SD', round(a))
    print('W,D', W, D, 'fold flat length', round(ARC, 3), 'XC', XC, 'XF', XF)
