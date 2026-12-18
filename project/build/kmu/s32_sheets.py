"""Chapter 32: sheets. Three sheets: the two plans on A3 (the ground floor on the project's own
KMU-A3 titleblock), and the south elevation with the east section on A2. The layout and titleblock
SVGs are files beside the IFC; the model records each sheet and what's on it."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import drawings  # noqa: E402

CHECKPOINT = "32-sheets"

SHEETS = [
    ("A-101", "GROUND FLOOR PLAN", "KMU-A3", ["GROUND FLOOR PLAN"], "DRAFT"),
    ("A-102", "LEVEL 1 PLAN", "A3", ["LEVEL 1 PLAN"], None),
    ("A-201", "SOUTH ELEVATION AND SECTION", "A2", ["SOUTH ELEVATION", "EAST SECTION"], None),
]


def build(model):
    # All three at revision P01; A-101 is also marked DRAFT ("Revisions and status").
    for identification, name, titleblock, views, status in SHEETS:
        sheet = drawings.add_sheet(model, identification, name, titleblock, revision="P01", status=status)
        for view in views:
            drawings.add_drawing_to_sheet(model, sheet, drawings.camera(model, view))
    return model
