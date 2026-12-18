"""Chapter 105: an IFC4 copy of the federated plant, for software that doesn't read IFC4X3.

    python ifc4_copy.py MBR-federated.ifc MBR-federated-IFC4.ifc

IfcPatch's Migrate recipe moves a model between schemas, but it stops at entities with no
equivalent in the target: IFC4 has no IfcFacility, no IfcFacilityPart and no IfcPavement. So this
script first maps those to their nearest IFC4 classes, in the IFC4X3 file, and then migrates:

    IfcFacility            → IfcBuilding        "Moorbrück gas plant", with ObjectType PLANT
    IfcFacilityPartCommon  → IfcBuildingStorey  one per area, all at elevation ±0.00
    IfcPavement            → IfcSlab            PAVING

GlobalIds, placements, properties and relationships stay as they are. The mapping loses meaning,
an area isn't a storey, so the copy's description says it's a copy for exchange, and the IFC4X3
model stays the one that's issued.

Licence: GPL-3.0-or-later.
"""
import sys

import ifcopenshell
import ifcopenshell.guid
import ifcpatch

SOURCE, OUT = sys.argv[1:3]
model = ifcopenshell.open(SOURCE)


def swap(old, new_class, **extra):
    """Replace old by a new entity of new_class with the same attributes where they exist."""
    names = {a.name() for a in ifcopenshell.ifcopenshell_wrapper.schema_by_name(model.schema_identifier).declaration_by_name(
        new_class).all_attributes()}
    values = {k: v for k, v in old.get_info(recursive=False).items() if k in names and k not in ("id", "type")}
    values.update({k: v for k, v in extra.items() if k in names})
    guid = old.GlobalId
    old.GlobalId = ifcopenshell.guid.new()   # free the GlobalId for the new entity
    new = model.create_entity(new_class, **values)
    new.GlobalId = guid
    for user in model.get_inverse(old):
        for i, value in enumerate(user):
            name = user.attribute_name(i)
            if value == old:
                setattr(user, name, new)
            elif isinstance(value, tuple) and old in value:
                setattr(user, name, [new if v == old else v for v in value])
    model.remove(old)
    return new


for facility in [f for f in model.by_type("IfcFacility") if f.is_a() == "IfcFacility"]:
    swap(facility, "IfcBuilding", ObjectType="PLANT", PredefinedType=None, CompositionType="ELEMENT")
for part in model.by_type("IfcFacilityPartCommon"):
    swap(part, "IfcBuildingStorey", Elevation=0.0, ObjectType="AREA", PredefinedType=None, CompositionType="ELEMENT")
for pavement in model.by_type("IfcPavement"):
    swap(pavement, "IfcSlab", PredefinedType="PAVING")

project = model.by_type("IfcProject")[0]
project.Description = "Exchange copy in IFC4, made from the IFC4X3 federated model by ifc4_copy.py. Not for issue."
out = ifcpatch.execute({"input": SOURCE, "file": model, "recipe": "Migrate", "arguments": ["IFC4"]})
out.write(OUT)
print(f"{OUT}: {out.schema}, {len(out.by_type('IfcElement'))} elements, "
      f"{len(out.by_type('IfcBuildingStorey'))} areas as storeys, {len(out.by_type('IfcRelConnectsPorts'))} port connections")
