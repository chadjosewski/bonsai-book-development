"""ARC, step 33: the architect's set at construction issue C01 (Chapter 77.2).

Every sheet of the design set, A-000 to A-601, drawn again from ARC-32 (the fit-out, the basement's
rooms, the market hall's spaces and the riser shaft are all new since the design issue) and issued
for construction: revision C01, suitability A1 "For construction", the construction stage. The
register gets a row for each. The sheets are created by scripts/drawings/create_set.py, with the
site model linked for the site plan as Chapter 65 does. The register is sorted by date, and the
register sheet's schedule is made big enough to show it all. The door and room schedules on A-601 are
written again from this model (step 24's write_schedules): since step 24 the apartments have become
rooms, the riser shaft has taken area from six spaces (00.07, 01.02, 02.02, 03.02, and
04.54 and 05.54, the living rooms of apartments 04.05 and 05.05) and new doors have marks, and a schedule left
as step 24 wrote it would issue the design figures.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.document
import pandas

import drawings  # noqa: E402
import layouts
import s22_titleblock
import s24_schedules
import s23_sheet_set

CHECKPOINT = "ARC-33-construction-issue"
ISSUE = ("C01", "2027-01-15", "Construction issue")


def build(model):
    revision, date, description = ISSUE
    for sheet in (d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET"):
        ifcopenshell.api.document.edit_information(model, information=sheet, attributes={
            "Revision": revision, "LastRevisionTime": f"{date}T00:00:00", "Description": f"{revision} {description}",
            "Purpose": "A1 For construction", "IntendedUse": "Construction stage"})
    s23_sheet_set.update_register(model)
    s24_schedules.write_schedules(model, layouts.ROOT)
    # The register, in the order the revisions were issued, and on A-000 at a size that shows it all:
    # the design issue's 260 x 60 mm held its first few rows.
    register = pandas.read_excel(s22_titleblock.REGISTER, engine="odf", dtype=str)
    # Written with each column as wide as its longest entry: pandas sets no widths, and Bonsai then draws
    # every column the same width, which cut "DRAWING REGISTER" and the descriptions short.
    drawings.write_schedule(register.sort_values(["Sheet", "Date", "Revision"], kind="stable"), s22_titleblock.REGISTER)
    cover = next(d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET" and d.Identification == "A-000")
    reference = next(r for r in cover.HasDocumentReferences if r.Description == "SCHEDULE")
    schedule = next(d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SCHEDULE"
                    and d.Name == "RHQ DRAWING REGISTER")
    layouts.write(cover, "KMU-A1", "A1", [("SCHEDULE", reference, schedule, 40.0, 40.0, 300.0, 420.0)])
    return model
