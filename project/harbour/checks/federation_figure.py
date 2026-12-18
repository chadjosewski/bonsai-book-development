"""Chapter 66: where each consultant model sits, in plan and in height, against the architecture.

    python federation_figure.py harbour/ARC-25-linked.ifc federation.svg harbour-*/[A-Z]*-01-*.ifc

Left: each model's elements in plan, as the outline round all their vertices, over the
architecture's. Right: each model's storeys as ticks beside the architecture's, so a model set out
from the wrong datum stands out before anyone opens it. Prints both, per model.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402
import shapely.geometry  # noqa: E402

import ifcopenshell  # noqa: E402
import ifcopenshell.geom  # noqa: E402
import ifcopenshell.util.placement as P  # noqa: E402

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
COLOURS = ["#257de0", "#ec4647", "#e3a33a", "#3aa76d", "#8a63d2", "#6b6b6b"]
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def footprint(model):
    """The outline round every element's vertices, in plan, and the lowest and highest points."""
    points = []
    iterator = ifcopenshell.geom.iterator(settings, model, include=model.by_type("IfcElement"))
    if iterator.initialize():
        while True:
            points.append(np.array(iterator.get().geometry.verts).reshape(-1, 3))
            if not iterator.next():
                break
    points = np.vstack(points)
    return shapely.geometry.MultiPoint(points[:, :2]).convex_hull, points[:, 2].min(), points[:, 2].max()


def storeys(model):
    return {s.Name: float(P.get_local_placement(s.ObjectPlacement)[2, 3]) for s in model.by_type("IfcBuildingStorey")}


ours_path, out, *theirs_paths = sys.argv[1:]
ours = ifcopenshell.open(ours_path)
ours_storeys = storeys(ours)
ours_outline, _, _ = footprint(ours)
figure, (plan, height) = plt.subplots(1, 2, figsize=(10, 4.6), width_ratios=[2.2, 1], layout="constrained")
plan.fill(*ours_outline.exterior.xy, color=GRID, linewidth=0)
plan.plot(*ours_outline.exterior.xy, color=MUTED, linewidth=0.8)
for z in ours_storeys.values():
    height.plot([-0.4, 0.4], [z, z], color=MUTED, linewidth=1.2)
height.text(0, max(ours_storeys.values()) + 1.2, "ARC", ha="center", fontsize=8, color=MUTED)

print(f"{'Model':<24}{'elements':>9}  {'plan, m':>22}  {'heights, m':>16}  storeys against ours")
for column, path in enumerate(sorted(pathlib.Path(p) for p in theirs_paths), start=1):
    model = ifcopenshell.open(path)
    outline, low, high = footprint(model)
    colour = COLOURS[(column - 1) % len(COLOURS)]
    code = path.name[:3]
    for polygon in getattr(outline, "geoms", [outline]):
        plan.plot(*polygon.exterior.xy, color=colour, linewidth=1.2, label=code)
    x0, y0, x1, y1 = outline.bounds
    offsets = sorted({round(z - ours_storeys[n], 3) for n, z in storeys(model).items() if n in ours_storeys})
    for name, z in storeys(model).items():
        height.plot([column - 0.4, column + 0.4], [z, z], color=colour, linewidth=1.2)
    height.text(column, max(ours_storeys.values()) + 1.2, code, ha="center", fontsize=8, color=colour)
    shift = "none" if not offsets else ", ".join(f"{o + 0.0:+.3f}" for o in offsets)   # + 0.0: no -0.000
    print(f"{path.name:<24}{len(model.by_type('IfcElement')):>9}  x {x0:6.1f} to {x1:5.1f}, y {y0:5.1f} to {y1:5.1f}"
          f"  {low:6.2f} to {high:5.2f}  {shift}")

plan.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncols=len(theirs_paths) + 1,
            handles=[plt.Rectangle((0, 0), 1, 1, color=GRID, label="ARC")] + plan.get_legend_handles_labels()[0])
plan.set_aspect("equal")
plan.set_title("In plan: each model's extent over the architecture's", loc="left", fontsize=9, color=INK)
plan.tick_params(labelsize=7, colors=MUTED)
for spine in plan.spines.values():
    spine.set_color(GRID)
height.set_title("Storeys, m", loc="left", fontsize=9, color=INK)
height.set_xticks([])
height.set_xlim(-0.8, len(theirs_paths) + 0.8)
height.tick_params(labelsize=7, colors=MUTED)
height.grid(axis="y", color=GRID, linewidth=0.6)
for spine in height.spines.values():
    spine.set_color(GRID)
figure.savefig(out, metadata={"Date": None})
print("drew", out)
