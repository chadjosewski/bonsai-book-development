"""Chapter 23: tidy the types. Purge the library types nothing uses (with their material sets,
the library's unused "Unknown" material and its unused styles), and name every typed element after its type, as Bonsai's
"rename occurrences to type name" does."""
import ifcopenshell
import ifcopenshell.api.material
import ifcopenshell.api.root
import ifcopenshell.api.style
import ifcopenshell.util.element

CHECKPOINT = "23-types"

UNUSED_TYPES = [("IfcBeamType", "B1"), ("IfcColumnType", "C1"), ("IfcDoorType", "DT01"),
                ("IfcSlabType", "FLR200"), ("IfcWallType", "WAL200"), ("IfcWindowType", "WT01")]


def build(model):
    for ifc_class, name in UNUSED_TYPES:
        element_type = next(t for t in model.by_type(ifc_class) if t.Name == name)
        assert not ifcopenshell.util.element.get_types(element_type), f"{name} is in use"
        ifcopenshell.api.root.remove_product(model, product=element_type)
    # removing a type leaves its material set behind; purge sets nothing uses any more
    for ifc_class in ("IfcMaterialLayerSet", "IfcMaterialProfileSet", "IfcMaterialConstituentSet"):
        for material_set in sorted(model.by_type(ifc_class), key=lambda e: e.id()):
            if not any(r.is_a("IfcRelAssociatesMaterial") or r.is_a("IfcMaterialUsageDefinition")
                       for r in model.get_inverse(material_set)):
                ifcopenshell.api.material.remove_material_set(model, material=material_set)
    for material in [m for m in model.by_type("IfcMaterial") if m.Name == "Unknown"]:
        if not model.get_total_inverses(material):
            ifcopenshell.api.material.remove_material(model, material=material)

    # and the library's surface styles that nothing is styled with any more
    for style in sorted(model.by_type("IfcSurfaceStyle"), key=lambda e: e.id()):
        if not any(i.is_a("IfcStyledItem") or i.is_a("IfcMaterialDefinitionRepresentation") or i.is_a("IfcStyledRepresentation")
                   for i in model.get_inverse(style)):
            ifcopenshell.api.style.remove_style(model, style=style)

    for element in sorted(model.by_type("IfcElement"), key=lambda e: e.id()):
        element_type = ifcopenshell.util.element.get_type(element)
        if element_type is not None:
            element.Name = element_type.Name
    return model
