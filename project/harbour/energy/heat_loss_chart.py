"""Chart Building A's heat loss by element, from heat_loss.py's output (Chapter 81).

    python heat_loss_chart.py heat-loss.svg      # beside ARC-28-sustainability.ifc

Licence: GPL-3.0-or-later.
"""
import pathlib
import re
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
BAR, OPTION = "#257de0", "#9ec5f4"
INSULATED = 120                       # W/K: the car park soffit with 160 mm of mineral wool (the chapter's estimate)

script = pathlib.Path(__file__).with_name("heat_loss.py")
output = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True).stdout
names = {"N": "North façade", "E": "East façade", "S": "South façade", "W": "West façade",
         "Roof": "Roof", "Car park": "Floor over the car park"}
values = {names[m.group(1)]: int(m.group(2)) for m in re.finditer(r"^(N|E|S|W|Roof|Car park) .*H\s+(\d+) W/K", output, re.M)}
order = sorted(values, key=values.get)

figure, axes = plt.subplots(figsize=(8, 3.6), layout="constrained")
axes.barh(order, [values[n] for n in order], color=BAR, height=0.6)
for y, name in enumerate(order):
    axes.text(values[name] + 15, y, f"{values[name]:,} W/K", va="center", fontsize=8, color=INK)
y = order.index("Floor over the car park")
axes.barh(y - 0.42, INSULATED, color=OPTION, height=0.22)
axes.text(INSULATED + 15, y - 0.42, f"about {INSULATED} W/K with 160 mm of insulation under it", va="center",
          fontsize=8, color=INK)
axes.set_xlabel(f"transmission heat loss H (W/K); all six add up to {sum(values.values()):,}", fontsize=8,
                color=MUTED)
axes.tick_params(colors=INK, labelsize=8, length=0)
axes.tick_params(axis="x", colors=MUTED)
axes.grid(axis="x", color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
axes.set_xlim(0, 1650)
for spine in axes.spines.values():
    spine.set_visible(False)
figure.savefig(sys.argv[1])
