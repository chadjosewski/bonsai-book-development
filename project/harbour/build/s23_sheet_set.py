"""ARC, step 23: the design set's sheets, and the register brought up to date (BRIEF.md § 8).

Nineteen more sheets on KMU-A1, numbered by series (1xx plans, 2xx elevations, 3xx sections,
4xx interior elevations, 5xx details), each with its title block fields. The drawing register gets a
row for every sheet revision it doesn't list yet, read from the sheets themselves, as Chapter 63's
script does before each issue.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import pandas

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402
import layouts  # noqa: E402
import s22_titleblock  # noqa: E402

CHECKPOINT = "ARC-23-sheet-set"
ISSUE_1 = [("P01", "2026-12-18", "Design issue 1")]

PLAN = (100.0, 60.0)
SHEETS = [  # identification, name, [(drawing, x, y)]
    ("A-100", "B1 PLAN", [("A B1 PLAN", *PLAN)]),
    *[(f"A-10{n + 1}", f"LEVEL {n} PLAN", [(f"A LEVEL {n} PLAN", *PLAN)]) for n in range(1, 6)],
    ("A-107", "ROOF PLAN", [("A ROOF PLAN", *PLAN)]),
    ("A-111", "MARKET HALL PLAN", [("B MARKET HALL PLAN", 150.0, 60.0)]),
    ("A-112", "GALLERY PLAN", [("B GALLERY PLAN", 150.0, 60.0)]),
    ("A-121", "MARKET HALL EXISTING", [("B MARKET HALL EXISTING", 150.0, 60.0)]),
    ("A-122", "MARKET HALL DEMOLITION", [("B MARKET HALL DEMOLITION", 150.0, 60.0)]),
    ("A-123", "MARKET HALL NEW", [("B MARKET HALL NEW", 150.0, 60.0)]),
    ("A-201", "SOUTH AND NORTH ELEVATIONS", [("SOUTH ELEVATION", 60.0, 40.0), ("NORTH ELEVATION", 60.0, 260.0)]),
    ("A-202", "EAST AND WEST ELEVATIONS", [("EAST ELEVATION", 60.0, 40.0), ("WEST ELEVATION", 400.0, 40.0)]),
    ("A-301", "SECTION A-A", [("SECTION A-A", 100.0, 40.0)]),
    ("A-302", "SECTION B-B", [("SECTION B-B", 60.0, 120.0)]),
    ("A-401", "MARKET HALL NORTH WALL", [("MARKET HALL NORTH WALL", 60.0, 60.0)]),
    ("A-402", "MARKET HALL SOUTH WALL", [("MARKET HALL SOUTH WALL", 60.0, 60.0)]),
    ("A-501", "DETAILS", [("DETAIL 1 BALCONY EDGE", 60.0, 60.0), ("DETAIL 2 CURTAIN WALL BASE", 300.0, 60.0)]),
]


def update_register(model):
    """A row for every sheet revision the register doesn't have yet."""
    register = pandas.read_excel(s22_titleblock.REGISTER, engine="odf", dtype=str)
    listed = set(zip(register["Sheet"], register["Revision"]))
    rows = []
    for sheet in sorted((d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET"),
                        key=lambda d: d.Identification):
        if (sheet.Identification, sheet.Revision) not in listed:
            rows.append({"Sheet": sheet.Identification, "Title": sheet.Name, "Revision": sheet.Revision,
                         "Date": sheet.LastRevisionTime[:10], "Description": sheet.Description.split(" ", 1)[1]})
    register = pandas.concat([register, pandas.DataFrame(rows)], ignore_index=True)
    register.sort_values(["Sheet", "Revision"], kind="stable").to_excel(s22_titleblock.REGISTER, index=False, engine="odf")
    return len(rows)


def build(model):
    for identification, name, views in SHEETS:
        sheet = drawings.add_sheet(model, identification, name, "KMU-A1")
        s22_titleblock.stamp(model, sheet, ISSUE_1)
        items = []
        for view, x, y in views:
            camera = drawings.camera(model, view)
            items.append(("DRAWING", drawings.add_drawing_to_sheet(model, sheet, camera), camera, x, y))
        layouts.write(sheet, "KMU-A1", "A1", items)
    update_register(model)
    return model
