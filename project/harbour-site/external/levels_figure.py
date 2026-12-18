"""The external works' levels as a plan: the paving's designed surface shaded by level, the
buildings and the ramp cut, the drains, the parking bays, the cycle stands and the planted strip.

    python levels_figure.py SIT-03-external-works.ifc out.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
RED, PLANTING, BUILDING = "#ec4647", "#d5e8cf", "#d9d9d9"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "text.color": INK, "axes.edgecolor": MUTED,
                     "svg.hashsalt": "rhq", "svg.fonttype": "path"})

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def shape(element):
    s = ifcopenshell.geom.create_shape(settings, element)
    v = np.array(s.geometry.verts).reshape(-1, 3)
    return v, np.array(s.geometry.faces).reshape(-1, 3)


fig, ax = plt.subplots(figsize=(10, 5.6))
polys, levels = [], []
for slab in model.by_type("IfcSlab"):
    v, f = shape(slab)
    for tri in v[f]:
        if np.cross(tri[1] - tri[0], tri[2] - tri[0])[2] > 1e-9:
            polys.append(tri[:, :2])
            levels.append(tri[:, 2].mean() * 1000)
paving = PolyCollection(polys, array=np.array(levels), cmap="Blues_r", edgecolors="face", linewidths=0.2)
paving.set_clim(-380, 0)
paving.set_rasterized(True)
ax.add_collection(paving)

for element in model.by_type("IfcGeographicElement"):
    if element.ObjectType == "PLANTING":
        v, _ = shape(element)
        ax.add_patch(Rectangle(v[:, :2].min(axis=0), *(v[:, :2].max(axis=0) - v[:, :2].min(axis=0)),
                               facecolor=PLANTING, edgecolor="none"))
for x, y, w, h, label in [(0, 0, 48, 16.8, "Building A"), (57, 0, 32, 14, "Building B"),
                          (48, 20.6, 19.08, 11.4, "Ramps (open cut)")]:
    ax.add_patch(Rectangle((x, y), w, h, facecolor=BUILDING, edgecolor=MUTED, linewidth=0.6))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", color=MUTED)
for tree in [e for e in model.by_type("IfcGeographicElement") if e.Name.startswith("Plane tree")]:
    v, _ = shape(tree)
    ax.add_patch(plt.Circle(v[:, :2].mean(axis=0), 1.0, facecolor="none", edgecolor=MUTED, linewidth=0.6))
for bay in model.by_type("IfcSpace"):
    v, _ = shape(bay)
    lo, hi = v[:, :2].min(axis=0), v[:, :2].max(axis=0)
    ax.add_patch(Rectangle(lo, *(hi - lo), facecolor="none", edgecolor=INK, linewidth=0.5))
for stand in model.by_type("IfcFurniture"):
    v, _ = shape(stand)
    lo, hi = v[:, :2].min(axis=0), v[:, :2].max(axis=0)
    ax.plot([lo[0], hi[0]], [lo[1], hi[1]], color=INK, linewidth=1.2)
for pipe in model.by_type("IfcPipeSegment"):
    if ifcopenshell.util.element.get_predefined_type(pipe) == "GUTTER":
        v, _ = shape(pipe)
        ax.plot(*zip(v[:, :2].min(axis=0), v[:, :2].max(axis=0)), color=RED, linewidth=2.0)
for gully in model.by_type("IfcWasteTerminal"):
    v, _ = shape(gully)
    ax.plot(*v[:, :2].mean(axis=0), "o", color=RED, markersize=4)

ax.annotate("Run-off to the planted strip", (24, 35.2), (24, 40.5), ha="center", color=INK,
            arrowprops={"arrowstyle": "<-", "color": MUTED, "linewidth": 0.6})
ax.text(52.5, 18.6, "Channel\nand gully", ha="center", va="bottom", color=RED, fontsize=7)
ax.text(93.5, 7, "P.01–P.05", ha="center", va="center", rotation=90, fontsize=7)
ax.text(7.5, 19.6, "Cycle stands", ha="center", fontsize=7)
bar = fig.colorbar(paving, ax=ax, fraction=0.025, pad=0.01)
bar.set_label("Paving level, mm from ±0.00")
bar.outline.set_edgecolor(GRID)
ax.set_xlim(-3, 98)
ax.set_ylim(-4, 44)
ax.set_aspect("equal")
ax.set_xlabel("m")
ax.tick_params(colors=MUTED)
for side in ax.spines.values():
    side.set_color(GRID)
fig.tight_layout()
fig.savefig(sys.argv[2], metadata={"Date": None}, dpi=200)
