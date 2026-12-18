"""The project's buildings as LoD1 blocks in CityJSON 2.0, for the city's 3D model (Chapter 97).

Reads RHQ-context.geojson (from to_geojson.py): each building's outline and height becomes a block,
in EPSG:25832, heights above NHN.

    python to_cityjson.py RHQ-context.geojson RHQ-LoD1.city.json
"""
import json
import sys

import pyproj
import shapely.geometry
import shapely.geometry.polygon

GROUND = 107.50                      # ±0.00 in metres above NHN (DHHN2016), from the brief
to_map = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:25832", always_xy=True)

with open(sys.argv[1], encoding="utf-8") as stream:
    features = json.load(stream)["features"]

vertices, objects = [], {}


def vertex(x, y, z):
    vertices.append((x, y, z))
    return len(vertices) - 1


for feature in features:
    if feature["properties"]["kind"] != "building":
        continue
    ring = [to_map.transform(lon, lat) for lon, lat in feature["geometry"]["coordinates"][0]]
    # Drop points in line with their neighbours (within 5 mm), then turn it anticlockwise.
    outline = shapely.geometry.Polygon(ring).simplify(0.005)
    outline = shapely.geometry.polygon.orient(outline, 1.0)
    points = list(outline.exterior.coords)[:-1]
    top = GROUND + feature["properties"]["height_m"]
    low = [vertex(x, y, GROUND) for x, y in points]
    high = [vertex(x, y, top) for x, y in points]
    n = len(points)
    shell = [[low[::-1]], [high]]                                                       # floor seen from below, roof from above
    shell += [[[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]]] for i in range(n)]
    objects[feature["properties"]["ifc"]] = {
        "type": "Building",
        "attributes": {"name": feature["properties"]["name"], "measuredHeight": round(top - GROUND, 2),
                       "footprintArea": round(outline.area, 1), "source": "Rheinhafen Quarter IFC"},
        "geometry": [{"type": "Solid", "lod": "1", "boundaries": [shell]}],
    }

# CityJSON stores integer vertices, with a scale and translation: millimetres from the lowest corner.
low = [min(v[i] for v in vertices) for i in range(3)]
city = {
    "type": "CityJSON", "version": "2.0",
    "transform": {"scale": [0.001, 0.001, 0.001], "translate": low},
    "metadata": {"referenceSystem": "https://www.opengis.net/def/crs/EPSG/0/25832",
                 "title": "Rheinhafen Quarter, LoD1"},
    "CityObjects": objects,
    "vertices": [[round((v[i] - low[i]) * 1000) for i in range(3)] for v in vertices],
}
with open(sys.argv[2], "w", encoding="utf-8") as stream:
    json.dump(city, stream)
for key, item in objects.items():
    a = item["attributes"]
    print(f"{a['name']}: {a['footprintArea']} m², {a['measuredHeight']} m, {len(item['geometry'][0]['boundaries'][0])} faces")
