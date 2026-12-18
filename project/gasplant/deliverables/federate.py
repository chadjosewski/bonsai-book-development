"""Chapter 105: join the four discipline models into one federated model for handover.

    python federate.py MBR-federated.ifc MBR-EQP.ifc MBR-PIP.ifc MBR-STR.ifc MBR-CIV.ifc

IfcPatch's MergeProjects puts all four models under one project, but each model brings its own
copy of the site, the facility and the areas, so the merged file has four sites. This script
then merges the spatial structure: each spatial element is kept once, the first time a class
and name appear under the same parent, and everything the duplicates contained or aggregated
moves to the one that's kept. The elements themselves are untouched: same GlobalIds, same
geometry, same properties.

Licence: GPL-3.0-or-later.
"""
import sys

import ifcopenshell
import ifcopenshell.api.root
import ifcopenshell.util.element as E
import ifcpatch

OUT, FIRST, *OTHERS = sys.argv[1:]

model = ifcpatch.execute({"input": FIRST, "file": ifcopenshell.open(FIRST), "recipe": "MergeProjects",
                          "arguments": [OTHERS]})


def merge_into(keep, duplicate):
    for rel in list(duplicate.ContainsElements):
        rel.RelatingStructure = keep
    for rel in list(duplicate.IsDecomposedBy):
        rel.RelatingObject = keep
    for placement in model.get_inverse(duplicate.ObjectPlacement):
        if placement.is_a("IfcLocalPlacement") and placement.PlacementRelTo == duplicate.ObjectPlacement:
            placement.PlacementRelTo = keep.ObjectPlacement
    for rel in list(duplicate.Decomposes):
        rel.RelatedObjects = [o for o in rel.RelatedObjects if o != duplicate]
        if not rel.RelatedObjects:
            model.remove(rel)
    ifcopenshell.api.root.remove_product(model, product=duplicate)


def merge_children(parent):
    """Merge the spatial children of parent that share a class and a name, then go down a level."""
    kept = {}
    for child in [c for rel in parent.IsDecomposedBy for c in rel.RelatedObjects if c.is_a("IfcSpatialElement")]:
        key = (child.is_a(), child.Name)
        if key in kept:
            merge_into(kept[key], child)
        else:
            kept[key] = child
    for child in kept.values():
        merge_children(child)


project = model.by_type("IfcProject")[0]
merge_children(project)
# One aggregation from the project to its site, not one per model.
rels = [rel for rel in project.IsDecomposedBy]
for rel in rels[1:]:
    rels[0].RelatedObjects = list(rels[0].RelatedObjects) + [o for o in rel.RelatedObjects if o not in rels[0].RelatedObjects]
    model.remove(rel)

model.write(OUT)
spatial = model.by_type("IfcSpatialElement")
count = lambda c: len(model.by_type(c)) if model.schema != "IFC4" or c not in ("IfcFacility", "IfcFacilityPart") else 0
print(f"{OUT}: {len(model.by_type('IfcElement'))} elements, {len(spatial)} spatial elements "
      f"({count('IfcSite')} site, {count('IfcBuilding')} buildings, {count('IfcBuildingStorey')} storeys, "
      f"{count('IfcFacility')} facility, {count('IfcFacilityPart')} areas)")
