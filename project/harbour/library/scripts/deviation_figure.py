"""Chapter 51.1: the cycle stand's meshes side by side, the manufacturer's and three from STEP.

    python deviation_figure.py figure.svg ../manufacturer/RAD-Velo2.obj velo-10.obj velo-2.obj velo-0.5.obj

Each mesh drawn as its triangles' edges in a front view, with a close-up of the top of the bend
below it, and its triangle count. Meshes in millimetres are scaled to metres.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

INK, MUTED = "#1f1f1f", "#6b6b6b"
out, paths = sys.argv[1], sys.argv[2:]
labels = ["Manufacturer's mesh", "STEP at 10 mm", "STEP at 2 mm", "STEP at 0.5 mm"]
figure, axes = plt.subplots(2, len(paths), figsize=(10, 6.4), height_ratios=[2.2, 1], layout="constrained")
for column, (path, label) in enumerate(zip(paths, labels)):
    mesh = trimesh.load(path, force="mesh")
    if mesh.extents.max() > 100:
        mesh.apply_scale(0.001)
    v = mesh.vertices - [mesh.bounds[0][0] + mesh.extents[0] / 2, 0, 0]
    edges = v[mesh.edges_unique][:, :, [0, 2]]
    for ax, zoom in zip(axes[:, column], (False, True)):
        ax.add_collection(LineCollection(edges, colors=INK, linewidths=0.25 if not zoom else 0.4))
        if zoom:
            ax.set_xlim(-0.12, 0.12)
            ax.set_ylim(1.03, 1.16)
        else:
            ax.set_xlim(-0.45, 0.45)
            ax.set_ylim(-0.02, 1.2)
        ax.set_aspect("equal")
        ax.axis("off")
    axes[0, column].set_title(f"{label}\n{len(mesh.faces):,} triangles", fontsize=9, color=INK)
    print(f"{pathlib.Path(path).name}: {len(mesh.faces)} triangles, {mesh.extents[2] * 1000:.1f} mm high")
axes[1, 0].cla()
axes[1, 0].axis("off")
axes[1, 0].text(0.5, 0.5, "Right: the top of each bend,\nenlarged. This mesh has\nsquare corners, so no bend.",
                ha="center", va="center", fontsize=8, color=MUTED, transform=axes[1, 0].transAxes)
figure.savefig(out, metadata={"Date": None})
print("drew", out)
