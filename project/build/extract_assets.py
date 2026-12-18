"""Extract geometry that only Bonsai's Blender-side generators can make into an asset library.

Stairs, railings and hand-modelled shapes are made by Bonsai inside Blender and stored as
meshes; the IfcOpenShell API can't regenerate them. The build steps take them from this
library instead, the way Bonsai's asset library works. Run once per source checkpoint;
the result is committed, and the build never reads the checkpoints it's compared with.

Usage: python project/build/extract_assets.py
Licence: GPL-3.0-or-later.
"""
import pathlib

import ifcopenshell
import ifcopenshell.api.context
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.unit

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent / "libraries" / "KMU assets.ifc"

# (source checkpoint, class, name) of assets to keep. Types come with their representation
# maps and property sets; for a product only its shape is kept, on a type named "<name> shape".
ASSETS = [
    ("19-stair", "IfcStairFlightType", "ST01"),
    ("19-stair", "IfcRailingType", "RL01"),
    ("19-stair", "IfcOpeningElement", "Stairwell"),
]


def main():
    library = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(library, ifc_class="IfcProject", name="KMU assets")
    ifcopenshell.api.unit.assign_unit(library, length={"is_metric": True, "raw": "METERS"})
    model = ifcopenshell.api.context.add_context(library, context_type="Model")
    for identifier, view in (("Body", "MODEL_VIEW"), ("Box", "MODEL_VIEW")):
        ifcopenshell.api.context.add_context(library, context_type="Model", context_identifier=identifier, target_view=view, parent=model)
    sources = {}
    for checkpoint, ifc_class, name in ASSETS:
        source = sources.setdefault(checkpoint, ifcopenshell.open(str(ROOT / "project" / "kmu" / f"{checkpoint}.ifc")))
        element = next(e for e in source.by_type(ifc_class) if e.Name == name)
        if element.is_a("IfcTypeProduct"):
            ifcopenshell.api.project.append_asset(library, library=source, element=element)
        else:
            # a product can't stand alone (an opening needs a placement and a host), so keep
            # its shape on a placeholder type, as representation maps
            copy = ifcopenshell.api.root.create_entity(library, ifc_class="IfcBuildingElementProxyType", name=f"{name} shape")
            for representation in element.Representation.Representations:
                _copy_representation(library, representation, copy)
    for e in library.by_type("IfcRoot"):
        e.OwnerHistory = None
    library.header.file_name.time_stamp = "2026-12-05T00:00:00"
    library.write(str(OUT))
    print("wrote", OUT, [(e.is_a(), e.Name) for e in library.by_type("IfcRoot") if not e.is_a("IfcRelationship")])


def _copy_representation(library, representation, product):
    import ifcopenshell.api.geometry
    import ifcopenshell.util.representation as ur

    context = ur.get_context(library, "Model", representation.ContextOfItems.ContextIdentifier,
                             representation.ContextOfItems.TargetView)
    items = [library.add(item) for item in representation.Items]
    copy = library.createIfcShapeRepresentation(context, representation.RepresentationIdentifier,
                                                representation.RepresentationType, items)
    ifcopenshell.api.geometry.assign_representation(library, product=product, representation=copy)


if __name__ == "__main__":
    main()
