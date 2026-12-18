"""Take RHQ-context.geojson's building outlines back into the architecture model's coordinates (Chapter 97).

    python check_geojson.py RHQ-context.geojson ARC-28-sustainability.ifc
"""
import json
import sys

import pyproj
import shapely.geometry

import ifcopenshell
import ifcopenshell.util.geolocation as G

with open(sys.argv[1], encoding="utf-8") as stream:
    features = json.load(stream)["features"]
model = ifcopenshell.open(sys.argv[2])
to_map = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:25832", always_xy=True)

for feature in features:
    if feature["properties"]["kind"] != "building":
        continue
    ring = []
    for lon, lat in feature["geometry"]["coordinates"][0]:
        e, n = to_map.transform(lon, lat)
        x, y, _ = G.auto_enh2xyz(model, e, n, 107.5)          # back through the model's map conversion
        ring.append((x, y))
    outline = shapely.geometry.Polygon(ring)
    print(f"{feature['properties']['name']}: x {outline.bounds[0]:.3f} to {outline.bounds[2]:.3f}, "
          f"y {outline.bounds[1]:.3f} to {outline.bounds[3]:.3f}, {outline.area:.1f} m²")
