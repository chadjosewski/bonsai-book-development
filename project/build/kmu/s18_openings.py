"""Chapter 18: window types W01 and W02, door type D01, and nine filled openings in the south walls.

Mirrors what Bonsai's window and door tools do: the type's Profile, Body and Plan
representations come from ifcopenshell.api.geometry.add_window_representation /
add_door_representation, the parameters are kept as JSON in BBIM_Window / BBIM_Door
(so Bonsai can edit them later), and each opening is the type's elevation profile
extruded 1.2 m through the wall, shared between openings of the same type through
one representation map.
"""
import json

import numpy as np

import ifcopenshell
import ifcopenshell.api.attribute
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.representation
import ifcopenshell.util.shape_builder

from common import LIBRARIES, by_name

CHECKPOINT = "18-openings"

WINDOW_LINING = {"lining_depth": 0.05, "lining_thickness": 0.05, "lining_offset": 0.05,
                 "lining_to_panel_offset_x": 0.025, "lining_to_panel_offset_y": 0.025,
                 "mullion_thickness": 0.05, "first_mullion_offset": 0.3}
WINDOW_PANELS = {"frame_depth": [0.035, 0.035, 0.035], "frame_thickness": [0.035, 0.035, 0.035]}
DOOR_LINING = {"lining_depth": 0.05, "lining_thickness": 0.05, "lining_offset": 0.0,
               "lining_to_panel_offset_x": 0.025, "lining_to_panel_offset_y": 0.025,
               "transom_thickness": 0.0, "casing_thickness": 0.075, "casing_depth": 0.005,
               "threshold_thickness": 0.025, "threshold_depth": 0.1, "threshold_offset": 0.0}
DOOR_PANEL = {"panel_depth": 0.035, "panel_width_ratio": 1.0}

# (storey, type, x along the wall, sill height above the storey)
WINDOWS = [("Ground Floor", "W01", 2.0, 0.5), ("Ground Floor", "W01", 13.6, 0.5)] + [
    (storey, "W02", x, 0.9) for storey in ("Level 1", "Level 2") for x in (2.25, 8.25, 14.25)]
DOOR = ("Ground Floor", "D01", 8.1, 0.0)


def build(model):
    library = ifcopenshell.open(str(LIBRARIES / "IFC4 Demo Library.ifc"))
    ifcopenshell.api.project.append_asset(model, library=library, element=by_name(library, "IfcWindowType", "WT01"))

    types = {
        "W01": _window_type(model, "W01", "Shop window", 2.4, 2.4),
        "W02": _window_type(model, "W02", "Office window", 1.5, 1.5),
        "D01": _door_type(model, "D01", 2.3, 1.8),
    }
    opening_maps = {}
    walls = {_storey_of(w): w for w in model.by_type("IfcWall") if w.Name == "Wall" and _is_south(w)}

    for storey, type_name, x, sill in WINDOWS + [DOOR]:
        element_type = types[type_name]
        ifc_class = "IfcDoor" if element_type.is_a("IfcDoorType") else "IfcWindow"
        filling = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=ifc_class[3:])
        ifcopenshell.api.spatial.assign_container(model, products=[filling], relating_structure=by_name(model, "IfcBuildingStorey", storey))
        ifcopenshell.api.type.assign_type(model, related_objects=[filling], relating_type=element_type)
        data = json.loads(ifcopenshell.util.element.get_pset(element_type, "BBIM_Door" if ifc_class == "IfcDoor" else "BBIM_Window", "Data"))
        attributes = {"OverallHeight": data["overall_height"], "OverallWidth": data["overall_width"]}
        attributes["OperationType" if ifc_class == "IfcDoor" else "PartitioningType"] = data["door_type" if ifc_class == "IfcDoor" else "window_type"]
        ifcopenshell.api.attribute.edit_attributes(model, product=filling, attributes=attributes)

        wall = walls[storey]
        opening = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name="Opening", predefined_type="OPENING")
        opening.ObjectPlacement = model.createIfcLocalPlacement(wall.ObjectPlacement, _axis(model, (x, 0.0, sill)))
        if type_name not in opening_maps:
            opening_maps[type_name] = _opening_map(model, element_type)
        _map_onto(model, opening, opening_maps[type_name])
        filling.ObjectPlacement = model.createIfcLocalPlacement(opening.ObjectPlacement, _axis(model, (0.0, 0.0, 0.0)))
        ifcopenshell.api.feature.add_feature(model, feature=opening, element=wall)
        ifcopenshell.api.feature.add_filling(model, opening=opening, element=filling)
        _move_aspects(model, element_type, filling)
    return model


# Bonsai's window and door tools name the parts of the Body shape (Lining, Framing, Glazing...)
# with shape aspects, which Chapter 42 uses to give each part its material. Bonsai makes a type
# from the first element you place, so the aspects belong to that first element's shape.
_HOLDERS = {}


def _aspects_holder(model, element_type, context):
    if context.ContextIdentifier != "Body" or context.TargetView != "MODEL_VIEW":
        return None
    holder = model.createIfcProductDefinitionShape(None, None, [])
    _HOLDERS[element_type.id()] = holder
    return holder


def _move_aspects(model, element_type, filling):
    holder = _HOLDERS.pop(element_type.id(), None)
    if holder is None:
        return
    for aspect in holder.HasShapeAspects:
        aspect.PartOfProductDefinitionShape = filling.Representation
    model.remove(holder)


