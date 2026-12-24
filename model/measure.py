"""Measure the PCBGolf score from the design files.

    python model/measure.py [assembly.step]

Volume: bounding box of the STEP file. Vias and copper layers: counted in the three KiCad boards.
A through-hole pad counts as a via. Layers count as the maximum in a single board, and only if something is on them.
"""

import re
import sys
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

HARDWARE = Path(__file__).resolve().parent.parent / 'hardware'


def measure(step):
    """Size of the bounding box in mm, and the number of solids."""
    reader = STEPControl_Reader()
    reader.ReadFile(str(step))
    reader.TransferRoots()
    shape = reader.OneShape()
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    a, b = box.CornerMin(), box.CornerMax()
    solids = 0
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    while explorer.More():
        solids += 1
        explorer.Next()
    return (b.X() - a.X(), b.Y() - a.Y(), b.Z() - a.Z()), solids


def count(board):
    """Vias (with through-hole pads) and copper layers that carry something."""
    text = board.read_text()
    # everything on the board itself, without the lists of layers and settings at the top of the file
    items = [i for i in re.split(r'\n\t(?=\()', text)[1:] if not re.match(r'\((general|layers|setup|paper|net) ?', i)]
    vias = sum(i.startswith('(via') for i in items) + sum(len(re.findall(r'\(pad "[^"]*" thru_hole', i)) for i in items)
    copper = re.findall(r'^\t\t\(\d+ "([^"]+\.Cu)"', text, re.M)
    used = {n for i in items for l in re.findall(r'\(layers? ([^()]*)\)', i) for n in re.findall(r'"([^"]*\.Cu)"', l)}
    if used & {'*.Cu', 'F&B.Cu'}:
        used |= set(copper)
    return vias, len(used & set(copper))


if __name__ == '__main__':
    size, solids = measure(sys.argv[1] if len(sys.argv) > 1 else HARDWARE / 'assembly.step')
    volume = size[0] * size[1] * size[2]
    vias = layers = 0
    print()
    for name in ('main', 'overlay_top', 'overlay_under'):
        v, n = count(HARDWARE / name / f'{name}.kicad_pcb')
        print(f'{name}: {v} vias, {n} copper layer{"" if n == 1 else "s"} in use')
        vias += v
        layers = max(layers, n)
    score = volume + 50 * vias + 5000 * layers
    print(
        f'MEASURED FROM THE STEP: {size[0]:.3f} x {size[1]:.3f} x {size[2]:.3f} mm = {volume:.1f} mm3, {solids} solids'
        f' -> score {volume:.1f} + {vias} vias + {5000 * layers} = {score:.1f}'
    )
