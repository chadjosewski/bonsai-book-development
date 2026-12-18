"""Chapter 76's sprinkler coverage check, for any issue: the car park's heads against EN 12845's
spacing rules for ordinary hazard, measured against the raft's outline from the structural model.

    python coverage.py ../PLU-06-car-park-sprinklers.ifc ../../harbour-str/STR-02-analysis.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

MAX_SPACING, MAX_AREA = 4.0, 12.0      # m, m²: EN 12845, ordinary hazard (the engineer confirms)

model = ifcopenshell.open(sys.argv[1])
heads = np.array([P.get_local_placement(h.ObjectPlacement)[:2, 3] for h in model.by_type("IfcFireSuppressionTerminal")
                  if U.get_container(h).Name == "B1"])
xs, ys = np.unique(heads[:, 0].round(2)), np.unique(heads[:, 1].round(2))
print(f"{len(heads)} heads in {len(ys)} rows of up to {len(xs)}")

settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
structure = ifcopenshell.open(sys.argv[2])
raft = next(s for s in structure.by_type("IfcSlab") if s.Name == "B1 raft")
verts = np.array(ifcopenshell.geom.create_shape(settings, raft).geometry.verts).reshape(-1, 3)
(x0, y0), (x1, y1) = verts.min(axis=0)[:2], verts.max(axis=0)[:2]
print(f"car park {x1 - x0:.1f} x {y1 - y0:.1f} m")

for axis, lines, lo, hi in (("x", xs, x0, x1), ("y", ys, y0, y1)):
    gaps = np.diff(lines)
    print(f"spacing along {axis}: {gaps.min():.2f} to {gaps.max():.2f} m; to the walls {lines[0] - lo:.2f} and {hi - lines[-1]:.2f} m")
    for a, b in zip(lines, lines[1:]):
        if b - a > MAX_SPACING:
            print(f"  gap {a:.1f} to {b:.1f}: {b - a:.1f} m, more than {MAX_SPACING} m")
    for name, d in (("start", lines[0] - lo), ("end", hi - lines[-1])):
        if d > MAX_SPACING / 2:
            print(f"  {name}: {d:.1f} m to the wall, more than {MAX_SPACING / 2} m")
print(f"{np.diff(xs).max() * np.diff(ys).max():.1f} m² per head at the widest spacing, limit {MAX_AREA} m²")