def _window_type(model, name, description, height, width):
    element_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcWindowType", name=name, predefined_type="WINDOW")
    ifcopenshell.api.attribute.edit_attributes(model, product=element_type, attributes={
        "Description": description, "PartitioningType": "DOUBLE_PANEL_VERTICAL"})
    lining = {_camel(k): v for k, v in WINDOW_LINING.items()}
    panels = [{"FrameDepth": WINDOW_PANELS["frame_depth"][i], "FrameThickness": WINDOW_PANELS["frame_thickness"][i]} for i in range(2)]
    for context in _contexts(model):
        representation = ifcopenshell.api.geometry.add_window_representation(
            model, context=context, overall_height=height, overall_width=width,
            partition_type="DOUBLE_PANEL_VERTICAL", lining_properties=lining, panel_properties=panels,
            part_of_product=_aspects_holder(model, element_type, context))
        ifcopenshell.api.geometry.assign_representation(model, product=element_type, representation=representation)
    _bbim(model, element_type, "BBIM_Window", {
        "window_type": "DOUBLE_PANEL_VERTICAL", "overall_height": height, "overall_width": width,
        "lining_properties": WINDOW_LINING, "panel_properties": WINDOW_PANELS})
    return element_type


def _door_type(model, name, height, width):
    element_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDoorType", name=name, predefined_type="DOOR")
    ifcopenshell.api.attribute.edit_attributes(model, product=element_type, attributes={"OperationType": "DOUBLE_DOOR_SINGLE_SWING"})
    lining = {_camel(k): v for k, v in DOOR_LINING.items()}
    panel = {"PanelDepth": DOOR_PANEL["panel_depth"], "PanelWidth": DOOR_PANEL["panel_width_ratio"]}
    for context in _contexts(model):
        representation = ifcopenshell.api.geometry.add_door_representation(
            model, context=context, overall_height=height, overall_width=width,
            operation_type="DOUBLE_DOOR_SINGLE_SWING", lining_properties=lining, panel_properties=panel,
            part_of_product=_aspects_holder(model, element_type, context))
        if representation:
            ifcopenshell.api.geometry.assign_representation(model, product=element_type, representation=representation)
    _bbim(model, element_type, "BBIM_Door", {
        "door_type": "DOUBLE_DOOR_SINGLE_SWING", "overall_height": height, "overall_width": width,
        "lining_properties": DOOR_LINING, "panel_properties": DOOR_PANEL})
    return element_type


def _contexts(model):
    """Profile first, then Body, then Plan, the order Bonsai uses (see its #2744)."""
    get = ifcopenshell.util.representation.get_context
    return [get(model, "Model", "Profile", "ELEVATION_VIEW"), get(model, "Model", "Body", "MODEL_VIEW"),
            get(model, "Plan", "Body", "PLAN_VIEW")]


def _bbim(model, element, name, data):
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name=name)
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Data": json.dumps(data)})


def _opening_map(model, element_type):
    """The type's elevation profile, extruded 1.2 m through the wall, as one shared map."""
    builder = ifcopenshell.util.shape_builder.ShapeBuilder(model)
    profile = ifcopenshell.util.representation.get_representation(element_type, "Model", "Profile", "ELEVATION_VIEW")
    profile = ifcopenshell.util.representation.resolve_representation(profile)
    curve_3d = profile.Items[0]
    points = model.createIfcCartesianPointList2D([(p[0], p[2]) for p in curve_3d.Points.CoordList])
    curve_2d = model.createIfcIndexedPolyCurve(Points=points, Segments=[builder.deep_copy(s) for s in curve_3d.Segments] if curve_3d.Segments else None)
    extrusion = builder.extrude(curve_2d, magnitude=1.2, position=np.array([0.0, -0.6, 0.0]), **builder.extrude_kwargs("Y"))
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    representation = builder.get_representation(body, [extrusion])
    return model.createIfcRepresentationMap(_axis(model, (0.0, 0.0, 0.0)), representation)


def _map_onto(model, product, representation_map):
    operator = model.createIfcCartesianTransformationOperator3D(
        model.createIfcDirection((1.0, 0.0, 0.0)), model.createIfcDirection((0.0, 1.0, 0.0)),
        model.createIfcCartesianPoint((0.0, 0.0, 0.0)), 1.0, model.createIfcDirection((0.0, 0.0, 1.0)))
    item = model.createIfcMappedItem(representation_map, operator)
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    representation = model.createIfcShapeRepresentation(body, "Body", "MappedRepresentation", [item])
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=representation)


def _axis(model, location):
    return model.createIfcAxis2Placement3D(model.createIfcCartesianPoint(location), None, None)


def _camel(key):
    return "".join(part.capitalize() for part in key.split("_"))


def _storey_of(element):
    return element.ContainedInStructure[0].RelatingStructure.Name


def _is_south(wall):
    """The south wall is the one whose placement axis runs along +x from the origin of each storey."""
    import ifcopenshell.util.placement
    matrix = ifcopenshell.util.placement.get_local_placement(wall.ObjectPlacement)
    return abs(matrix[0][3]) < 1e-6 and abs(matrix[1][3]) < 1e-6 and matrix[0][0] > 0.99
