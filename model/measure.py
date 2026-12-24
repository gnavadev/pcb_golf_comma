"""Independent score: reload the exported STEP and measure its bounding box."""

import sys
from OCP.STEPControl import STEPControl_Reader
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID

r = STEPControl_Reader()
r.ReadFile(sys.argv[1])
r.TransferRoots()
s = r.OneShape()
b = Bnd_Box()
BRepBndLib.AddOptimal_s(s, b, False, False)
a, c = b.CornerMin(), b.CornerMax()
d = (c.X() - a.X(), c.Y() - a.Y(), c.Z() - a.Z())
e = TopExp_Explorer(s, TopAbs_SOLID)
n = 0
while e.More():
    n += 1
    e.Next()
v = d[0] * d[1] * d[2]
print(
    f'\nMEASURED FROM THE STEP: {d[0]:.3f} x {d[1]:.3f} x {d[2]:.3f} mm = {v:.1f} mm3, {n} solids -> score {v:.1f} + 0 vias + 5000 = {5000 + v:.1f}'
)
