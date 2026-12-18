"""Check the external works' levels: every paving area's size and its range of levels, and every
hollow its surface leaves, with what drains it.

The paving's top surfaces are read from the model and sampled on a 0.25 m grid. Water leaves the
plot over the edge of the planted strip and to the street; a hollow is any part of the paving from
which it can't run downhill to either. Each hollow should hold a gully or a channel drain.

    python check_levels.py SIT-03-external-works.ifc

Licence: GPL-3.0-or-later.
"""
import heapq
import sys

import numpy as np
from scipy import ndimage
from scipy.interpolate import LinearNDInterpolator

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element

STEP = 0.25
model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

surfaces = []
print(f"{'Paving':<28}{'Area m²':>9}{'Highest':>9}{'Lowest':>9}")
for slab in sorted(model.by_type("IfcSlab"), key=lambda s: s.Name):
    if slab.ObjectType != "PAVING":
        continue
    shape = ifcopenshell.geom.create_shape(settings, slab)
    v = np.array(shape.geometry.verts).reshape(-1, 3)
    top = v[v[:, 2] >= np.array([v[(np.abs(v[:, 0] - x) < 1e-6) & (np.abs(v[:, 1] - y) < 1e-6), 2].max()
                                 for x, y in v[:, :2]]) - 1e-6]
    x0, y0, x1, y1 = top[:, 0].min(), top[:, 1].min(), top[:, 0].max(), top[:, 1].max()
    surfaces.append((x0, y0, x1, y1, LinearNDInterpolator(top[:, :2], top[:, 2])))
    print(f"{slab.Name:<28}{(x1 - x0) * (y1 - y0):>9.1f}{top[:, 2].max():>9.3f}{top[:, 2].min():>9.3f}")

xs = np.arange(min(s[0] for s in surfaces) + STEP / 2, max(s[2] for s in surfaces), STEP)
ys = np.arange(min(s[1] for s in surfaces) + STEP / 2, max(s[3] for s in surfaces), STEP)
X, Y = np.meshgrid(xs, ys)
Z = np.full(X.shape, np.nan)
for x0, y0, x1, y1, f in surfaces:
    inside = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
    Z[inside] = f(X[inside], Y[inside])
paved = ~np.isnan(Z)

# Flood inwards from the outlets: the row along the planted strip, and the row along the street.
level = np.full(Z.shape, np.inf)
queue = []
for j in (0, len(ys) - 1):
    for i in np.where(paved[j])[0]:
        level[j, i] = Z[j, i]
        heapq.heappush(queue, (Z[j, i], j, i))
while queue:
    z, j, i = heapq.heappop(queue)
    for a, b in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
        if 0 <= a < len(ys) and 0 <= b < len(xs) and paved[a, b] and level[a, b] == np.inf:
            level[a, b] = max(Z[a, b], z)
            heapq.heappush(queue, (level[a, b], a, b))

drains = []
for e in list(model.by_type("IfcWasteTerminal")) + [p for p in model.by_type("IfcPipeSegment")
                                                    if ifcopenshell.util.element.get_predefined_type(p) == "GUTTER"]:
    v = np.array(ifcopenshell.geom.create_shape(settings, e).geometry.verts).reshape(-1, 3)
    drains.append((e.Name, v[:, :2].min(axis=0), v[:, :2].max(axis=0)))

hollows, count = ndimage.label(paved & (level - Z > 0.002))
print(f"\n{count} hollow(s)")
for k in range(1, count + 1):
    cells = hollows == k
    depth = (level - Z)[cells]
    j, i = np.unravel_index(np.argmax(np.where(cells, level - Z, -1)), Z.shape)
    lo = np.array([X[cells].min(), Y[cells].min()])
    hi = np.array([X[cells].max(), Y[cells].max()])
    drained = [name for name, a, b in drains if (a <= hi).all() and (b >= lo).all()]
    print(f"  {cells.sum() * STEP ** 2:.1f} m², up to {depth.max() * 1000:.0f} mm deep, lowest at "
          f"({X[j, i]:.1f}, {Y[j, i]:.1f}): {', '.join(drained) if drained else 'NOT DRAINED'}")
