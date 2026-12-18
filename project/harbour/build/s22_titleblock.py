"""ARC, step 22: the office title block and the revision register (BRIEF.md § 8).

The first sheets on KMU's A1 title block (layouts/titleblocks/KMU-A1.svg): the site plan, at
revision P02 for the cycle stands, and the ground floor plan, still at P01. Every attribute the
title block prints is filled in, so none prints "None". The drawing register, which lists every
sheet's revisions, is a schedule (schedules/RHQ-drawing-register.ods) on sheet A-000. Chapter 62
builds the title block and starts the register; Chapter 63 adds the rest of the set.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell.api.document

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402
import layouts  # noqa: E402

CHECKPOINT = "ARC-22-titleblock"
REGISTER = layouts.ROOT / "schedules" / "RHQ-drawing-register.ods"

# Revision history, one row per sheet and revision: what the register prints.
HISTORY = [
    ("A-001", "SITE PLAN", "P01", "2026-12-18", "Design issue 1"),
    ("A-001", "SITE PLAN", "P02", "2026-12-22", "Cycle parking increased to 12 stands, client comment C-07"),
    ("A-101", "GROUND FLOOR PLAN", "P01", "2026-12-18", "Design issue 1"),
]
SHEETS = [  # identification, name, drawing, position on A1
    ("A-001", "SITE PLAN", "SITE PLAN", (310.0, 220.0)),
    ("A-101", "GROUND FLOOR PLAN", "A GROUND FLOOR PLAN", (100.0, 60.0)),
]


def register(rows):
    import pandas
    frame = pandas.DataFrame(rows, columns=["Sheet", "Title", "Revision", "Date", "Description"])
    REGISTER.parent.mkdir(parents=True, exist_ok=True)
    frame.to_excel(REGISTER, index=False, engine="odf")


def stamp(model, sheet, history):
    """Fill the title block's fields from the sheet's latest revision."""
    revision, date, description = history[-1]
    ifcopenshell.api.document.edit_information(model, information=sheet, attributes={
        "Revision": revision, "LastRevisionTime": f"{date}T00:00:00", "Description": f"{revision} {description}",
        "Purpose": "S2 For information", "IntendedUse": "Design stage"})


def build(model):
    for identification, name, view, (x, y) in SHEETS:
        sheet = drawings.add_sheet(model, identification, name, "KMU-A1")
        stamp(model, sheet, [(r, d, t) for s, _, r, d, t in HISTORY if s == identification])
        reference = drawings.add_drawing_to_sheet(model, sheet, drawings.camera(model, view))
        layouts.write(sheet, "KMU-A1", "A1", [("DRAWING", reference, drawings.camera(model, view), x, y)])

    register(HISTORY)
    schedule = drawings.add_schedule(model, "RHQ DRAWING REGISTER", "schedules/RHQ-drawing-register.ods")
    cover = drawings.add_sheet(model, "A-000", "DRAWING REGISTER", "KMU-A1")
    stamp(model, cover, [("P02", "2026-12-22", "Register updated for A-001")])
    reference = drawings.add_schedule_to_sheet(model, cover, schedule)
    layouts.write(cover, "KMU-A1", "A1", [("SCHEDULE", reference, schedule, 40.0, 40.0, 260.0, 60.0)])
    return model
