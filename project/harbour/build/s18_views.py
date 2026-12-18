"""ARC, step 18: the drawing set's views (BRIEF.md § 9).

Plans of every storey of both buildings at 1:100, four elevations of the whole site at 1:200 with
a shaded underlay, and two sections: A-A across Building A through the east core at 1:100, and
B-B along the corridor through both buildings and the bridge at 1:200. Plans are set up once and
duplicated, as Chapter 58 does, so they share their settings: the Technical shading style and an
exclude filter for spaces and furniture. Each drawing then gets Bonsai's automatic references.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402

CHECKPOINT = "ARC-18-views"

PLAN = {"Scale": "1/100", "HumanScale": "1:100", "CurrentShadingStyle": "Technical", "Exclude": "IfcSpace + IfcFurniture"}
ELEVATION = {"Scale": "1/200", "HumanScale": "1:200", "HasUnderlay": True, "CurrentShadingStyle": "Shaded"}
SECTION_100 = {"Scale": "1/100", "HumanScale": "1:100", "CurrentShadingStyle": "Technical"}
SECTION_200 = {"Scale": "1/200", "HumanScale": "1:200", "CurrentShadingStyle": "Technical"}

A_CENTRE, A_SIZE = (24.0, 8.4), (64.0, 36.0)      # Building A with its balconies, ramps and the yard edge
B_CENTRE, B_SIZE = (73.0, 7.0), (44.0, 30.0)      # the warehouse and the bridge's end

PLANS = [  # drawing name, storey, centre, size
    ("A B1 PLAN", "B1", A_CENTRE, A_SIZE),
    ("A GROUND FLOOR PLAN", "Ground floor", A_CENTRE, A_SIZE),
    *[(f"A LEVEL {n} PLAN", f"Level {n}", A_CENTRE, A_SIZE) for n in range(1, 6)],
    ("A ROOF PLAN", "Roof", A_CENTRE, A_SIZE),
    ("B MARKET HALL PLAN", "Market hall", B_CENTRE, B_SIZE),
    ("B GALLERY PLAN", "Gallery", B_CENTRE, B_SIZE),
]
ELEVATIONS = [  # name, facing, camera location, width, depth
    ("SOUTH ELEVATION", "SOUTH", (45.0, -25.0, 9.0), 104.0, 70.0),
    ("NORTH ELEVATION", "NORTH", (45.0, 45.0, 9.0), 104.0, 70.0),
    ("EAST ELEVATION", "EAST", (100.0, 10.0, 9.0), 50.0, 110.0),
    ("WEST ELEVATION", "WEST", (-12.0, 10.0, 9.0), 50.0, 110.0),
]


def build(model):
    storeys = {s.Name: float(s.Elevation) for s in model.by_type("IfcBuildingStorey")}
    cameras = []
    for name, storey, (x, y), (w, h) in PLANS:
        cameras.append(drawings.add_drawing(model, name, "PLAN_VIEW", drawings.plan_matrix(x, y, storeys[storey]),
                                            w, h, 5.0, PLAN))
    for name, facing, location, width, depth in ELEVATIONS:
        cameras.append(drawings.add_drawing(model, name, "ELEVATION_VIEW", drawings.elevation_matrix(location, facing),
                                            width, 34.0, depth, ELEVATION))
    cameras.append(drawings.add_drawing(model, "SECTION A-A", "SECTION_VIEW",
                                        drawings.section_matrix((34.5, 8.4, 9.0), "EAST"), 36.0, 34.0, 8.0, SECTION_100))
    cameras.append(drawings.add_drawing(model, "SECTION B-B", "SECTION_VIEW",
                                        drawings.section_matrix((45.0, 8.4, 9.0), "NORTH"), 104.0, 34.0, 9.0, SECTION_200))
    for camera in cameras:
        drawings.sync_references(model, camera)
    return model
