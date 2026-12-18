"""How far each element moved between two issues, and in which direction (Chapter 72).

Matches elements by GlobalId, as IfcDiff does, and compares each one's bounding box in world
coordinates: the move of its centre, and the change of its size.

    python measure_moves.py OLD.ifc NEW.ifc [IfcElement]

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.geom

TOLERANCE = 0.001                      # metres: smaller differences are the same

old, new = ifcopenshell.open(sys.argv[1]), ifcopenshell.open(sys.argv[2])
query = sys.argv[3] if len(sys.argv) > 3 else "IfcElement"
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def boxes(model):
    found = {}
    for element in model.by_type(query):
        if element.Representation and not element.is_a("IfcOpeningElement"):
            verts = np.array(ifcopenshell.geom.create_shape(settings, element).geometry.verts).reshape(-1, 3)
            found[element.GlobalId] = (verts.min(axis=0), verts.max(axis=0))
    return found


before, after = boxes(old), boxes(new)
moves = collections.Counter()
for guid in before.keys() & after.keys():
    (a0, a1), (b0, b1) = before[guid], after[guid]
    move = (b0 + b1) / 2 - (a0 + a1) / 2
    resize = (b1 - b0) - (a1 - a0)
    if np.abs(move).max() < TOLERANCE and np.abs(resize).max() < TOLERANCE:
        continue
    key = (new.by_guid(guid).is_a(), tuple(float(v) for v in np.round(move, 3)),
           tuple(float(v) for v in np.round(resize, 3)))
    moves[key] += 1
same = len(before.keys() & after.keys()) - sum(moves.values())
print(f"{len(before.keys() & after.keys())} in both: {same} unchanged in place and size")
for (cls, move, resize), n in moves.most_common():
    print(f"  {n:4} x {cls:<26} moved {move}, size {'unchanged' if not any(resize) else resize}")
