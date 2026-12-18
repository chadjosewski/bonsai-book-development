"""Setting-out table for the road's centreline: every 20 m and at each segment's start (Chapter 93).

Station, project x, y and height, map easting and northing (EPSG:25832) and height above NHN,
and the direction of the road, from the model's alignment.

    python setting_out.py RD-01-road.ifc setting-out.csv [step]

The step is 20 m unless given: road_terrain.py's profile uses 2.

Licence: GPL-3.0-or-later.
"""
import csv
import math
import sys

import ifcopenshell
import ifcopenshell.api.alignment as A
import ifcopenshell.util.geolocation as G

STEP = float(sys.argv[3]) if len(sys.argv) > 3 else 20.0

model = ifcopenshell.open(sys.argv[1])
alignment = model.by_type("IfcAlignment")[0]
curve = A.get_curve(alignment)                                       # the gradient curve: plan and profile
start = A.get_alignment_start_station(model, alignment)
horizontal = A.get_layout_segments(A.get_horizontal_layout(alignment))
length = sum(s.DesignParameters.SegmentLength for s in horizontal)

# Every 20 m, the end, and where each horizontal segment starts (the tangent points).
distances, at = {}, 0.0
for segment in horizontal:
    if segment.DesignParameters.SegmentLength > 0:
        distances[round(at, 3)] = segment.DesignParameters.PredefinedType
    at += segment.DesignParameters.SegmentLength
for d in range(0, int(length // STEP) + 1):
    distances.setdefault(d * STEP, "")
distances.setdefault(round(length, 3), "END")

rows = []
for distance in sorted(distances):
    matrix = A.evaluate_representation(curve, min(distance, length)).T                # rows to columns
    x, y, z = matrix[:3, 3]
    e, n, h = G.auto_xyz2enh(model, x, y, z)
    bearing = math.degrees(math.atan2(matrix[0, 0], matrix[1, 0])) % 360        # from the project's +y, clockwise
    station = start + distance
    rows.append({"station": f"{int(station // 1000)}+{station % 1000:07.3f}", "note": distances[distance],
                 "x": f"{x:.3f}", "y": f"{y:.3f}", "z": f"{z:.3f}",
                 "easting": f"{e:.3f}", "northing": f"{n:.3f}", "nhn": f"{h:.3f}", "bearing": f"{bearing:.2f}"})

with open(sys.argv[2], "w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
for row in rows:
    print(f"{row['station']:>11} {row['note']:<13} {row['x']:>8} {row['y']:>8} {row['z']:>7}  "
          f"{row['easting']:>11} {row['northing']:>12} {row['nhn']:>8}  {row['bearing']:>6}")
