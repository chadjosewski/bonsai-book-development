"""Draw RHQ-context.geojson on the map grid, as a GIS would show it (Chapter 97).

    python map_figure.py RHQ-context.geojson map.svg

Licence: GPL-3.0-or-later.
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pyproj

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
BUILDING, ROAD, BOREHOLE = "#8f9db0", "#ec4647", "#257de0"
to_map = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:25832", always_xy=True)

features = json.load(open(sys.argv[1], encoding="utf-8"))["features"]
figure, axes = plt.subplots(figsize=(9, 4.6), layout="constrained")
for f in features:
    kind, name, geometry = f["properties"]["kind"], f["properties"]["name"], f["geometry"]
    if geometry["type"] == "Polygon":
        e, n = zip(*(to_map.transform(*c) for c in geometry["coordinates"][0]))
        axes.fill(e, n, color=BUILDING)
        axes.text(sum(e) / len(e), sum(n) / len(n), f"{name}\n{f['properties']['height_m']:.1f} m",
                  ha="center", va="center", fontsize=7, color=INK)
    elif geometry["type"] == "LineString":
        e, n = zip(*(to_map.transform(*c) for c in geometry["coordinates"]))
        axes.plot(e, n, color=ROAD, linewidth=2)
        axes.text(e[-1] + 4, n[-1], name, fontsize=7, color=INK, va="top")
    else:
        e, n = to_map.transform(*geometry["coordinates"])
        axes.plot(e, n, "o", color=BOREHOLE, markersize=5)
        axes.annotate(name, (e, n), xytext=(4, 4), textcoords="offset points", fontsize=7, color=INK)
axes.set_aspect("equal")
axes.ticklabel_format(useOffset=False, style="plain")
axes.set_xlabel("easting (m), EPSG:25832", fontsize=8, color=MUTED)
axes.set_ylabel("northing (m)", fontsize=8, color=MUTED)
axes.grid(color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
axes.tick_params(colors=MUTED, labelsize=7, length=3)
for spine in axes.spines.values():
    spine.set_visible(False)
figure.savefig(sys.argv[2])
