"""Level 5's apartments, as designed and with the two north 2-rooms merged (Chapter 73).

For each apartment: its area, its shape in plan, its windows and which way they face, and its window
area against its floor area. A glazed door, such as a balcony door, counts as a window. Reads the
model; changes nothing.

    python option_study.py ARC-25-linked.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U

MERGE, PARTITION, NAME = ("05.05", "05.06"), "Level 5 partition 2-room 1", "4-room apartment north"

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def plan(element):
    """The element's outline in plan."""
    geometry = ifcopenshell.geom.create_shape(settings, element).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in triangles if t.area > 1e-6])


storey = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 5")
spaces = {s.Name: s for s in U.get_decomposition(storey) if s.is_a("IfcSpace") and "apartment" in (s.LongName or "")}
outlines = {n: plan(s) for n, s in spaces.items()}
def glazed(e):
    """A window, or a glazed door such as a balcony door: it lights the room like a window."""
    return e.is_a("IfcWindow") or (e.is_a("IfcDoor") and (U.get_pset(e, "Pset_DoorCommon", "GlazingAreaFraction") or 0) > 0)


windows = [(w, plan(w)) for w in U.get_decomposition(storey) if glazed(w)]


def report(name, use, outline, area):
    lo_x, lo_y, hi_x, hi_y = outline.bounds
    near = outline.buffer(0.5)                                      # windows in the walls around it
    mine = [w for w, o in windows if near.intersects(o)]
    faces = sorted({w.Name.split()[-2] for w in mine})              # "Level 5 window north 3": north
    glass = sum(w.OverallWidth * w.OverallHeight for w in mine)
    print(f"{name}  {use:<26} {area:6.1f} m²  {hi_x - lo_x:4.1f} x {hi_y - lo_y:4.1f} m  "
          f"{len(mine)} windows, {'/'.join(faces):<16} {glass / area:5.1%}")


area = lambda s: U.get_pset(s, "Qto_SpaceBaseQuantities", "NetFloorArea")
print("As designed")
for n in sorted(spaces):
    report(n, spaces[n].LongName, outlines[n], area(spaces[n]))

print("Option")
wall = next(w for w in model.by_type("IfcWall") if w.Name == PARTITION)
merged = shapely.ops.unary_union([outlines[n] for n in MERGE] + [plan(wall)])
for n in sorted(spaces):
    if n not in MERGE:
        report(n, spaces[n].LongName, outlines[n], area(spaces[n]))
report(MERGE[0], NAME, merged, merged.area)
