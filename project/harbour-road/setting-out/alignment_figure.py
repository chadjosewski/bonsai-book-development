"""Draw the road's alignment in plan and in profile, with the pier and the segments (Chapter 93).

    python alignment_figure.py RD-01-road.ifc alignment.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import ifcopenshell
import ifcopenshell.api.alignment as A
import ifcopenshell.util.placement as P

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
LINE, ARC, PIER = "#257de0", "#ec4647", "#1f1f1f"

model = ifcopenshell.open(sys.argv[1])
alignment = model.by_type("IfcAlignment")[0]
curve = A.get_curve(alignment)
start = A.get_alignment_start_station(model, alignment)
segments = [s for s in A.get_layout_segments(A.get_horizontal_layout(alignment)) if s.DesignParameters.SegmentLength > 0]
length = sum(s.DesignParameters.SegmentLength for s in segments)
pier = model.by_type("IfcBridgePart")[0]
px, py, pz = P.get_local_placement(pier.ObjectPlacement)[:3, 3]


def point(d):
    return A.evaluate_representation(curve, min(d, length)).T[:3, 3]


figure, (plan, profile) = plt.subplots(2, 1, figsize=(10, 7.2), height_ratios=[3, 1.2], layout="constrained")
at = 0.0
for segment in segments:
    run = segment.DesignParameters.SegmentLength
    xyz = np.array([point(d) for d in np.linspace(at, at + run, max(2, int(run)))])
    arc = segment.DesignParameters.PredefinedType == "CIRCULARARC"
    plan.plot(xyz[:, 0], xyz[:, 1], color=ARC if arc else LINE, linewidth=2.5, solid_capstyle="butt")
    if arc:
        middle = xyz[len(xyz) // 2]
        plan.annotate(f"R {segment.DesignParameters.StartRadiusOfCurvature:.0f} m", middle[:2],
                      xytext=(10, -4), textcoords="offset points", fontsize=8, color=INK)
    at += run
at = 0.0
for segment in A.get_layout_segments(A.get_vertical_layout(alignment)):
    run = segment.DesignParameters.HorizontalLength
    if run <= 0:
        continue
    d = np.linspace(at, at + run, max(2, int(run)))
    z = np.array([point(v)[2] for v in d])
    curved = segment.DesignParameters.PredefinedType != "CONSTANTGRADIENT"
    profile.plot(start + d, z + 107.5, color=ARC if curved else LINE, linewidth=2)
    at += run
for d in range(0, int(length) + 1, 20):
    x, y, _ = point(d)
    plan.plot(x, y, "o", markersize=2.5, color=INK)
    if d % 40 == 0:
        plan.annotate(f"1+{d:03d}", (x, y), xytext=(-30, 6), textcoords="offset points", fontsize=7, color=MUTED)
plan.plot(px, py, "s", markersize=8, color=PIER)
plan.annotate("Pier 1, 1+180", (px, py), xytext=(10, 0), textcoords="offset points", fontsize=8, color=INK, va="center")
for name, (x0, y0, x1, y1) in {"Building A": (0, 0, 48, 16.8), "Building B": (56.7, -0.4, 89.3, 19.7)}.items():
    plan.fill([x0, x1, x1, x0], [y0, y0, y1, y1], color=GRID)
    plan.text((x0 + x1) / 2, (y0 + y1) / 2, name, ha="center", va="center", fontsize=8, color=MUTED)
plan.set_aspect("equal")
plan.set_xlabel("x (m)", fontsize=8, color=MUTED)
plan.set_ylabel("y (m)", fontsize=8, color=MUTED)
plan.set_title("Plan: straights blue, arcs red", loc="left", fontsize=10, color=INK)
profile.axvline(start + 180, color=PIER, linewidth=0.8)
profile.text(start + 181, 107.25, "1+180", fontsize=7, color=INK)
profile.set_xlabel("station (m)", fontsize=8, color=MUTED)
profile.set_ylabel("m NHN", fontsize=8, color=MUTED)
profile.set_title("Profile, heights exaggerated: constant gradients blue, the vertical curve red", loc="left", fontsize=10, color=INK)
for axes in (plan, profile):
    axes.grid(color=GRID, linewidth=0.6)
    axes.set_axisbelow(True)
    axes.tick_params(colors=MUTED, labelsize=8, length=3)
    for spine in axes.spines.values():
        spine.set_visible(False)
figure.savefig(sys.argv[2])
