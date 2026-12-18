"""One storey of a model in a file of its own, with the relationships IfcPatch's ExtractElements loses.

    python extract_storey.py MODEL.ifc "Level 1" OUT.ifc

ExtractElements with `IfcElement, location="<storey>"` copies the storey's elements, the parts of
its aggregates (a curtain wall's members and plates) and its walls' openings. It doesn't copy two
relationships between them (checked on IfcOpenShell 0.9.0.post1, Chapter 95):

- IfcRelFillsElement: the windows and doors come across, but no longer fill their openings.
- IfcRelConnectsPathElements: the walls come across, but their corner joins don't.

After the recipe, this copies each of those whose two ends both came across, under its own
GlobalId, so the storey's file joins and fills as the model did. It prints what it restored.

Licence: GPL-3.0-or-later.
"""
import sys

import ifcopenshell
import ifcpatch


def by_guid(model, guid):
    try:
        return model.by_guid(guid)
    except RuntimeError:
        return None


def restore(source, part):
    """Copy fills and path connections from source to part where both ends are in part."""
    restored = {"IfcRelFillsElement": 0, "IfcRelConnectsPathElements": 0}
    for rel in source.by_type("IfcRelFillsElement"):
        opening = by_guid(part, rel.RelatingOpeningElement.GlobalId)
        filling = by_guid(part, rel.RelatedBuildingElement.GlobalId)
        if opening and filling and not by_guid(part, rel.GlobalId):
            part.createIfcRelFillsElement(rel.GlobalId, None, rel.Name, rel.Description, opening, filling)
            restored["IfcRelFillsElement"] += 1
    for rel in source.by_type("IfcRelConnectsPathElements"):
        relating = by_guid(part, rel.RelatingElement.GlobalId)
        related = by_guid(part, rel.RelatedElement.GlobalId)
        if relating and related and not by_guid(part, rel.GlobalId):
            part.createIfcRelConnectsPathElements(
                rel.GlobalId, None, rel.Name, rel.Description, None, relating, related,
                rel.RelatingPriorities, rel.RelatedPriorities,
                rel.RelatedConnectionType, rel.RelatingConnectionType)
            restored["IfcRelConnectsPathElements"] += 1
    return restored


def extract_storey(source, path, name):
    part = ifcpatch.execute({"input": path, "file": source, "recipe": "ExtractElements",
                             "arguments": [f'IfcElement, location="{name}"']})
    return part, restore(source, part)


if __name__ == "__main__":
    path, name, out = sys.argv[1:4]
    model = ifcopenshell.open(path)
    part, restored = extract_storey(model, path, name)
    part.write(out)
    print(f"{name}: {len(part.by_type('IfcElement'))} elements -> {out}; restored", restored)
