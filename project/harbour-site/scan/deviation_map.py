"""Draw how far the scan is from the model on the south face and the east gable (Chapter 96).

    python deviation_map.py RHQ-VMW-warehouse-scan.ply ARC-08-warehouse-existing.ifc deviation.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors
import matplotlib.pyplot as plt
import numpy as np

import ifcopenshell

from compare_scan import NEAR, faces, read_ply

CELL = 0.25                                         # metres
LIMIT = 50                                          # the colour scale runs from -50 to +50 mm
INK, MUTED = "#1f1f1f", "#6b6b6b"
DIVERGING = matplotlib.colors.LinearSegmentedColormap.from_list("in-out", ["#257de0", "#efefef", "#ec4647"])


def grid(points, normal, on, lo, hi):
    """The mean distance of the scan from the modelled face, in mm, cell by cell; empty cells NaN."""
    axis = 0 if normal[0] == 0 else 1
    distance = (points - on) @ normal
    inside = (points[:, axis] > lo[axis] + NEAR) & (points[:, axis] < hi[axis] - NEAR)   # clear of the corners
    mine = (np.abs(distance) < NEAR) & inside
    u, z, d = points[mine, axis], points[mine, 2], distance[mine] * 1000
    u_edges = np.arange(lo[axis], hi[axis] + CELL, CELL)
    z_edges = np.arange(lo[2], hi[2] + CELL, CELL)
    total, _, _ = np.histogram2d(u, z, [u_edges, z_edges], weights=d)
    count, _, _ = np.histogram2d(u, z, [u_edges, z_edges])
    with np.errstate(invalid="ignore"):
        return u_edges, z_edges, (total / count).T


def main(ply, ifc, svg):
    points = read_ply(ply)
    model = ifcopenshell.open(ifc)
    found = faces(model)
    figure, panels = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [32, 14]},
                                  layout="constrained")
    for panel, (name, title) in zip(panels, [("south", "South face"), ("east", "East gable")]):
        normal, on, lo, hi = found[name]
        u, z, mean = grid(points, np.array(normal, float), np.array(on, float), lo, hi)
        mesh = panel.pcolormesh(u, z, mean, cmap=DIVERGING, vmin=-LIMIT, vmax=LIMIT, rasterized=True)
        panel.set_aspect("equal")
        panel.set_title(title, loc="left", color=INK, fontsize=11)
        panel.set_xlabel("along the face (m)" if name == "south" else "along the gable (m)", color=MUTED, fontsize=9)
        panel.tick_params(colors=MUTED, labelsize=8, length=3)
        for spine in panel.spines.values():
            spine.set_visible(False)
    panels[0].set_ylabel("height (m)", color=MUTED, fontsize=9)
    bar = figure.colorbar(mesh, ax=panels, shrink=0.8, pad=0.02)
    bar.set_label("scan from model face (mm), + outward", color=MUTED, fontsize=9)
    bar.ax.tick_params(colors=MUTED, labelsize=8)
    bar.outline.set_visible(False)
    figure.savefig(svg, dpi=200)


if __name__ == "__main__":
    main(*sys.argv[1:4])
