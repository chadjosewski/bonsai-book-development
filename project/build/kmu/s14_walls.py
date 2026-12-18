"""Chapter 14: the EW-340 exterior wall type and its walls on three storeys."""
import numpy as np

import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type

from common import axis_context, body_context, by_name

CHECKPOINT = "14-walls"

# Name, description, category
MATERIALS = [
    ("Render", "Mineral render, exterior", None),
    ("Mineral wool", "Insulation, ETICS", None),
    ("Calcium silicate masonry", None, "block"),
    ("Gypsum plaster", None, "gypsum"),
]
# Exterior to interior: material, thickness
LAYERS = [("Render", 0.01), ("Mineral wool", 0.14), ("Calcium silicate masonry", 0.175), ("Gypsum plaster", 0.015)]
STOREY_HEIGHTS = [("Ground Floor", 4.0), ("Level 1", 3.2), ("Level 2", 3.2)]
# The outer face, counter-clockwise from A/01, so the layers (positive side) are inside.
OUTLINE = [(0.0, 0.0), (18.0, 0.0), (18.0, 12.0), (0.0, 12.0)]


def build(model):
    materials = {}
    for name, description, category in MATERIALS:
        material = ifcopenshell.api.material.add_material(model, name=name, category=category)
        if description:
            material.Description = description
        materials[name] = material

    # Duplicate Type, rename, then give the copy its own four layers.
    wall_type = ifcopenshell.api.root.copy_class(model, product=by_name(model, "IfcWallType", "WAL200"))
    ifcopenshell.api.attribute.edit_attributes(model, product=wall_type, attributes={"Name": "EW-340"})
    layer_set = ifcopenshell.api.material.add_material_set(model, name="EW-340", set_type="IfcMaterialLayerSet")
    for name, thickness in LAYERS:
        layer = ifcopenshell.api.material.add_layer(model, layer_set=layer_set, material=materials[name])
        ifcopenshell.api.material.edit_layer(model, layer=layer, attributes={"LayerThickness": thickness, "Name": name})
    ifcopenshell.api.material.unassign_material(model, products=[wall_type])
    ifcopenshell.api.material.assign_material(model, products=[wall_type], type="IfcMaterialLayerSet", material=layer_set)

    thickness = sum(t for _, t in LAYERS)
    for storey_name, height in STOREY_HEIGHTS:
        storey = by_name(model, "IfcBuildingStorey", storey_name)
        walls = []
        for i, start in enumerate(OUTLINE):
            end = OUTLINE[(i + 1) % len(OUTLINE)]
            walls.append(_wall(model, storey, wall_type, start, end, height, thickness))
        for i, wall in enumerate(walls):
            following = walls[(i + 1) % len(walls)]
            ifcopenshell.api.geometry.connect_path(model, relating_element=following, related_element=wall,
                                                   relating_connection="ATSTART", related_connection="ATEND")
    return model


def _wall(model, storey, wall_type, start, end, height, thickness):
    wall = ifcopenshell.api.root.create_entity(model, ifc_class="IfcWall", name="Wall")
    ifcopenshell.api.spatial.assign_container(model, products=[wall], relating_structure=storey)
    ifcopenshell.api.type.assign_type(model, related_objects=[wall], relating_type=wall_type)

    start, end = np.array(start), np.array(end)
    direction = (end - start) / np.linalg.norm(end - start)
    length = float(np.linalg.norm(end - start))
    matrix = np.eye(4)
    matrix[:3, 0] = [direction[0], direction[1], 0.0]
    matrix[:3, 1] = [-direction[1], direction[0], 0.0]
    matrix[:3, 3] = [start[0], start[1], storey.Elevation]
    ifcopenshell.api.geometry.edit_object_placement(model, product=wall, matrix=matrix)

    # Mitred at both ends, as Bonsai joins the corners of a closed outline.
    t = thickness
    profile_points = [(0.0, 0.0), (t, t), (length - t, t), (length, 0.0)]
    point_list = model.createIfcCartesianPointList2D([list(p) for p in profile_points])
    outline = model.createIfcIndexedPolyCurve(point_list, [model.createIfcLineIndex([1, 2, 3, 4, 1])], None)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, outline)
    position = model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint((0.0, 0.0, 0.0)), model.createIfcDirection((0.0, 0.0, 1.0)), model.createIfcDirection((1.0, 0.0, 0.0)))
    solid = model.createIfcExtrudedAreaSolid(profile, position, model.createIfcDirection((0.0, 0.0, 1.0)), height)
    body = model.createIfcShapeRepresentation(body_context(model), "Body", "SweptSolid", [solid])
    axis_points = model.createIfcCartesianPointList2D([[0.0, 0.0], [length, 0.0]])
    axis = model.createIfcShapeRepresentation(axis_context(model), "Axis", "Curve2D", [model.createIfcIndexedPolyCurve(axis_points, None, None)])
    ifcopenshell.api.geometry.assign_representation(model, product=wall, representation=axis)
    ifcopenshell.api.geometry.assign_representation(model, product=wall, representation=body)

    pset = ifcopenshell.api.pset.add_pset(model, product=wall, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": "Bonsai.DumbLayer2"})
    return wall
