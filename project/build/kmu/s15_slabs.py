"""Chapter 15: the SL-220 slab type, the three floor slabs hung below their levels, walls stopped under them.
The roof slab is Chapter 16's (s16_roofs)."""
import numpy as np

import ifcopenshell.api.attribute
import ifcopenshell.guid
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type

from common import body_context, by_name

CHECKPOINT = "15-slabs"

THICKNESS = 0.22
# Storey, predefined type, origin x, outline in local coordinates. The Level 1 and Level 2
# slabs (and Chapter 16's roof slab) were drawn from the last wall column, so their origin is at x = 18.
SLABS = [
    ("Ground Floor", "BASESLAB", 0.0, [(0, 0), (0, 12), (18, 12), (18, 0)]),
    ("Level 1", "FLOOR", 18.0, [(0, 0), (0, 12), (-18, 12), (-18, 0)]),
    ("Level 2", "FLOOR", 18.0, [(0, 0), (0, 12), (-18, 12), (-18, 0)]),
]


def build(model):
    concrete = ifcopenshell.api.material.add_material(model, name="Reinforced concrete", category="concrete")

    slab_type = ifcopenshell.api.root.copy_class(model, product=by_name(model, "IfcSlabType", "FLR200"))
    ifcopenshell.api.attribute.edit_attributes(model, product=slab_type, attributes={"Name": "SL-220"})
    layer_set = ifcopenshell.api.material.add_material_set(model, name="SL-220", set_type="IfcMaterialLayerSet")
    layer = ifcopenshell.api.material.add_layer(model, layer_set=layer_set, material=concrete)
    ifcopenshell.api.material.edit_layer(model, layer=layer, attributes={"LayerThickness": THICKNESS, "Name": "Reinforced concrete"})
    ifcopenshell.api.material.unassign_material(model, products=[slab_type])
    ifcopenshell.api.material.assign_material(model, products=[slab_type], type="IfcMaterialLayerSet", material=layer_set)

    slabs = {}
    for storey_name, predefined, x, outline in SLABS:
        storey = by_name(model, "IfcBuildingStorey", storey_name)
        slabs[storey_name] = make_slab(model, storey, slab_type, predefined, x, outline)

    # Extend To Underside: each storey's walls stop under the slab above.
    for storey_name, above in [("Ground Floor", "Level 1"), ("Level 1", "Level 2")]:
        extend_to_underside(model, storey_name, above, slabs[above])
    return model


def extend_to_underside(model, storey_name, above, slab):
    storey = by_name(model, "IfcBuildingStorey", storey_name)
    height = by_name(model, "IfcBuildingStorey", above).Elevation - storey.Elevation - THICKNESS
    for wall in sorted((e for e in storey.ContainsElements[0].RelatedElements if e.is_a("IfcWall")), key=lambda e: e.id()):
        body = next(r for r in wall.Representation.Representations if r.RepresentationIdentifier == "Body")
        body.Items[0].Depth = height
        model.createIfcRelConnectsElements(
            ifcopenshell.guid.new(), None, None, "TOP", None, slab, wall)


def make_slab(model, storey, slab_type, predefined, x, outline):
    slab = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSlab", name="Slab", predefined_type=predefined)
    ifcopenshell.api.spatial.assign_container(model, products=[slab], relating_structure=storey)
    ifcopenshell.api.type.assign_type(model, related_objects=[slab], relating_type=slab_type)
    usage = next(r.RelatingMaterial for r in slab.HasAssociations if r.is_a("IfcRelAssociatesMaterial"))
    usage.DirectionSense = "NEGATIVE"

    matrix = np.eye(4)
    matrix[:3, 3] = [x, 0.0, storey.Elevation]
    ifcopenshell.api.geometry.edit_object_placement(model, product=slab, matrix=matrix)

    points = model.createIfcCartesianPointList2D([[float(a), float(b)] for a, b in outline + [outline[0]]])
    curve = model.createIfcIndexedPolyCurve(points, None, None)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, curve)
    position = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
    solid = model.createIfcExtrudedAreaSolid(profile, position, model.createIfcDirection((0.0, 0.0, -1.0)), THICKNESS)
    body = model.createIfcShapeRepresentation(body_context(model), "Body", "SweptSolid", [solid])
    ifcopenshell.api.geometry.assign_representation(model, product=slab, representation=body)

    pset = ifcopenshell.api.pset.add_pset(model, product=slab, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": "Bonsai.DumbLayer3"})
    return slab

