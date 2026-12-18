"""Chapter 20: floor finishes (FL-80) on every storey and the flat-roof build-up (RF-260).

The floor finish on Level 1 gets its own cut-out around the stairwell, like the slab below it.
"""
import numpy as np

import ifcopenshell
import ifcopenshell.api.attribute
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element

from common import body_context, box_representation, by_name, place_relative

CHECKPOINT = "20-coverings"

MATERIALS = [("Cement screed", "concrete"), ("Ceramic tiles", None), ("EPS insulation", "plastic"),
             ("Bituminous membrane", None), ("Gravel", "stone")]
FLOOR = ("FL-80", "FLOORING", "Floor finish: screed and tiles", [("Cement screed", 0.07), ("Ceramic tiles", 0.01)])
ROOF = ("RF-260", "ROOFING", "Roof build-up: insulation, membrane, gravel",
        [("EPS insulation", 0.2), ("Bituminous membrane", 0.01), ("Gravel", 0.05)])

INNER = 0.34                               # floor finishes stop at the inside face of the 340 mm walls
FLOORS = [("Ground Floor", 0.0), ("Level 1", 4.0), ("Level 2", 7.2)]
ROOF_Z = 10.4
STAIRWELL_FINISH = ((6.66, 1.2, 0.3), [[1, 0, 0, 14.33], [0, 1, 0, 11.06], [0, 0, 1, 4.04], [0, 0, 0, 1]])


def build(model):
    for name, category in MATERIALS:
        ifcopenshell.api.material.add_material(model, name=name, category=category)
    floor_type = _covering_type(model, *FLOOR)
    roof_type = _covering_type(model, *ROOF)

    for storey_name, z in FLOORS:
        storey = by_name(model, "IfcBuildingStorey", storey_name)
        covering = _covering(model, "Covering0", floor_type, storey, (9.0, 6.0, z))
        hx, hy = 9.0 - INNER, 6.0 - INNER
        _extrude(model, covering, [(-hx, -hy), (-hx, hy), (hx, hy), (hx, -hy)], 0.08)
        if storey_name == "Level 1":
            opening = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name="Stairwell finish")
            place_relative(model, opening, covering, STAIRWELL_FINISH[1])
            for representation in box_representation(model, STAIRWELL_FINISH[0]):
                ifcopenshell.api.geometry.assign_representation(model, product=opening, representation=representation)
            ifcopenshell.api.feature.add_feature(model, feature=opening, element=covering)

    roof = _covering(model, "Covering", roof_type, by_name(model, "IfcBuildingStorey", "Roof"), (18.0, 0.0, ROOF_Z))
    _extrude(model, roof, [(0.0, 0.0), (0.0, 12.0), (-18.0, 12.0), (-18.0, 0.0), (0.0, 0.0)], 0.26)
    pset = ifcopenshell.api.pset.add_pset(model, product=roof, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": "Bonsai.DumbLayer3"})   # direction comes from the type
    return model


def _covering_type(model, name, predefined_type, description, layers):
    element_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCoveringType", name=name, predefined_type=predefined_type)
    ifcopenshell.api.attribute.edit_attributes(model, product=element_type, attributes={"Description": description})
    layer_set = ifcopenshell.api.material.add_material_set(model, name=name, set_type="IfcMaterialLayerSet")
    for material_name, thickness in layers:
        layer = ifcopenshell.api.material.add_layer(model, layer_set=layer_set, material=by_name(model, "IfcMaterial", material_name))
        ifcopenshell.api.material.edit_layer(model, layer=layer, attributes={"LayerThickness": thickness, "Name": material_name})
    ifcopenshell.api.material.assign_material(model, products=[element_type], type="IfcMaterialLayerSet", material=layer_set)
    pset = ifcopenshell.api.pset.add_pset(model, product=element_type, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"LayerSetDirection": "AXIS3"})
    return element_type


def _covering(model, name, element_type, storey, origin):
    covering = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCovering", name=name)
    ifcopenshell.api.spatial.assign_container(model, products=[covering], relating_structure=storey)
    ifcopenshell.api.type.assign_type(model, related_objects=[covering], relating_type=element_type)
    matrix = np.eye(4)
    matrix[:3, 3] = origin
    ifcopenshell.api.geometry.edit_object_placement(model, product=covering, matrix=matrix)
    return covering


def _extrude(model, product, outline, depth):
    curve = model.createIfcIndexedPolyCurve(model.createIfcCartesianPointList2D(outline), None, False)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, curve)
    position = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
    solid = model.createIfcExtrudedAreaSolid(profile, position, model.createIfcDirection((0.0, 0.0, 1.0)), depth)
    body = model.createIfcShapeRepresentation(body_context(model), "Body", "SweptSolid", [solid])
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=body)
