"""Level 5's apartments in plan, as designed and with the two north 2-rooms merged (Chapter 73).

    python option_figure.py ARC-25-linked.ifc option.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U

INK, MUTED = "#1f1f1f", "#6b6b6b"
COLOURS = {"2-room": "#9ec5f4", "3-room": "#257de0", "4-room": "#e3c46a"}
MERGE, PARTITION = ("05.05", "05.06"), "Level 5 partition 2-room 1"

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def plan(element):
    geometry = ifcopenshell.geom.create_shape(settings, element).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in triangles if t.area > 1e-6])


storey = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 5")
contents = U.get_decomposition(storey)
spaces = {s.Name: (s.LongName, plan(s)) for s in contents if s.is_a("IfcSpace") and "apartment" in (s.LongName or "")}
walls = [plan(w) for w in contents if w.is_a("IfcWall")]
windows = [plan(w) for w in contents if w.is_a("IfcWindow") or (                      # and glazed doors
    w.is_a("IfcDoor") and (U.get_pset(w, "Pset_DoorCommon", "GlazingAreaFraction") or 0) > 0)]
partition = plan(next(w for w in contents if w.is_a("IfcWall") and w.Name == PARTITION))
option = {n: v for n, v in spaces.items() if n not in MERGE}
option[MERGE[0]] = ("4-room apartment north", shapely.ops.unary_union([spaces[n][1] for n in MERGE] + [partition]))

figure, panels = plt.subplots(2, 1, figsize=(9, 7), layout="constrained")
for axes, (title, rooms, drop) in zip(panels, [("As designed", spaces, None), ("Option: 05.05 and 05.06 merged", option, partition)]):
    for number, (use, shape) in rooms.items():
        kind = use.split()[0]
        for polygon in getattr(shape, "geoms", [shape]):
            axes.fill(*polygon.exterior.xy, color=COLOURS[kind], linewidth=0)
        centre = shape.representative_point()
        axes.text(centre.x, centre.y, f"{number}\n{use.split(' apartment')[0]}, {shape.area:.0f} m²",
                  ha="center", va="center", fontsize=7, color=INK)
    for wall in walls:
        if drop is not None and wall.equals(drop):
            continue
        for polygon in getattr(wall, "geoms", [wall]):
            axes.fill(*polygon.exterior.xy, color=INK, linewidth=0)
    for window in windows:
        for polygon in getattr(window, "geoms", [window]):
            axes.fill(*polygon.exterior.xy, color="#ec4647", linewidth=0)
    axes.set_title(title, loc="left", fontsize=10, color=INK)
    axes.set_aspect("equal")
    axes.set_axis_off()
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLOURS.values()] + [plt.Rectangle((0, 0), 1, 1, color="#ec4647")]
panels[0].legend(handles, list(COLOURS) + ["Windows"], loc="upper right", bbox_to_anchor=(1, 1.12), ncols=4,
                 fontsize=8, frameon=False, labelcolor=INK)
figure.savefig(sys.argv[2])
