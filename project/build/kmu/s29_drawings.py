"""Chapter 29: drawings and views. Five drawings, set up as the chapter does: two plans and a
reflected ceiling plan at 1.6 m above their storeys, a south elevation from outside the building,
and an east section through the stair. Each drawing then gets Bonsai's automatic references:
grid lines, storey levels, section lines and elevation markers."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import drawings  # noqa: E402

CHECKPOINT = "29-drawings"

CENTRE = (9.0, 6.0)             # the 3D cursor: the middle of the building
PLAN_SIZE = (28.0, 22.0, 10.0)  # width, height, depth
NO_COVERINGS = {"Exclude": "IfcCovering"}

# Where v1's elevation markers ended up. Bonsai keeps a marker where it is once made (you may move
# it); v1's were left where the elevation camera stood when each drawing was last updated: at the
# 3D cursor for the ground floor plan, at Z 5.5 for the rest before the camera settled at 5.2.
# Recorded so the checkpoint matches; a clean run puts every marker at the camera's final place.
MOVED_MARKERS = {
    "GROUND FLOOR PLAN": (9.0, 6.052, 0.0),
    "LEVEL 1 PLAN": (9.0, -3.948, 5.5),
    "LEVEL 1 RCP": (9.0, -4.052, 5.5),
    "EAST SECTION": (9.0, -3.948, 5.5),
}


def build(model):
    storeys = {s.Name: s for s in model.by_type("IfcBuildingStorey")}
    ground, level1 = (float(storeys[n].Elevation) for n in ("Ground Floor", "Level 1"))

    cameras = [
        drawings.add_drawing(model, "GROUND FLOOR PLAN", "PLAN_VIEW", drawings.plan_matrix(*CENTRE, ground),
                             *PLAN_SIZE, NO_COVERINGS),
        drawings.add_drawing(model, "LEVEL 1 PLAN", "PLAN_VIEW", drawings.plan_matrix(*CENTRE, level1),
                             *PLAN_SIZE, NO_COVERINGS),
        drawings.add_drawing(model, "LEVEL 1 RCP", "REFLECTED_PLAN_VIEW",
                             drawings.reflected_plan_matrix(*CENTRE, level1), *PLAN_SIZE),
        drawings.add_drawing(model, "SOUTH ELEVATION", "ELEVATION_VIEW",
                             drawings.elevation_matrix((9.0, -4.0, 5.2), "SOUTH"), 28.0, 20.0, 20.0),
        drawings.add_drawing(model, "EAST SECTION", "SECTION_VIEW",
                             drawings.section_matrix((16.4, 6.0, 5.2), "EAST"), 26.0, 20.0, 4.0),
    ]
    for camera in cameras:
        drawings.sync_references(model, camera)

    for name, location in MOVED_MARKERS.items():
        drawings.move(model, drawings.find(drawings.camera(model, name), "ELEVATION"), location)
    return model
