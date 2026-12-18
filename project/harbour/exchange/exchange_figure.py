"""Figure 70-01: each issue of each firm's model against the exchange agreement (Chapter 70).

Runs check_model.report() on every issue in the repository and draws one row per issue, one column
per check: light blue where it passes, red with what's wrong where it doesn't.

    python harbour/exchange/exchange_figure.py 70-01-exchange-checks.svg     (from project/)

Licence: GPL-3.0-or-later.
"""
import re
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from check_model import report

INK, MUTED, LIGHT, RED = "#1f1f1f", "#6b6b6b", "#9ec5f4", "#ec4647"
ISSUES = ["harbour-str/STR-01-structure.ifc", "harbour-str/STR-02-analysis.ifc",
          "harbour-mec/MEC-01-mechanical.ifc", "harbour-mec/MEC-03-handover.ifc",
          "harbour-plu/PLU-01-plumbing.ifc", "harbour-plu/PLU-02-plumbing.ifc", "harbour-plu/PLU-03-systems.ifc",
          "harbour-ele/ELE-01-electrical.ifc", "harbour-ele/ELE-01-patched.ifc", "harbour-ele/ELE-02-circuits.ifc"]
# (column, the start of report()'s message for it)
CHECKS = [("Schema", "schema"), ("Length unit", "length unit"), ("Map conversion", "map conversion"),
          ("Storeys", "storey"), ("No proxies", r"\d+ proxies"), ("No duplicate types", r"\d+ duplicate types"),
          ("Property sets not shared", r"\d+ property sets shared"), ("Elements typed", r"\d+ elements without")]

fig, ax = plt.subplots(figsize=(10, 4.6))
for i, path in enumerate(ISSUES):
    problems = report(path, "harbour/ARC-01-setup.ifc")
    for j, (_, pattern) in enumerate(CHECKS):
        found = [p for p in problems if re.match(pattern, p)]
        colour = RED if found else LIGHT
        ax.add_patch(Rectangle((j + 0.05, i + 0.08), 0.9, 0.84, fc=colour, ec="white"))
        if found:
            text = f"{len(found)} wrong" if pattern == "storey" else found[0].split(",")[0].split(" ")[0]
        else:
            text = "ok"
        ax.text(j + 0.5, i + 0.5, text, ha="center", va="center", fontsize=8, color="white" if found else INK)
ax.set_xlim(0, len(CHECKS)); ax.set_ylim(len(ISSUES), 0)
ax.set_yticks([i + 0.5 for i in range(len(ISSUES))], [p.split("/")[-1][:-4] for p in ISSUES], fontsize=9, color=INK)
ax.set_xticks([j + 0.5 for j in range(len(CHECKS))], [textwrap.fill(c, 13) for c, _ in CHECKS], fontsize=8,
              color=INK)
ax.xaxis.tick_top()
ax.tick_params(length=0)
for side in ax.spines.values():
    side.set_visible(False)
fig.text(0.99, 0.02, "Numbers: how many elements, types, property sets or storeys are wrong", ha="right",
         fontsize=8, color=MUTED)
fig.subplots_adjust(left=0.2, right=0.99, top=0.88, bottom=0.08)
fig.savefig(sys.argv[1])
