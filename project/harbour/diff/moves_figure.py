"""Chapter 72: the plumbing's reissue in section, before and after: each sanitary terminal's height
against the architecture's floors, so the move measure_moves.py counts can be seen.

    python moves_figure.py ../ARC-25-linked.ifc ../../harbour-plu/PLU-01-plumbing.ifc \
        ../../harbour-plu/PLU-02-plumbing.ifc moves.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import ifcopenshell  # noqa: E402
import ifcopenshell.geom  # noqa: E402
import ifcopenshell.util.placement as P  # noqa: E402

INK, MUTED, GRID, OLD, NEW = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#ec4647", "#257de0"
architecture, before, after, out = sys.argv[1:5]
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def bottoms(path):
    """Each sanitary terminal's lowest point and its x, by GlobalId."""
    model = ifcopenshell.open(path)
    found = {}
    for e in model.by_type("IfcSanitaryTerminal"):
        v = np.array(ifcopenshell.geom.create_shape(settings, e).geometry.verts).reshape(-1, 3)
        found[e.GlobalId] = (v[:, 0].mean(), v[:, 2].min(), e.Name)
    return found


arc = ifcopenshell.open(architecture)
floors = {s.Name: float(P.get_local_placement(s.ObjectPlacement)[2, 3]) for s in arc.by_type("IfcBuildingStorey")
          if s.Name in ("B1", "Ground floor", "Level 1", "Level 2", "Level 3", "Level 4", "Level 5")}
old, new = bottoms(before), bottoms(after)
lifted = [old[g][1] - min(floors.values(), key=lambda f: abs(f - old[g][1])) for g in old]
print(f"{len(old)} sanitary terminals; before: {min(lifted):+.3f} to {max(lifted):+.3f} m off the nearest floor; "
      f"after: {min(new[g][1] - old[g][1] for g in old if g in new):+.3f} m moved")

figure, axes = plt.subplots(figsize=(9, 5.2), layout="constrained")
for name, z in floors.items():
    axes.axhline(z, color=MUTED, linewidth=0.8)
    axes.text(49.5, z + 0.12, f"{name}  {z:+.2f}", fontsize=7, color=MUTED, va="bottom", ha="right")
for g, (x, z, _) in old.items():
    axes.plot(x, z, marker="o", markersize=5, markerfacecolor="none", markeredgecolor=OLD, linestyle="none")
    if g in new:
        axes.annotate("", xy=(new[g][0], new[g][1]), xytext=(x, z),
                      arrowprops={"arrowstyle": "->", "color": MUTED, "linewidth": 0.6, "shrinkA": 3, "shrinkB": 3})
        axes.plot(new[g][0], new[g][1], marker="o", markersize=4, color=NEW, linestyle="none")
axes.plot([], [], marker="o", markersize=5, markerfacecolor="none", markeredgecolor=OLD, linestyle="none",
          label="PLU-01: the bottom of each WC and basin")
axes.plot([], [], marker="o", markersize=4, color=NEW, linestyle="none", label="PLU-02, the same elements")
axes.legend(loc="upper left", fontsize=7, frameon=False)
axes.set_xlim(-1, 50)
axes.set_xlabel("x along Building A, m", fontsize=8, color=MUTED)
axes.set_ylabel("height, m", fontsize=8, color=MUTED)
axes.tick_params(labelsize=7, colors=MUTED)
for spine in axes.spines.values():
    spine.set_color(GRID)
figure.savefig(out, metadata={"Date": None})
print("drew", out)
