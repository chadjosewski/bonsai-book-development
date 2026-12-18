"""Figure 98-01: what each container must meet, and where it stands (Chapter 98).

One row per container in the deliverables register, one column per specification in the design
and tender IDS files. A cell is the specification's result on the container's current model, without its demolished
elements as check_register.py takes them out, if the
register requires it at either stage, and blank if it doesn't.

    python bep/coverage_figure.py 98-01-register.svg

Licence: GPL-3.0-or-later.
"""
import csv
import textwrap
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import ifcopenshell
from ifctester import ids

from check_register import standing   # requirements apply to what will stand (BEP § 4)

INK, MUTED, GRID, BLUE, RED = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#257de0", "#ec4647"
HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
FILES = ["ids/RHQ-EIR-design.ids", "ids/RHQ-EIR-tender.ids"]

rows = {}
with open(HERE / "RHQ-deliverables.csv", newline="", encoding="utf-8") as stream:
    for row in csv.DictReader(stream):
        entry = rows.setdefault(row["Container"], {"discipline": row["Discipline"], "file": row["File"], "required": set()})
        entry["required"] |= {r for r in row["Requirements"].split(";") if r}
columns = [(f, s.name) for f in FILES for s in ids.open(str(PROJECT / f)).specifications]

cells = {}
for container, entry in rows.items():
    model = None
    for f in FILES:
        if f not in entry["required"]:
            continue
        model = model or standing(ifcopenshell.open(PROJECT / entry["file"]))
        specification = ids.open(str(PROJECT / f))
        specification.validate(model)
        for s in specification.specifications:
            cells[container, (f, s.name)] = ("n/a", 0) if not s.applicable_entities else \
                ("pass", 0) if s.status else ("fail", len(s.failed_entities))

fig, ax = plt.subplots(figsize=(10, 4.0))
for i, container in enumerate(rows):
    for j, column in enumerate(columns):
        status, failed = cells.get((container, column), (None, 0))
        if status is None:
            ax.add_patch(Rectangle((j, i), 1, 1, fc="white", ec=GRID))
            continue
        colour = {"pass": BLUE, "fail": RED, "n/a": GRID}[status]
        ax.add_patch(Rectangle((j + 0.06, i + 0.08), 0.88, 0.84, fc=colour, ec="white"))
        text = {"pass": "pass", "fail": f"{failed} fail", "n/a": "n/a"}[status]
        ax.text(j + 0.5, i + 0.5, text, ha="center", va="center", fontsize=8, color="white" if status != "n/a" else INK)
ax.set_xlim(0, len(columns)); ax.set_ylim(len(rows), 0)
ax.set_yticks([i + 0.5 for i in range(len(rows))],
              [f"{rows[c]['discipline']}  {c.split('-')[1]}" for c in rows], fontsize=9, color=INK)
ax.set_xticks([j + 0.5 for j in range(len(columns))], [textwrap.fill(name, 15) for _, name in columns],
              fontsize=8, color=INK, va="top")
split = sum(1 for f, _ in columns if f == FILES[0])
ax.axvline(split, color=INK, lw=1)
ax.text(split / 2, -0.25, "Design stage IDS", ha="center", fontsize=9, color=MUTED)
ax.text(split + (len(columns) - split) / 2, -0.25, "Tender stage IDS", ha="center", fontsize=9, color=MUTED)
ax.tick_params(length=0)
for side in ax.spines.values():
    side.set_visible(False)
fig.text(0.99, 0.02, "Blank: not required of this container.   n/a: nothing in the model it applies to", ha="right", fontsize=8, color=MUTED)
fig.subplots_adjust(left=0.17, right=0.99, top=0.93, bottom=0.25)
fig.savefig(sys.argv[1])
