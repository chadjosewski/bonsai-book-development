"""Run the design-stage IDS on every architecture checkpoint, and chart each requirement's share met (Chapter 55).

    python ids_history.py history.svg      # from project/harbour/checks

Licence: GPL-3.0-or-later.
"""
import pathlib
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import ifcopenshell
from ifctester import ids

HERE = pathlib.Path(__file__).resolve().parent
HARBOUR = HERE.parent
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
COLOURS = ["#257de0", "#ec4647", "#e3a21a", "#2e8b57", "#8f9db0"]

checkpoints = sorted(HARBOUR.glob("ARC-*.ifc"))
history = {}
for path in checkpoints:
    step = int(re.match(r"ARC-(\d+)", path.name).group(1))
    spec = ids.open(str(HARBOUR / "ids" / "RHQ-EIR-design.ids"))
    spec.validate(ifcopenshell.open(path))
    for s in spec.specifications:
        total = len(s.passed_entities) + len(s.failed_entities)
        # Nothing to check: a required specification ("at least one") fails, an optional or prohibited one passes.
        share = (100.0 if s.status else 0.0) if total == 0 else 100 * len(s.passed_entities) / total
        history.setdefault(s.name, {})[step] = share
    print(path.name, " ".join(f"{history[s.name][step]:5.1f}" for s in spec.specifications))

figure, axes = plt.subplots(figsize=(9, 3.8), layout="constrained")
for index, ((name, values), colour) in enumerate(zip(history.items(), COLOURS)):
    steps = sorted(values)
    axes.plot(steps, [values[s] for s in steps], color=colour, linewidth=4 if index == 0 else 2,
              linestyle="-" if index != 1 else (0, (3, 2)), marker="o", markersize=3, label=name)
axes.set_xticks(sorted({s for v in history.values() for s in v}))
axes.set_xlabel("architecture checkpoint, ARC-01 to ARC-33", fontsize=8, color=MUTED)
axes.set_ylabel("entities meeting it (%)", fontsize=8, color=MUTED)
axes.set_ylim(-5, 105)
axes.tick_params(colors=MUTED, labelsize=7, length=3)
axes.grid(color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
axes.legend(loc="lower right", fontsize=7, frameon=False, labelcolor=INK)
for spine in axes.spines.values():
    spine.set_visible(False)
figure.savefig(sys.argv[1])
