"""Chapter 94: the gravel's top at each borehole, and the raft, as CSV for a GIS, in EPSG:25832.

    python gis/to_gis.py      # beside GEO-01-boreholes.ifc and ARC-28-sustainability.ifc

Writes gravel-tops.csv (one row per borehole: Easting, Northing, the gravel's top in project levels
and in m NHN) and raft.csv (the raft's outline as WKT, with its underside), using the architecture
model's map conversion. The levels are replacement.py's, BH03 corrected.

Licence: GPL-3.0-or-later.
"""
import csv
import runpy

import ifcopenshell.util.geolocation as G

estimate = runpy.run_path("replacement.py")       # its tops, outline and underside; it prints its estimate
model = estimate["architecture"]
datum = model.by_type("IfcMapConversion")[0].OrthogonalHeight

with open("gis/gravel-tops.csv", "w", newline="", encoding="utf-8") as stream:
    out = csv.writer(stream)
    out.writerow(["Name", "Easting", "Northing", "Top", "TopNHN"])
    for name, x, y, z in estimate["tops"]:
        e, n, _ = G.auto_xyz2enh(model, x, y, 0.0)
        out.writerow([name, f"{e:.3f}", f"{n:.3f}", f"{z:.3f}", f"{z + datum:.3f}"])

outline = estimate["outline"]
corners = [G.auto_xyz2enh(model, x, y, 0.0)[:2] for x, y in outline.exterior.coords]
wkt = "POLYGON((" + ", ".join(f"{e:.3f} {n:.3f}" for e, n in corners) + "))"
with open("gis/raft.csv", "w", newline="", encoding="utf-8") as stream:
    out = csv.writer(stream)
    out.writerow(["Name", "Underside", "WKT"])
    out.writerow(["Raft RF-400", f"{estimate['underside']:.3f}", wkt])
print("wrote gis/gravel-tops.csv and gis/raft.csv")
