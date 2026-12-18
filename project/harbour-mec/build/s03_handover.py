"""MEC, step 3: the mechanical model as handed over (Chapter 80).

What the facilities team needs on every maintainable item: the manufacturer and model on each
type, a serial number, an asset tag and an installation date on each piece of equipment, the
warranty, and who to call. The figures are the contractor's handover records, invented for the
book; the manufacturers are fictitious.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell
import ifcopenshell.api.owner
import ifcopenshell.api.pset

CHECKPOINT = "MEC-03-handover"

MAKERS = {   # type name: (manufacturer, model, article number)
    "AHU-01 12000 m³/h": ("Lufttechnik Rhein GmbH", "LR-AHU 12", "AHU-12-K"),
    "MVHR-250": ("Wohnlüftung Süd AG", "WL 250 comfort", "WL250C"),
    "JF-CARPARK": ("Garagenlüftung GmbH", "JetFan 50", "JF50-R"),
    "AT-DIFF-600": ("Auslass & Co. KG", "Swirl 600", "SW600-W"),
}
EQUIPMENT = ("IfcUnitaryEquipment", "IfcFan")


def build(model):
    for t in model.by_type("IfcTypeProduct"):
        if t.Name in MAKERS:
            maker, label, article = MAKERS[t.Name]
            pset = ifcopenshell.api.pset.add_pset(model, product=t, name="Pset_ManufacturerTypeInformation")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
                "Manufacturer": maker, "ModelLabel": label, "ArticleNumber": article})
            warranty = ifcopenshell.api.pset.add_pset(model, product=t, name="Pset_Warranty")
            ifcopenshell.api.pset.edit_pset(model, pset=warranty, properties={
                "WarrantyIdentifier": f"W-{article}", "WarrantyStartDate": "2028-03-31",
                "WarrantyEndDate": "2033-03-31" if t.Name.startswith("AHU") else "2030-03-31",
                "WarrantyContent": "Parts and labour"})
    equipment = sorted((e for cls in EQUIPMENT for e in model.by_type(cls)), key=lambda e: e.Name)
    for n, element in enumerate(equipment, start=1):
        pset = ifcopenshell.api.pset.add_pset(model, product=element, name="Pset_ManufacturerOccurrence")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "SerialNumber": f"SN-2027-{n:04d}", "BarCode": f"RHQ-M-{n:04d}", "AssemblyPlace": "FACTORY"})
        asset = ifcopenshell.api.pset.add_pset(model, product=element, name="Pset_ConstructionOccurrence")
        ifcopenshell.api.pset.edit_pset(model, pset=asset, properties={"InstallationDate": "2027-11-15"})

    organisation = ifcopenshell.api.owner.add_organisation(model)
    organisation.Identification, organisation.Name = "HTS", "Haustechnik Süd GmbH"
    person = ifcopenshell.api.owner.add_person(model, identification="service@haustechnik-sued.example",
                                               family_name="Service desk", given_name="HTS")
    role = ifcopenshell.api.owner.add_role(model, assigned_object=organisation, role="CONTRACTOR")
    ifcopenshell.api.owner.add_person_and_organisation(model, person=person, organisation=organisation)
    return model
