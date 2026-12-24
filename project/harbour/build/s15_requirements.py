"""ARC, step 15: the client's information requirements as IDS, and the fire ratings fixed (BRIEF.md § 9, § 11).

Writes ids/RHQ-EIR-design.ids, the design stage's requirements from the client's EIR, with
IfcTester. Run against ARC-14 it fails one specification: doors have a fire rating, which only
the five west core doors have, typed on the occurrences (the planted problem of step 12). The fix
moves the rating to the door types, every type gets one (NONE where there is no requirement), and
the occurrences' own copies are removed. Chapter 55 writes the IDS, runs it, and makes the fix.

Licence: GPL-3.0-or-later.
"""
import pathlib

import ifcopenshell.api.pset
import ifcopenshell.util.element
from ifctester import ids

CHECKPOINT = "ARC-15-requirements"
IDS_FILE = pathlib.Path(__file__).resolve().parent.parent / "ids" / "RHQ-EIR-design.ids"

ELEMENTS = ["IFCWALL", "IFCSLAB", "IFCCOLUMN", "IFCBEAM", "IFCMEMBER", "IFCPLATE", "IFCCURTAINWALL",
            "IFCDOOR", "IFCWINDOW", "IFCRAMPFLIGHT", "IFCCOVERING"]
FIRE_RATINGS = ["T30-RS", "T30", "T90", "NONE"]
DOOR_RATINGS = {"D-EX-360-315": "NONE", "D-360-315": "NONE", "D-220-260": "T30-RS", "D-100-210": "T30-RS", "D-135-230": "NONE", "D-129-230": "NONE", "DP-100-210": "NONE",
                "D-135-250": "NONE"}


def requirements():
    """The design stage's IDS: five specifications from the client's EIR."""
    doc = ids.Ids(title="Rheinhafen Quarter: information requirements, design stage", author="bim@hafen-projekt.example",
                  version="1.0", date="2026-12-04", purpose="Design-stage deliveries from every discipline (EIR § 4)",
                  milestone="Design issue")

    spec = ids.Specification(name="Building elements are classified in Uniclass", minOccurs=1, ifcVersion=["IFC4"],
                             identifier="EIR-4.1",
                             instructions="Classify the element's type from Uniclass 2015, table EF (or Pr for products).")
    spec.applicability.append(ids.Entity(name=ids.Restriction(options={"enumeration": ELEMENTS})))
    spec.requirements.append(ids.Classification(system="Uniclass", value=ids.Restriction(options={"pattern": "(EF|Pr)_.*"})))
    doc.specifications.append(spec)

    spec = ids.Specification(name="Building elements have a DIN 276 cost group", minOccurs=1, ifcVersion=["IFC4"],
                             identifier="EIR-4.2", instructions="Three-digit cost group, DIN 276:2018-12.")
    spec.applicability.append(ids.Entity(name=ids.Restriction(options={"enumeration": ELEMENTS})))
    spec.requirements.append(ids.Classification(system="DIN 276", value=ids.Restriction(options={"pattern": "[1-8][0-9]{2}"})))
    doc.specifications.append(spec)

    spec = ids.Specification(name="Doors have a fire rating", minOccurs=1, ifcVersion=["IFC4"], identifier="EIR-4.3",
                             instructions="From the fire strategy. NONE for a door with no fire requirement.")
    spec.applicability.append(ids.Entity(name="IFCDOOR"))
    spec.requirements.append(ids.Property(propertySet="Pset_DoorCommon", baseName="FireRating", dataType="IFCLABEL",
                                          value=ids.Restriction(options={"enumeration": FIRE_RATINGS})))
    doc.specifications.append(spec)

    spec = ids.Specification(name="Spaces are numbered, named, classified and on a storey", minOccurs=1,
                             ifcVersion=["IFC4"], identifier="EIR-4.4",
                             instructions="Name is the room number, storey and room: 01.03. LongName is its use.")
    spec.applicability.append(ids.Entity(name="IFCSPACE"))
    spec.requirements.append(ids.Attribute(name="Name", value=ids.Restriction(options={"pattern": "[0-9]{2}\\.[0-9]{2}"})))
    spec.requirements.append(ids.Attribute(name="LongName"))
    spec.requirements.append(ids.Classification(system="Uniclass", value=ids.Restriction(options={"pattern": "SL_.*"})))
    spec.requirements.append(ids.PartOf(name="IFCBUILDINGSTOREY", relation="IFCRELAGGREGATES"))
    doc.specifications.append(spec)

    spec = ids.Specification(name="No proxy elements", minOccurs=0, maxOccurs=0, ifcVersion=["IFC4"], identifier="EIR-4.5",
                             instructions="Model every element with its proper class.")
    spec.applicability.append(ids.Entity(name="IFCBUILDINGELEMENTPROXY"))
    doc.specifications.append(spec)

    IDS_FILE.parent.mkdir(parents=True, exist_ok=True)
    doc.to_xml(str(IDS_FILE))
    return doc


def build(model):
    requirements()
    for door in model.by_type("IfcDoor"):                      # the occurrences' own copies go
        pset = ifcopenshell.util.element.get_pset(door, "Pset_DoorCommon", should_inherit=False)
        if pset and "FireRating" in pset:
            ifcopenshell.api.pset.remove_pset(model, product=door, pset=model.by_id(pset["id"]))
    for door_type in model.by_type("IfcDoorType"):
        pset = ifcopenshell.util.element.get_pset(door_type, "Pset_DoorCommon")
        pset = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=door_type,
                                                                                    name="Pset_DoorCommon")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"FireRating": DOOR_RATINGS[door_type.Name]})
    return model
