"""Chapter 91: the architecture model's history, checkpoint by checkpoint, as one table.

    python history.py ../ARC-28-sustainability.ifc history.csv [history.svg]

Opens every ARC-*.ifc checkpoint in the folder of the one given, up to it, in order, and counts what each holds: the
file's size and entities, the physical elements, the property sets, classifications, drawings
(annotation and documentation), and the 4D/5D data. One row per checkpoint, saved as CSV; with a
third argument, a chart of how each part grew. Every row is one file opened and closed, so the
whole history needs no more memory than the largest checkpoint.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import pandas

import ifcopenshell

last, out = pathlib.Path(sys.argv[1]), sys.argv[2]
rows = []
for path in sorted(p for p in last.parent.glob("ARC-*.ifc") if p.name <= last.name):
    model = ifcopenshell.open(str(path))
    count = lambda cls: len(model.by_type(cls))  # noqa: E731
    rows.append({
        "Checkpoint": path.stem[:6], "Name": path.stem[7:], "MB": round(path.stat().st_size / 1e6, 2),
        "Entities": len(list(model)), "Elements": count("IfcElement") - count("IfcFeatureElement"),
        "Openings": count("IfcFeatureElement"), "Spaces": count("IfcSpace"), "Types": count("IfcTypeProduct"),
        "Property sets": count("IfcPropertySet") + count("IfcElementQuantity"),
        "Classified": count("IfcRelAssociatesClassification"),
        "Drawing items": count("IfcAnnotation"), "Cost items": count("IfcCostItem"), "Tasks": count("IfcTask")})
history = pandas.DataFrame(rows)
history.to_csv(out, index=False)
print(history.drop(columns="Name").to_string(index=False))
grown = history.set_index("Checkpoint")["Entities"].diff().sort_values(ascending=False).head(3)
print("Most entities added:", ", ".join(f"{k} (+{int(v):,})" for k, v in grown.items()))

if len(sys.argv) > 3:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
    panels = [("Entities", "Entities in the file"), ("Elements", "Physical elements"),
              ("Property sets", "Property and quantity sets"), ("Classified", "Classification links"),
              ("Drawing items", "Annotations and drawings"), ("Tasks", "Tasks and cost items")]
    figure, axes = plt.subplots(2, 3, figsize=(10, 5.6), sharex=True, layout="constrained")
    x = range(len(history))
    for ax, (column, title) in zip(axes.flat, panels):
        ax.plot(x, history[column], color="#257de0", linewidth=2)
        if column == "Tasks":
            ax.plot(x, history["Cost items"], color="#ec4647", linewidth=2)
            ax.text(len(history) - 1, history["Cost items"].iloc[-1], " cost", color="#ec4647", fontsize=8, va="center")
            ax.text(len(history) - 1, history["Tasks"].iloc[-1], " tasks", color="#257de0", fontsize=8, va="bottom")
        ax.set_title(title, fontsize=9, color=INK, loc="left")
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.tick_params(colors=MUTED, labelsize=7)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.set_ylim(bottom=0)
    for ax in axes[1]:
        ax.set_xticks(list(x)[::3], [c[4:] for c in history["Checkpoint"]][::3])
        ax.set_xlabel("Checkpoint (ARC-)", fontsize=8, color=MUTED)
    figure.savefig(sys.argv[3], metadata={"Date": None})
    print("drew", sys.argv[3])
