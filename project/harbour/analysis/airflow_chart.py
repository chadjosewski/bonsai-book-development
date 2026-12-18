"""Supply air per square metre in each of Building A's rooms with air terminals (Chapter 91).

The same join as airflow.ipynb: the mechanical model's terminals put in the architecture model's rooms.

    python airflow_chart.py airflow.svg

Licence: GPL-3.0-or-later.
"""
import multiprocessing
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.ifcopenshell_wrapper as W
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
BAR, LOW = "#257de0", "#ec4647"
MINIMUM = 4.0                                     # m³/(h·m²), illustrative, as in the notebook

PROJECT = pathlib.Path(__file__).resolve().parents[2]
architecture = ifcopenshell.open(PROJECT / "harbour" / "ARC-28-sustainability.ifc")
mechanical = ifcopenshell.open(PROJECT / "harbour-mec" / "MEC-03-handover.ifc")
spaces = pd.DataFrame([{"space": s.GlobalId, "number": s.Name, "use": s.LongName,
                        "area": U.get_pset(s, "Qto_SpaceBaseQuantities", "NetFloorArea")}
                       for s in architecture.by_type("IfcSpace")])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
settings.set("iterator-output", W.NATIVE)
tree = ifcopenshell.geom.tree()
tree.add_iterator(ifcopenshell.geom.iterator(settings, architecture, multiprocessing.cpu_count(),
                                             include=architecture.by_type("IfcSpace")))
rows = []
for terminal in mechanical.by_type("IfcAirTerminal"):
    point = tuple(float(v) for v in P.get_local_placement(terminal.ObjectPlacement)[:3, 3])
    inside = [e for e in tree.select(point) if e.is_a("IfcSpace")]
    rows.append({"space": inside[0].GlobalId if inside else None,
                 "flow": U.get_pset(terminal, "Pset_AirTerminalOccurrence", "AirFlowRate") * 3600})
supply = pd.DataFrame(rows).groupby("space")["flow"].sum().reset_index()
rooms = spaces.merge(supply, on="space").sort_values("number")
rooms["per_m2"] = rooms["flow"] / rooms["area"]

figure, axes = plt.subplots(figsize=(9, 3.8), layout="constrained")
labels = [f"{n}\n{u}" for n, u in zip(rooms["number"], rooms["use"])]
colours = [LOW if u.startswith("Office") and v < MINIMUM else BAR for u, v in zip(rooms["use"], rooms["per_m2"])]
axes.bar(labels, rooms["per_m2"], color=colours, width=0.6)
axes.axhline(MINIMUM, color=INK, linewidth=1, linestyle=(0, (4, 3)), label=f"Office minimum, {MINIMUM:g} (illustrative)")
axes.bar([0], [0], color=LOW, label="Office below the minimum")
axes.legend(loc="upper left", bbox_to_anchor=(0, 1.12), ncols=2, fontsize=8, frameon=False, labelcolor=INK)
axes.set_ylabel("supply air, m³/(h·m²)", fontsize=8, color=MUTED)
axes.tick_params(axis="x", labelsize=7, colors=INK, length=0)
axes.tick_params(axis="y", labelsize=8, colors=MUTED, length=3)
axes.grid(axis="y", color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
for spine in axes.spines.values():
    spine.set_visible(False)
figure.savefig(sys.argv[1])
print(rooms[["number", "use", "per_m2"]].round(1).to_string(index=False))
