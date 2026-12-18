"""ARC, step 17: the design issue (BRIEF.md § 8).

The model as issued after the office's checks (standard/check_issue.py) pass: the issue recorded
on the project in KMU_Issue, revision P01, suitability S2 (for information). Chapter 57 runs the
checks, records the issue and saves the copy that goes out as RHQ-KMU-ZZ-ZZ-M3-ARC-0001.ifc.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.pset

CHECKPOINT = "ARC-17-issue"
ISSUE = {"Revision": "P01", "Suitability": "S2", "Purpose": "Design issue 1, for information",
         "IssueDate": "2026-12-18", "IssuedAs": "RHQ-KMU-ZZ-ZZ-M3-ARC-0001.ifc"}


def build(model):
    project = model.by_type("IfcProject")[0]
    pset = ifcopenshell.api.pset.add_pset(model, product=project, name="KMU_Issue")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties=ISSUE)
    return model
