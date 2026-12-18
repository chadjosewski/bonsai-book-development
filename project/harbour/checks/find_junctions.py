"""Find the partitions that meet, storey by storey, and whether each junction is recorded (Chapter 47).

Two IW-100 partitions meet where their plan outlines touch. For each such pair, report which one
runs through (the other's end is on its side) and whether an IfcRelConnectsPathElements records it.

    python find_junctions.py ARC-07-interiors.ifc

Licence: GPL-3.0-or-later.
"""
import collections
import itertools
import sys

import numpy as np
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U

TOUCH = 0.005                       # metres

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
partitions = [w for w in model.by_type("IfcWall") if U.get_type(w) and U.get_type(w).Name == "IW-100"]
recorded = {frozenset((r.RelatingElement.id(), r.RelatedElement.id())) for r in model.by_type("IfcRelConnectsPathElements")}


def outline(wall):
    geometry = ifcopenshell.geom.create_shape(settings, wall).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in triangles if t.area > 1e-7]).minimum_rotated_rectangle


def ends(rectangle):
    """The two short sides of a wall's rectangle: its ends."""
    corners = list(rectangle.exterior.coords)[:4]
    sides = [shapely.geometry.LineString([corners[i], corners[(i + 1) % 4]]) for i in range(4)]
    return sorted(sides, key=lambda s: s.length)[:2]


by_storey = collections.defaultdict(list)
for wall in partitions:
    by_storey[U.get_container(wall).Name].append((wall, outline(wall)))
total = missing = 0
for storey, walls in by_storey.items():
    found = []
    for (a, ra), (b, rb) in itertools.combinations(walls, 2):
        if ra.distance(rb) > TOUCH:
            continue
        a_end = any(end.distance(rb) < TOUCH for end in ends(ra))
        b_end = any(end.distance(ra) < TOUCH for end in ends(rb))
        through, butting = (b, a) if a_end and not b_end else (a, b) if b_end and not a_end else (None, None)
        done = frozenset((a.id(), b.id())) in recorded
        found.append(done)
        total += 1
        missing += not done
        kind = f"{butting.Name} butts {through.Name}" if through else f"{a.Name} and {b.Name} meet at a corner"
        print(f"  {storey:<13} {kind}{'' if done else '  <- not recorded'}")
    print(f"{storey}: {len(walls)} partitions, {len(found)} junctions, {found.count(True)} recorded")
print(f"{total} junctions, {missing} not recorded")
