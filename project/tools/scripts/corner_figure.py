"""Draw Level 1's curtain wall's two corners in plan, cut at mid-height (Chapter 84).

    python corner_figure.py ARC-28-sustainability.ifc corner.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
GLASS, MULLION = "#257de0", "#1f1f1f"

model = ifcopenshell.open(sys.argv[1])
wall = next(c for c in model.by_type("IfcCurtainWall") if c.Name == "Level 1 curtain wall south")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def outline(part):
    geometry = ifcopenshell.geom.create_shape(settings, part).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in triangles if t.area > 1e-9]), verts[:, 2].min(), verts[:, 2].max()


parts = [(p, *outline(p)) for p in U.get_decomposition(wall)]
cut = (min(lo for _, _, lo, _ in parts) + max(hi for _, _, _, hi in parts)) / 2      # mid-height
east = max(shape.bounds[2] for _, shape, _, _ in parts)
figure, panels = plt.subplots(1, 2, figsize=(9, 4.4), layout="constrained")
for axes, (title, x0) in zip(panels, [("South-west corner", -0.1), ("South-east corner", east - 1.5)]):
    for part, shape, lo, hi in parts:
        if not lo <= cut <= hi:
            continue                                  # transoms are above or below the cut
        colour = GLASS if part.is_a("IfcPlate") else MULLION
        for polygon in getattr(shape, "geoms", [shape]):
            x, y = polygon.exterior.xy
            axes.fill(x, y, color=colour, linewidth=0)
    axes.set_xlim(x0, x0 + 1.6)
    axes.set_ylim(-0.1, 1.5)
    axes.set_aspect("equal")
    axes.set_title(title, loc="left", fontsize=10, color=INK)
    axes.set_xlabel("x (m)", fontsize=8, color=MUTED)
    axes.grid(color=GRID, linewidth=0.6)
    axes.set_axisbelow(True)
    axes.tick_params(colors=MUTED, labelsize=7, length=3)
    for spine in axes.spines.values():
        spine.set_visible(False)
panels[0].set_ylabel("y (m)", fontsize=8, color=MUTED)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (GLASS, MULLION)]
panels[1].legend(handles, ["Glass, 40 mm", "Mullion, 60 x 200"], loc="upper left", fontsize=8, frameon=False,
                 labelcolor=INK)
figure.savefig(sys.argv[2])
