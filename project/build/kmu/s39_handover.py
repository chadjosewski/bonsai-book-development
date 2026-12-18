"""Chapter 39: handover data for COBie. Numbered names for the windows and floor finishes (COBie
keys rows by name), manufacturer and warranty property sets on the door and window types, and a
facilities contact. Once a person and organisation are set as the owner, Bonsai stamps an owner
history on what it writes, so the new property sets get one each."""
import sys
import pathlib

import ifcopenshell.api.owner
import ifcopenshell.api.pset
import ifcopenshell.util.element as E
import ifcopenshell.util.placement

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import as_owner  # noqa: E402

CHECKPOINT = "39-handover"

PRODUCTS = {  # type: (manufacturer, model, warranty)
    "D01": ("Example Türen AG", "ET-Double 1800", "P5Y"),
    "W01": ("Example Fenster GmbH", "EF-Shop 2400", "P5Y"),
    "W02": ("Example Fenster GmbH", "EF-Office 1500", "P5Y"),
}
STAMP = 1796420962      # owner history time; fixed so rebuilds are identical


def build(model):
    # Unique names, as the chapter's console snippet: by storey, then south to north, west to east.
    for element_type in sorted(model.by_type("IfcWindowType") + model.by_type("IfcCoveringType"), key=lambda t: t.id()):
        occurrences = sorted(E.get_types(element_type), key=_position)
        if len(occurrences) < 2:
            continue
        for i, element in enumerate(occurrences, 1):
            element.Name = f"{element_type.Name}-{i:02d}"

    # The contact, and the application Bonsai records itself as.
    person = ifcopenshell.api.owner.add_person(model, identification="FM-01", family_name="Becker", given_name="Anna")
    phone = ifcopenshell.api.owner.add_address(model, assigned_object=person, ifc_class="IfcTelecomAddress")
    ifcopenshell.api.owner.edit_address(model, address=phone, attributes={
        "Purpose": "OFFICE", "TelephoneNumbers": ["+49 721 000000"], "ElectronicMailAddresses": ["facilities@example.com"]})
    organisation = ifcopenshell.api.owner.add_organisation(model, identification="KMU-FM", name="KMU Facilities")
    ifcopenshell.api.owner.add_person_and_organisation(model, person=person, organisation=organisation)
    ifcopenshell.api.owner.add_application(model, version="0.9.0", application_full_name="Bonsai",
                                                         application_identifier="Bonsai-0.9.0")
    # (add_application also creates the IfcOpenShell organisation, with its role and web page.)

    with as_owner(model, STAMP):
        types = {t.Name: t for t in model.by_type("IfcDoorType") + model.by_type("IfcWindowType")}
        for name, (manufacturer, label, warranty) in PRODUCTS.items():
            pset = ifcopenshell.api.pset.add_pset(model, product=types[name], name="Pset_ManufacturerTypeInformation")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Manufacturer": manufacturer, "ModelLabel": label})
            pset = ifcopenshell.api.pset.add_pset(model, product=types[name], name="Pset_Warranty")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"WarrantyPeriod": warranty})
    return model


def _position(element):
    m = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
    return (E.get_container(element).Elevation, round(float(m[1][3]), 2), round(float(m[0][3]), 2))
