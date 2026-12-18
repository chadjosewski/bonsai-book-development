"""Chapter 51.1: a STEP file of the Velo 2 cycle stand, standing in for the manufacturer's.

    freecadcmd make_velo_step.py --pass ../manufacturer/RAD-Velo2.step

Run with FreeCAD's own Python (freecadcmd), which has Part and the STEP exporter. A 48 x 3 mm tube
bent into a hoop 800 mm wide and 1150 mm high above the ground, for setting in concrete: the kind
of exact solid a manufacturer's STEP holds, in millimetres, as STEP usually is.

Licence: GPL-3.0-or-later.
"""
import sys

import FreeCAD
import Part

out = sys.argv[sys.argv.index("--pass") + 1] if "--pass" in sys.argv else sys.argv[-1]
V = FreeCAD.Vector
TUBE, WALL, WIDTH, HEIGHT = 48.0, 3.0, 800.0, 1150.0
r = (WIDTH - TUBE) / 2                      # the hoop's centreline radius at the top
top = HEIGHT - TUBE / 2 - r                 # where the legs end and the bend starts, from the ground
base = 0.0
path = Part.Wire([
    Part.LineSegment(V(-r, 0, base), V(-r, 0, top)).toShape(),
    Part.ArcOfCircle(V(-r, 0, top), V(0, 0, top + r), V(r, 0, top)).toShape(),
    Part.LineSegment(V(r, 0, top), V(r, 0, base)).toShape()])


def swept(radius):
    sweep = Part.BRepOffsetAPI.MakePipeShell(path)
    sweep.setFrenetMode(True)
    sweep.add(Part.Wire(Part.makeCircle(radius, V(-r, 0, base), V(0, 0, 1))))
    sweep.build()
    sweep.makeSolid()
    return sweep.shape()


hoop = swept(TUBE / 2).cut(swept(TUBE / 2 - WALL))
stand = hoop.removeSplitter()
stand.exportStep(out)
box = stand.optimalBoundingBox()
print(f"{len(stand.Solids)} solid, {len(stand.Faces)} faces, {box.XLength:.0f} x {box.YLength:.0f} x {box.ZLength:.0f} mm, "
      f"{stand.Volume / 1e9 * 7850:.1f} kg of steel")
print("wrote", out)
