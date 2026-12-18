"""Chapter 45: the basement's and the ramp cut's footprints, in map coordinates, for QGIS.

    python dig_to_gis.py ARC-08-warehouse-existing.ifc dig.csv

Reads the B1 raft and the ramp cut's walls from the architecture model, takes each footprint's
corners on the project's grid, converts them to EPSG:25832 through the model's map conversion and
writes one WKT polygon per footprint.

Licence: GPL-3.0-or-later.
"""
import csv
import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.geolocation as geolocation
import numpy as np

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def extent(elements):
    verts = np.vstack([np.array(ifcopenshell.geom.create_shape(settings, e).geometry.verts).reshape(-1, 3)
                       for e in elements])
    return verts[:, 0].min(), verts[:, 1].min(), verts[:, 0].max(), verts[:, 1].max()


raft = [e for e in model.by_type("IfcSlab") if e.Name == "B1 raft"]
ramp = [e for e in model.by_type("IfcWall") if (e.Name or "").startswith("Ramp cut wall")]
rows = []
for name, elements in (("Basement", raft), ("Ramp cut", ramp)):
    x0, y0, x1, y1 = extent(elements)
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    mapped = [geolocation.auto_xyz2enh(model, x, y, 0.0)[:2] for x, y in corners]
    wkt = "POLYGON((" + ", ".join(f"{e:.3f} {n:.3f}" for e, n in mapped) + "))"
    rows.append({"name": name, "grid": f"x {x0:.2f} to {x1:.2f}, y {y0:.2f} to {y1:.2f}", "wkt": wkt})
    print(f"{name:<9} x {x0:6.2f} to {x1:6.2f}, y {y0:5.2f} to {y1:5.2f}")
with open(sys.argv[2], "w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
