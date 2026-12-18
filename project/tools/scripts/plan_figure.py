"""Draw a storey of one or more models in plan: each class in its colour, over the architecture.

    python plan_figure.py OUT.svg STOREY [--z LOW HIGH] [--xlim X0 X1] [--ylim Y0 Y1] [--underlay ARC.ifc] LAYER [LAYER ...]

A LAYER is MODEL.ifc:Class1+Class2:#colour:Label. Elements are taken by their container storey's
name, or, with --z, by whether they reach into that band of heights (for models whose storeys
don't match). The underlay's walls, columns and slabs on the storey are drawn light grey.

Licence: GPL-3.0-or-later.
"""
import argparse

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

INK, MUTED, UNDER = "#1f1f1f", "#6b6b6b", "#d9d9d9"
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def shapes(model, classes, storey, band):
    found = []
    for cls in classes:
        for element in model.by_type(cls):
            if not element.Representation:
                continue
            container = U.get_container(element) or U.get_container(U.get_aggregate(element) or element)
            if band is None and (container is None or container.Name != storey):
                continue
            try:
                geometry = ifcopenshell.geom.create_shape(settings, element).geometry
            except RuntimeError:
                continue
            verts = np.array(geometry.verts).reshape(-1, 3)
            if band is not None and (verts[:, 2].max() < band[0] or verts[:, 2].min() > band[1]):
                continue
            triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
            shape = shapely.ops.unary_union([t for t in triangles if t.area > 1e-7])
            if not shape.is_empty:
                found.append(shape)
    return found


def draw(axes, polygons, colour, z):
    for shape in polygons:
        if shape.area < 0.02:                         # too small to see at this scale: a dot instead
            axes.plot(shape.centroid.x, shape.centroid.y, "o", markersize=3.5, color=colour, zorder=z + 10)
            continue
        for polygon in getattr(shape, "geoms", [shape]):
            if polygon.geom_type == "Polygon":
                axes.fill(*polygon.exterior.xy, color=colour, linewidth=0, zorder=z)
                for hole in polygon.interiors:
                    axes.fill(*hole.xy, color="#ffffff", linewidth=0, zorder=z)


parser = argparse.ArgumentParser()
parser.add_argument("out")
parser.add_argument("storey")
parser.add_argument("layers", nargs="+")
parser.add_argument("--underlay")
parser.add_argument("--z", nargs=2, type=float)
parser.add_argument("--title", default="")
parser.add_argument("--size", nargs=2, type=float, default=(9, 4.4))
parser.add_argument("--xlim", nargs=2, type=float, help="the plan's x range, to draw part of a storey")
parser.add_argument("--ylim", nargs=2, type=float)
args = parser.parse_args()

figure, axes = plt.subplots(figsize=args.size, layout="constrained")
if args.underlay:
    under = ifcopenshell.open(args.underlay)
    draw(axes, shapes(under, ["IfcWall", "IfcColumn", "IfcCurtainWall", "IfcMember", "IfcPlate"], args.storey, None), UNDER, 1)
handles, labels = [], []
for z, layer in enumerate(args.layers, start=2):
    path, classes, colour, label = layer.split(":")
    model = ifcopenshell.open(path)
    found = shapes(model, classes.split("+"), args.storey, args.z)
    draw(axes, found, colour, z)
    print(label, len(found))
    if not found:
        continue
    handles.append(plt.Rectangle((0, 0), 1, 1, color=colour))
    labels.append(f"{label} ({len(found)})")
if args.underlay:
    handles.append(plt.Rectangle((0, 0), 1, 1, color=UNDER))
    labels.append("Architecture")
axes.legend(handles, labels, loc="upper left", bbox_to_anchor=(0, 1.13), ncols=len(labels), fontsize=8,
            frameon=False, labelcolor=INK)
axes.set_aspect("equal")
axes.set_xlabel("x (m)", fontsize=8, color=MUTED)
axes.set_ylabel("y (m)", fontsize=8, color=MUTED)
axes.tick_params(colors=MUTED, labelsize=7, length=3)
axes.grid(color="#eeeeee", linewidth=0.5)
axes.set_axisbelow(True)
for spine in axes.spines.values():
    spine.set_visible(False)
if args.xlim:
    axes.set_xlim(*args.xlim)
if args.ylim:
    axes.set_ylim(*args.ylim)
figure.savefig(args.out)
