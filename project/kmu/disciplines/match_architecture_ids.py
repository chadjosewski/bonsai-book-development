"""Give the services model the architect's spatial GlobalIds, as a consultant's model started from
the architect's file has them.

kmu-mep.ifc was first made from the first edition's KMU model. The book's KMU checkpoints are now
built by script, with their own GlobalIds, so the services model no longer shared any with them.
Chapter 67.1 teaches what happens when a consultant's model reuses the architect's spatial
GlobalIds and the two are merged: this script makes that true again for the current files.
It copies the GlobalIds of the project, the site, the building and the storeys, matched by class
and name, from ../42-render.ifc, and stops if one doesn't match exactly once.

    python match_architecture_ids.py        (from project/kmu/disciplines/)
"""
import ifcopenshell

SPATIAL = ("IfcProject", "IfcSite", "IfcBuilding", "IfcBuildingStorey")
architecture = ifcopenshell.open("../42-render.ifc")
services = ifcopenshell.open("kmu-mep.ifc")


def by_name(model):
    found = {}
    for ifc_class in SPATIAL:
        for element in model.by_type(ifc_class):
            key = (element.is_a(), element.Name)
            if key in found:
                raise ValueError(f"two {key[0]} named {key[1]!r}")
            found[key] = element
    return found


theirs, ours = by_name(architecture), by_name(services)
for key, element in sorted(ours.items()):
    if key not in theirs:
        raise ValueError(f"{key[0]} {key[1]!r} isn't in the architectural model")
    element.GlobalId = theirs[key].GlobalId
    print(f"{key[0]:18} {key[1]:14} {element.GlobalId}")
services.write("kmu-mep.ifc")
print(f"{len(ours)} spatial GlobalIds now match 42-render.ifc")
