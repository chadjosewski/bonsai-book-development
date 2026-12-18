"""Chapter 85: the tool's rules, drawn. Builds curtain walls on four guide lines in a test model and
cuts each in plan at mid-height; then a guide with a skewed corner, which the tool refuses.

    python guide_shapes_figure.py guide-shapes.svg

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import ifcopenshell.geom  # noqa: E402
import ifcopenshell.util.element as U  # noqa: E402

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(TOOLS / "corner_curtain_wall" / "tests"))
from conftest import make_model  # noqa: E402
from corner_curtain_wall.core import CornerError, add_corner_curtain_wall  # noqa: E402

INK, MUTED, GLASS, GUIDE = "#1f1f1f", "#6b6b6b", "#9ec5f4", "#ec4647"
HEIGHT = 3.4
GUIDES = [("Straight, 12 m", [(0, 0), (12, 0)]),
          ("L: a 6 m return", [(0, 6), (0, 0), (12, 0)]),
          ("U: two returns", [(0, 0), (12, 0), (12, 6), (0, 6)]),
          ("An inside and an outside corner", [(0, 0), (8, 0), (8, 4), (16, 4)])]
ZOOMS = [(1, (0, 0), "The L's corner: no post, the return's glass runs through"),
         (3, (8, 4), "The inside corner")]
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def cut(wall, z):
    """Each part's section at height z, as (kind, polygons)."""
    out = []
    for part in U.get_decomposition(wall):
        g = ifcopenshell.geom.create_shape(settings, part).geometry
        mesh = trimesh.Trimesh(np.array(g.verts).reshape(-1, 3), np.array(g.faces).reshape(-1, 3))
        section = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
        if section is None:
            continue
        planar, _ = section.to_2D(to_2D=np.eye(4))
        out.append(("glass" if part.is_a("IfcPlate") else "mullion", planar.polygons_full))
    return out


model, storey, mullion, glass = make_model()
z = storey.Elevation + HEIGHT / 2
sections = []
for title, points in GUIDES:
    wall = add_corner_curtain_wall(model, storey, points, HEIGHT, mullion, glass)
    parts = U.get_decomposition(wall)
    kinds = sorted({p.is_a() for p in parts})
    print(f"{title:<34} {len(parts):3d} parts: "
          + ", ".join(f"{sum(1 for p in parts if p.is_a() == k)} {k[3:]}" for k in kinds))
    sections.append((title, points, cut(wall, z)))
try:
    add_corner_curtain_wall(model, storey, [(0, 0), (10, 0), (14, 5)], HEIGHT, mullion, glass)
except CornerError as error:
    print(f"{'A skewed corner':<34} refused: {error}")


def draw(axes, points, parts, window=None):
    xs, ys = zip(*points)
    axes.plot(xs, ys, color=GUIDE, linewidth=0.8, linestyle=(0, (4, 2)), zorder=3)
    for kind, polygons in parts:
        for polygon in polygons:
            if window:                                   # close up: the true sections
                axes.fill(*polygon.exterior.xy, color=GLASS if kind == "glass" else INK, linewidth=0)
            elif kind == "glass":                        # the whole wall: glass as a line, mullions as dots
                axes.plot(*polygon.exterior.xy, color=GLASS, linewidth=2.2, solid_capstyle="butt")
            else:
                axes.plot(*polygon.centroid.coords[0], marker="s", markersize=2.6, color=INK)
    if window:
        cx, cy = window
        axes.set_xlim(cx - R, cx + R)
        axes.set_ylim(cy - R, cy + R)
    else:                                                # room round a flat shape, so its dots show
        axes.set_ylim(min(ys) - 1.5, max(ys) + 1.5)
        axes.set_xlim(min(xs) - 0.5, max(xs) + 0.5)
    axes.set_aspect("equal")
    axes.axis("off")


R = 1.9                                                  # the close-ups: 3.8 m across
figure = plt.figure(figsize=(10, 6.2), layout="constrained")
grid = figure.add_gridspec(2, 4, height_ratios=[1, 1.15])
for i, (title, points, parts) in enumerate(sections):
    axes = figure.add_subplot(grid[0, i])
    draw(axes, points, parts)
    axes.set_title(title, fontsize=8, color=INK, loc="left")
for j, (index, centre, title) in enumerate(ZOOMS):
    axes = figure.add_subplot(grid[1, 2 * j:2 * j + 2])
    _, points, parts = sections[index]
    draw(axes, points, parts, centre)
    axes.set_title(f"{title}, {2 * R:.1f} m across", fontsize=8, color=INK, loc="left")
figure.savefig(sys.argv[1], metadata={"Date": None})
print("drew", sys.argv[1])
