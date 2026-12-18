"""ARC, step 14: the letting agent's tenancies, back from a spreadsheet (BRIEF.md § 3).

The office spaces' KMU_Space.Tenancy, filled in by the letting agent in the sheet KMU sent out:
exchange/RHQ-tenancies-from-agent.xlsx, which this step writes as the agent returned it (GlobalId,
room, use and tenant columns). Chapter 54 exports the sheet from Bonsai's Spreadsheet Import/Export
panel and imports only its tenant column back.

Licence: GPL-3.0-or-later.
"""
import datetime
import pathlib

import ifcopenshell.api.pset
import ifcopenshell.util.element
import openpyxl

CHECKPOINT = "ARC-14-tenancies"
SHEET = pathlib.Path(__file__).resolve().parent.parent / "exchange" / "RHQ-tenancies-from-agent.xlsx"

TENANTS = {
    "00.02": "Common parts", "01.01": "Common parts", "02.01": "Common parts", "03.01": "Common parts",
    "01.03": "Rhein Energie AG", "01.04": "Rhein Energie AG",
    "02.03": "Kanzlei Vogt & Partner", "02.04": "Vacant",
    "03.03": "Hafenlabor GmbH", "03.04": "Hafenlabor GmbH",
}


def build(model):
    spaces = sorted((s for s in model.by_type("IfcSpace") if ifcopenshell.util.element.get_pset(s, "KMU_Space")),
                    key=lambda s: s.Name)
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Sheet1"
    sheet.append(["GlobalId", "Room", "Use", "Tenant"])
    for space in spaces:
        tenant = TENANTS[space.Name]
        pset = ifcopenshell.util.element.get_pset(space, "KMU_Space")
        ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"Tenancy": tenant})
        sheet.append([space.GlobalId, space.Name, space.LongName, tenant])
    book.properties.created = book.properties.modified = datetime.datetime(2026, 12, 4)
    book.properties.creator = "Hafen Immobilien"
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    book.save(SHEET)
    return model
