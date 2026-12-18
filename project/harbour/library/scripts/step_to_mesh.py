"""Chapter 51.1: a manufacturer's STEP solid to a mesh for a library type, at a chosen deviation.

    freecadcmd step_to_mesh.py --pass ../manufacturer/RAD-Velo2.step 2 RAD-Velo2-from-step.obj

Run with FreeCAD's own Python (freecadcmd). Reads the STEP file, reports its solids and size, and
how many triangles it becomes at a range of surface deviations, then writes the mesh at the
deviation given (in millimetres) as OBJ, in the STEP file's units. mesh_to_type.py makes the type
from it, scaling millimetres to metres.

Licence: GPL-3.0-or-later.
"""
import sys

import Import  # noqa: F401  (registers the STEP reader)
import MeshPart
import Part

args = sys.argv[sys.argv.index("--pass") + 1:] if "--pass" in sys.argv else sys.argv[-3:]
step, deviation, out = args[0], float(args[1]), args[2]
shape = Part.read(step)
box = shape.optimalBoundingBox()
print(f"{step}: {len(shape.Solids)} solid(s), {len(shape.Faces)} faces, "
      f"{box.XLength:.0f} x {box.YLength:.0f} x {box.ZLength:.0f} (file units)")
print(f"{'Deviation (mm)':>15}{'Triangles':>11}")
for d in (0.1, 0.5, 1.0, 2.0, 5.0, 10.0):
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=d, AngularDeflection=0.5, Relative=False)
    print(f"{d:>15}{mesh.CountFacets:>11}")
mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=deviation, AngularDeflection=0.5, Relative=False)
mesh.write(out)
print(f"wrote {out}: {mesh.CountFacets} triangles at {deviation} mm")
