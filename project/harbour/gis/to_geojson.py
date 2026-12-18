"""The Rheinhafen Quarter for GIS: buildings, road and boreholes as GeoJSON (Chapter 97).

    python to_geojson.py      # beside ARC-28-sustainability.ifc, RD-01-road.ifc, GEO-01-boreholes.ifc

Licence: GPL-3.0-or-later.
"""
import json

import numpy as np
import pyproj
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.api.alignment
import ifcopenshell.geom
import ifcopenshell.ifcopenshell_wrapper as W
import ifcopenshell.util.element as U
import ifcopenshell.util.geolocation as G
import ifcopenshell.util.placement as P

architecture = ifcopenshell.open("ARC-28-sustainability.ifc")
road = ifcopenshell.open("RD-01-road.ifc")
boreholes = ifcopenshell.open("GEO-01-boreholes.ifc")
to_wgs84 = pyproj.Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def lon_lat(model, x, y, z=0.0):
    """Project coordinates to longitude and latitude, through the model's map conversion and EPSG:25832."""
    e, n, _ = G.auto_xyz2enh(model, x, y, z)
    return to_wgs84.transform(e, n)


def footprint(building):
    """The plan outline of a building above ground: its walls, curtain walls, roofs and roof slabs
    (not the floor slabs, which on Building A include the yard's podium), with the holes filled. The
    bridge to the warehouse is left out: it's in Building A's level 1, but an LoD1 block made from a
    footprint that includes it would stand the bridge 25 m tall."""
    triangles, top = [], 0.0
    for storey in U.get_decomposition(building, is_recursive=False):
        if not storey.is_a("IfcBuildingStorey") or storey.Elevation < 0:
            continue
        for element in U.get_decomposition(storey):
            roof_slab = element.is_a("IfcSlab") and U.get_predefined_type(element) == "ROOF"
            if not (element.is_a() in ("IfcWall", "IfcPlate", "IfcMember", "IfcCovering") or roof_slab) or not element.Representation:
                continue
            if (element.Name or "").startswith("Bridge "):
                continue
            geometry = ifcopenshell.geom.create_shape(settings, element).geometry
            verts = np.array(geometry.verts).reshape(-1, 3)
            top = max(top, verts[:, 2].max())
            for face in np.array(geometry.faces).reshape(-1, 3):
                triangle = shapely.geometry.Polygon(verts[face][:, :2])
                if triangle.area > 1e-6:
                    triangles.append(triangle)
    outline = shapely.ops.unary_union(triangles).buffer(0.01).buffer(-0.01)
    if outline.geom_type == "MultiPolygon":
        outline = max(outline.geoms, key=lambda g: g.area)
    return shapely.geometry.Polygon(outline.exterior), top


features = []
for building in architecture.by_type("IfcBuilding"):
    outline, top = footprint(building)
    ring = [lon_lat(architecture, x, y) for x, y in outline.exterior.coords]
    features.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
                     "properties": {"name": building.Name, "kind": "building", "area_m2": round(outline.area, 1),
                                    "height_m": round(float(top), 2), "ifc": building.GlobalId}})

alignment = road.by_type("IfcAlignment")[0]
curve_settings = ifcopenshell.geom.settings()
curve_settings.set("dimensionality", W.CURVES_SURFACES_AND_SOLIDS)
points = np.array(ifcopenshell.geom.create_shape(curve_settings, ifcopenshell.api.alignment.get_curve(alignment)).verts).reshape(-1, 3)
features.append({"type": "Feature", "geometry": {"type": "LineString",
                 "coordinates": [lon_lat(road, x, y, z) for x, y, z in points[::10]] + [lon_lat(road, *points[-1])]},
                 "properties": {"name": alignment.Name, "kind": "road centreline", "ifc": alignment.GlobalId}})

for borehole in boreholes.by_type("IfcBorehole"):
    x, y, z = P.get_local_placement(borehole.ObjectPlacement)[:3, 3]
    features.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": lon_lat(boreholes, x, y)},
                     "properties": {"name": borehole.Name, "kind": "borehole", "ground_level_nhn": round(float(z) + 107.5, 2),
                                    "groundwater_depth_m": U.get_pset(borehole, "Pset_BoreholeCommon", "GroundwaterDepth")}})

with open("RHQ-context.geojson", "w", encoding="utf-8") as stream:
    json.dump({"type": "FeatureCollection", "features": features}, stream, indent=1)
for f in features:
    print(f["properties"]["kind"], f["properties"]["name"], f["geometry"]["type"],
          {k: v for k, v in f["properties"].items() if k in ("area_m2", "height_m")})
