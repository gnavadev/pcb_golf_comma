"""Own simple 3D models for parts KiCad has no model for (body size from the data sheets)."""

import os
from OCP.gp import gp_Pnt
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hardware', 'lib', '3d')
bx = lambda x, y, z0, z1, cx=0, cy=0: BRepPrimAPI_MakeBox(
    gp_Pnt(cx - x / 2, cy - y / 2, z0), gp_Pnt(cx + x / 2, cy + y / 2, z1)
).Shape()


def save(n, l):
    b = BRep_Builder()
    c = TopoDS_Compound()
    b.MakeCompound(c)
    [b.Add(c, s) for s in l]
    w = STEPControl_Writer()
    w.Transfer(c, STEPControl_AsIs)
    w.Write(f'{D}/{n}.step')


save(
    'VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm',
    [bx(3, 3, 0.02, 1.0)]
    + [bx(0.4, 0.3, 0, 0.2, sx * 1.3, y) for sx in (-1, 1) for y in (-0.975, -0.325, 0.325, 0.975)],
)
save('L_2016_1.0mm', [bx(2.0, 1.6, 0, 1.0)])
save('LED_WS2812B-2020_PLCC4_2.0x2.0mm', [bx(2.0, 2.0, 0, 0.3), bx(1.9, 1.9, 0.3, 0.9)])
save('SW_SPST_CK_KXT3', [bx(3.0, 2.0, 0, 0.45), bx(1.3, 0.9, 0.45, 0.65)])
