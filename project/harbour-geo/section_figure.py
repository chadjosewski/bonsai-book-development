"""Draw the boreholes in section, west to east, with the raft, the water and the gravel's plane (Chapter 94).

    python section_figure.py section.svg      # beside GEO-01-boreholes.ifc and ARC-28-sustainability.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
COLOURS = {"MG": "#c9b79c", "CLAY": "#8f9db0", "SAGR": "#e3c46a"}
NAMES = {"MG": "Made ground", "CLAY": "Alluvial clay", "SAGR": "Rhine gravels"}
WATER, RAFT = "#257de0", "#1f1f1f"
WIDTH = 2.0                                            # how wide to draw a borehole's column, in metres

geo = ifcopenshell.open("GEO-01-boreholes.ifc")
architecture = ifcopenshell.open("ARC-28-sustainability.ifc")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

figure, axes = plt.subplots(figsize=(10, 4.6), layout="constrained")
for borehole in sorted(geo.by_type("IfcBorehole"), key=lambda b: b.Name):
    x, _, collar = P.get_local_placement(borehole.ObjectPlacement)[:3, 3]
    for stratum in U.get_decomposition(borehole):
        bottom = P.get_local_placement(stratum.ObjectPlacement)[2, 3]
        top = bottom + U.get_pset(stratum, "Qto_LinearStratumBaseQuantities", "Length")
        axes.add_patch(plt.Rectangle((x - WIDTH / 2, bottom), WIDTH, top - bottom, color=COLOURS[stratum.Tag],
                                     linewidth=0))
    water = collar - U.get_pset(borehole, "Pset_BoreholeCommon", "GroundwaterDepth")
    axes.plot([x - WIDTH, x + WIDTH], [water, water], color=WATER, linewidth=1.5)
    axes.text(x, collar + 0.3, borehole.Name, ha="center", fontsize=8, color=INK)

raft = next(s for s in architecture.by_type("IfcSlab") if U.get_type(s) and U.get_type(s).Name == "RF-400")
verts = np.array(ifcopenshell.geom.create_shape(settings, raft).geometry.verts).reshape(-1, 3)
x0, x1, z0, z1 = verts[:, 0].min(), verts[:, 0].max(), verts[:, 2].min(), verts[:, 2].max()
axes.add_patch(plt.Rectangle((x0, z0), x1 - x0, z1 - z0, color=RAFT, linewidth=0))
axes.text(x0 + 1, z1 + 0.2, f"Building A's raft, underside {z0:+.2f}", fontsize=8, color=INK)

handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLOURS.values()] + [plt.Line2D([], [], color=WATER)]
axes.legend(handles, list(NAMES.values()) + ["Groundwater"], loc="lower left", bbox_to_anchor=(0.58, 0.05), fontsize=8, frameon=False,
            labelcolor=INK)
axes.set_xlim(-10, 105)
axes.set_ylim(-9, 1.5)
axes.set_xlabel("x (m), west to east; the boreholes are drawn at their x, whatever their y", fontsize=8, color=MUTED)
axes.set_ylabel("height (m) from ±0.00", fontsize=8, color=MUTED)
axes.grid(color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
axes.tick_params(colors=MUTED, labelsize=8, length=3)
for spine in axes.spines.values():
    spine.set_visible(False)
figure.savefig(sys.argv[1])
