"""How much clay lies between Building A's raft and the gravel: a first estimate (Chapter 94).

Fits a plane to the top of the Rhine gravels at the boreholes, with BH03's level corrected to the
survey, and adds up the clay between the raft's underside and that plane, under the raft.

    python replacement.py      # beside GEO-01-boreholes.ifc, SIT-01-survey.ifc, ARC-28-sustainability.ifc

Licence: GPL-3.0-or-later.
"""
import numpy as np
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

CORRECTION = {"BH03": -0.32}            # BH03's collar, brought down to the survey (Finding 1)
CELL = 0.5                              # metres

geo = ifcopenshell.open("GEO-01-boreholes.ifc")
architecture = ifcopenshell.open("ARC-28-sustainability.ifc")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

# The top of the gravel at each borehole.
tops = []
for borehole in sorted(geo.by_type("IfcBorehole"), key=lambda b: b.Name):
    x, y, _ = P.get_local_placement(borehole.ObjectPlacement)[:3, 3]
    gravel = next(s for s in U.get_decomposition(borehole) if s.Tag == "SAGR")
    top = (P.get_local_placement(gravel.ObjectPlacement)[2, 3]
           + U.get_pset(gravel, "Qto_LinearStratumBaseQuantities", "Length") + CORRECTION.get(borehole.Name, 0.0))
    tops.append((borehole.Name, x, y, top))

# A plane through them by least squares: z = a + b·x + c·y.
names, xs, ys, zs = zip(*tops)
design = np.column_stack([np.ones(len(xs)), xs, ys])
(a, b, c), *_ = np.linalg.lstsq(design, np.array(zs), rcond=None)
for name, x, y, z in tops:
    print(f"{name}: gravel at {z:+.2f}, the plane {a + b * x + c * y:+.2f}")
print(f"The plane falls {np.hypot(b, c) * 1000:.0f} mm per 10 m")

# The raft in plan, and its underside.
raft = next(s for s in architecture.by_type("IfcSlab") if U.get_type(s) and U.get_type(s).Name == "RF-400")
geometry = ifcopenshell.geom.create_shape(settings, raft).geometry
verts = np.array(geometry.verts).reshape(-1, 3)
triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
outline = shapely.ops.unary_union([t for t in triangles if t.area > 1e-6])
underside = verts[:, 2].min()

# Cell by cell: the clay between the underside and the gravel, where the gravel is lower.
lo_x, lo_y, hi_x, hi_y = outline.bounds
volume, area, deepest = 0.0, 0.0, 0.0
for x in np.arange(lo_x + CELL / 2, hi_x, CELL):
    for y in np.arange(lo_y + CELL / 2, hi_y, CELL):
        if outline.contains(shapely.geometry.Point(x, y)):
            depth = underside - (a + b * x + c * y)
            area += CELL * CELL
            if depth > 0:
                volume += depth * CELL * CELL
                deepest = max(deepest, depth)
print(f"Raft {area:.0f} m², underside {underside:+.2f}: clay below it up to {deepest:.2f} m deep, "
      f"about {volume:.0f} m³ to replace")
