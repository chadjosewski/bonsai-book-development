"""Chapter 82: turn an OpenStreetMap extract into context for the render, in project coordinates.

    python prepare.py ../../harbour/ARC-28-sustainability.ifc

Reads data/RHQ-context.osm.gz and writes context.json: building footprints with heights,
and roads as centrelines with widths, in the model's own coordinates, using the model's
map conversion. Leaves out what stands on the plot, which the design replaces.
Map data © OpenStreetMap contributors, ODbL. Licence of this script: GPL-3.0-or-later.
"""
import gzip
import json
import math
import sys
import xml.etree.ElementTree as ET

import ifcopenshell
import pyproj

model = ifcopenshell.open(sys.argv[1])
conversion = model.by_type("IfcMapConversion")[0]
E0, N0, H0 = conversion.Eastings, conversion.Northings, conversion.OrthogonalHeight
a, b = conversion.XAxisAbscissa, conversion.XAxisOrdinate  # the project's x axis, on the map
to_utm = pyproj.Transformer.from_crs(4326, conversion.TargetCRS.Name, always_xy=True)


def to_project(lon, lat):
    e, n = to_utm.transform(lon, lat)
    de, dn = e - E0, n - N0
    return round(a * de + b * dn, 2), round(-b * de + a * dn, 2)


PLOT = (-1.5, -3.0, 96.5, 43.0)          # the plot, from the brief, in project coordinates
WINDOW = (-650.0, -450.0, 750.0, 650.0)  # what the terrain covers, roughly
ROAD_WIDTH = {"primary": 12, "secondary": 10, "tertiary": 8, "residential": 6, "unclassified": 6, "service": 4}
LEVEL_HEIGHT, DEFAULT_LEVELS = 3.5, 3


def inside(point, box):
    return box[0] <= point[0] <= box[2] and box[1] <= point[1] <= box[3]


root = ET.parse(gzip.open("data/RHQ-context.osm.gz")).getroot()
nodes = {n.get("id"): to_project(float(n.get("lon")), float(n.get("lat"))) for n in root.iter("node")}
buildings, roads = [], []
for way in root.iter("way"):
    tags = {t.get("k"): t.get("v") for t in way.iter("tag")}
    points = [nodes[n.get("ref")] for n in way.iter("nd") if n.get("ref") in nodes]
    if len(points) < 2 or not any(inside(p, WINDOW) for p in points):
        continue
    if "building" in tags and points[0] == points[-1] and len(points) > 3:
        centre = (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
        if inside(centre, PLOT):
            continue
        try:
            height = float(tags.get("height", "").replace("m", "").strip())
        except ValueError:
            height = float(tags.get("building:levels", DEFAULT_LEVELS)) * LEVEL_HEIGHT
        buildings.append({"name": tags.get("name"), "height": round(height, 1), "outline": points[:-1]})
    elif tags.get("highway") in ROAD_WIDTH:
        roads.append({"name": tags.get("name"), "width": ROAD_WIDTH[tags["highway"]], "line": points})

to_wgs84 = pyproj.Transformer.from_crs(conversion.TargetCRS.Name, 4326, always_xy=True)
lon, lat = to_wgs84.transform(E0, N0)
json.dump({"source": "© OpenStreetMap contributors, ODbL", "datum": H0, "origin": [round(lat, 6), round(lon, 6)], "buildings": buildings, "roads": roads},
          open("context.json", "w", encoding="utf-8"), indent=None, separators=(",", ":"))
print(f"{len(buildings)} buildings, {len(roads)} roads; datum {H0} m")
