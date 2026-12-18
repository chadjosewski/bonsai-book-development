"""How the architecture model grows, checkpoint by checkpoint: elements by kind (Chapter 43).

    python growth.py growth.svg

Licence: GPL-3.0-or-later.
"""
import pathlib
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import ifcopenshell

HERE = pathlib.Path(__file__).resolve().parent
HARBOUR = HERE.parent
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
KINDS = {"Walls": ["IfcWall"], "Slabs, roofs, coverings": ["IfcSlab", "IfcRoof", "IfcCovering"],
         "Columns, beams, members": ["IfcColumn", "IfcBeam", "IfcMember"],
         "Curtain wall plates": ["IfcPlate"], "Doors and windows": ["IfcDoor", "IfcWindow"],
         "Spaces": ["IfcSpace"], "Annotation and drawings": ["IfcAnnotation"]}
COLOURS = ["#257de0", "#9ec5f4", "#1f1f1f", "#8f9db0", "#ec4647", "#2e8b57", "#e3a21a"]

steps, counts, sizes = [], {k: [] for k in KINDS}, []
for path in sorted(HARBOUR.glob("ARC-*.ifc")):
    model = ifcopenshell.open(path)
    steps.append(int(re.match(r"ARC-(\d+)", path.name).group(1)))
    for kind, classes in KINDS.items():
        counts[kind].append(sum(len(model.by_type(c, include_subtypes=False)) for c in classes))
    sizes.append(path.stat().st_size / 1e6)
    print(path.name, {k: v[-1] for k, v in counts.items()}, f"{sizes[-1]:.1f} MB")

figure, (top, bottom) = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True, height_ratios=[3, 1], layout="constrained")
for (kind, values), colour in zip(counts.items(), COLOURS):
    top.plot(steps, values, color=colour, linewidth=2, label=kind)
top.set_ylabel("elements", fontsize=8, color=MUTED)
top.legend(loc="upper left", fontsize=7, frameon=False, labelcolor=INK, ncols=2)
bottom.bar(steps, sizes, color="#8f9db0", width=0.6)
bottom.set_ylabel("file (MB)", fontsize=8, color=MUTED)
bottom.set_xticks(steps)
bottom.set_xlabel("architecture checkpoint, ARC-01 to ARC-28", fontsize=8, color=MUTED)
for axes in (top, bottom):
    axes.grid(color=GRID, linewidth=0.6)
    axes.set_axisbelow(True)
    axes.tick_params(colors=MUTED, labelsize=7, length=3)
    for spine in axes.spines.values():
        spine.set_visible(False)
figure.savefig(sys.argv[1])
