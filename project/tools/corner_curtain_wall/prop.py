"""The tool's settings, stored on the scene so they're remembered between uses.

Licence: GPL-3.0-or-later.
"""
import bpy
import bonsai.tool as tool
import ifcopenshell.util.element

_cache = {}         # Blender needs enum item strings kept alive while they're shown


def _rectangle(material):
    return material.MaterialProfiles and material.MaterialProfiles[0].Profile.is_a("IfcRectangleProfileDef")


def _types(ifc_class, material_class, check=lambda material: True):
    model = tool.Ifc.get()
    if model is None:
        return []
    items = []
    for element_type in sorted(model.by_type(ifc_class), key=lambda t: t.Name or ""):
        material = ifcopenshell.util.element.get_material(element_type)
        if material is not None and material.is_a(material_class) and check(material):
            items.append((str(element_type.id()), element_type.Name or "Unnamed", element_type.Description or ""))
    _cache[ifc_class] = items
    return items


def mullion_types(self, context):
    return _types("IfcMemberType", "IfcMaterialProfileSet", _rectangle)


def glass_types(self, context):
    return _types("IfcPlateType", "IfcMaterialLayerSet")


class CornerCurtainWallProperties(bpy.types.PropertyGroup):
    mullion_type: bpy.props.EnumProperty(name="Mullion Type", items=mullion_types,
                                         description="An IfcMemberType with a rectangular profile")
    glass_type: bpy.props.EnumProperty(name="Glass Type", items=glass_types,
                                       description="An IfcPlateType with a material layer set")
    module: bpy.props.FloatProperty(name="Module", default=1.35, min=0.3, unit="LENGTH",
                                    description="Width of a full panel, centre to centre of the mullions")
    height: bpy.props.FloatProperty(name="Height", default=3.4, min=0.3, unit="LENGTH",
                                    description="From the storey's elevation to the top of the top transom")
    name: bpy.props.StringProperty(name="Name", default="Curtain wall")
