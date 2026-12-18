"""Figure 47-01: the partitions that meet, on the ground floor and Level 4 (Chapter 47).

Draws each storey's walls in plan from the model's geometry, the IW-100 partitions dark, and marks
the junctions find_junctions.py finds: a circle for a T, a square for a corner.

    python junction_figure.py ARC-07-interiors.ifc 47-01-junctions.svg

Licence: GPL-3.0-or-later.
"""
import itertools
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

INK, MUTED, GRID, BLUE, LIGHT = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#257de0", "#c9c9c9"
TOUCH = 0.005
STOREYS = ["Ground floor", "Level 4"]

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def footprint(element):
    g = ifcopenshell.geom.create_shape(settings, element).geometry
    v = np.array(g.verts).reshape(-1, 3)
    tris = [shapely.geometry.Polygon(v[f][:, :2]) for f in np.array(g.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in tris if t.area > 1e-7])


def ends(rectangle):
    c = list(rectangle.exterior.coords)[:4]
    sides = [shapely.geometry.LineString([c[i], c[(i + 1) % 4]]) for i in range(4)]
    return sorted(sides, key=lambda s: s.length)[:2]


def draw(ax, shape, **style):
    for p in getattr(shape, "geoms", [shape]):
        if p.geom_type == "Polygon" and not p.is_empty:
            ax.fill(*p.exterior.xy, **style)


fig, axes = plt.subplots(1, 2, figsize=(10, 3.0))
for ax, name in zip(axes, STOREYS):
    storey = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == name)
    walls = [w for w in model.by_type("IfcWall") if U.get_container(w) == storey]
    partitions = []
    for w in walls:
        shape = footprint(w)
        is_partition = U.get_type(w) and U.get_type(w).Name == "IW-100"
        draw(ax, shape, color=INK if is_partition else LIGHT, lw=0)
        if is_partition:
            partitions.append(shape.minimum_rotated_rectangle)
    for column in (c for c in model.by_type("IfcColumn") if U.get_container(c) == storey):
        draw(ax, footprint(column), color=LIGHT, lw=0)
    ts = corners = 0
    for ra, rb in itertools.combinations(partitions, 2):
        if ra.distance(rb) > TOUCH:
            continue
        a_end = any(e.distance(rb) < TOUCH for e in ends(ra))
        b_end = any(e.distance(ra) < TOUCH for e in ends(rb))
        point = ra.buffer(TOUCH).intersection(rb.buffer(TOUCH)).centroid
        if a_end and b_end:
            corners += 1
            ax.plot(point.x, point.y, "s", ms=13, mfc="none", mec=BLUE, mew=2)
        else:
            ts += 1
            ax.plot(point.x, point.y, "o", ms=13, mfc="none", mec=BLUE, mew=2)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    label = ", ".join(x for x in (f"{corners} corners" if corners else "", f"{ts} Ts" if ts else "") if x)
    ax.set_title(f"{name}: {label}", color=INK, fontsize=11, loc="left")
fig.legend(handles=[
    plt.Line2D([], [], color=INK, lw=6, label="IW-100 partition"),
    plt.Line2D([], [], color=LIGHT, lw=6, label="Other walls, columns"),
    plt.Line2D([], [], ls="none", marker="s", ms=10, mfc="none", mec=BLUE, mew=2, label="Corner: Butt (Shift+T)"),
    plt.Line2D([], [], ls="none", marker="o", ms=10, mfc="none", mec=BLUE, mew=2, label="T: Extend (Shift+E)"),
], loc="lower center", ncol=4, frameon=False, fontsize=9, labelcolor=INK)
fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.12, wspace=0.05)
fig.savefig(sys.argv[2])
