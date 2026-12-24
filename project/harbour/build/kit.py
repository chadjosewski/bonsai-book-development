"""Building blocks for the Rheinhafen Quarter build scripts.

Each helper makes an element the way Bonsai's own tools make it, so a reader who opens the
model in Bonsai can edit it with the same tools the chapters teach: layered walls and slabs
carry a material layer set usage, an Axis or a footprint, and Bonsai's EPset_Parametric;
columns and beams carry a profile set usage. The shapes come from definitions.py, never from
numbers typed here.

Licence: GPL-3.0-or-later.
"""
from __future__ import annotations

import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.profile
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.representation

import definitions as D

# Material name: (category, description). Categories are IFC4's recommended values.
MATERIALS = {
    "Waterproof concrete": ("concrete", "Concrete C30/37, water-impermeable (WU)"),
    "Concrete": ("concrete", "Concrete C30/37"),
    "Render": (None, "Mineral render, exterior"),
    "Mineral wool": (None, "Insulation, ETICS"),
    "Gypsum plaster": ("gypsum", None),
    "Metal stud with gypsum board": ("gypsum", "Partition, metal stud, two layers of gypsum board each side"),
    "Brick": ("brick", "Existing solid brick, 1928"),
    "Aluminium": ("aluminium", "Window and curtain wall frames"),
    "Glass": ("glass", "Triple glazing"),
}

# Materials the warehouse survey adds (step 8).
MATERIALS_EXISTING = {
    "Timber": ("wood", "Existing softwood, 1928"),
    "Steel": ("steel", "Existing steel, 1928"),
    "Clay tiles": (None, "Existing clay roof tiles on battens"),
}
# ... and the refurbishment (step 9).
MATERIALS_NEW = {
    "Screed": ("concrete", "Cement screed"),
    "XPS insulation": (None, "Extruded polystyrene, under the new ground slab"),
}

ENGINE = {"IfcWallType": "Bonsai.DumbLayer2", "IfcSlabType": "Bonsai.DumbLayer3", "IfcRampFlightType": "Bonsai.DumbLayer3",
          "IfcColumnType": "Bonsai.DumbProfile", "IfcBeamType": "Bonsai.DumbProfile",
          "IfcMemberType": "Bonsai.DumbProfile", "IfcPlateType": "Bonsai.DumbLayer3"}
PROFILE_MATERIAL = {"IfcMemberType": "Aluminium", "SB-150x300": "Steel", "CI-200": "Steel", "TM-100x250": "Timber",
                    "HEA-200": "Steel", "HEA-300": "Steel", "SC-200": "Steel",
                    "HEB-200": "Steel", "SHS-120": "Steel", "TR-40": "Steel", "TR-24": "Steel", "TN-72": "Steel"}


# ---------------------------------------------------------------- lookups

def by_name(model, ifc_class, name):
    found = [e for e in model.by_type(ifc_class) if e.Name == name]
    if len(found) != 1:
        raise LookupError(f"{len(found)} {ifc_class} named {name!r}")
    return found[0]


def context(model, identifier, view, context_type="Model"):
    return next(c for c in model.by_type("IfcGeometricRepresentationSubContext")
                if c.ContextIdentifier == identifier and c.TargetView == view
                and c.ContextType == context_type)


def storey(model, name, building="Building A"):
    building = by_name(model, "IfcBuilding", building)
    for rel in building.IsDecomposedBy:
        for part in rel.RelatedObjects:
            if part.is_a("IfcBuildingStorey") and part.Name == name:
                return part
    raise LookupError(f"no storey {name!r} in {building.Name}")


def element_type(model, name):
    return by_name(model, D.TYPES_BY_NAME[name].ifc_class, name)


# ---------------------------------------------------------------- project

def contexts(model):
    """The contexts Bonsai's New Project makes."""
    model3d = ifcopenshell.api.context.add_context(model, context_type="Model")
    for identifier, view in [("Body", "MODEL_VIEW"), ("Axis", "GRAPH_VIEW"), ("Box", "MODEL_VIEW"),
                             ("Annotation", "SECTION_VIEW"), ("Annotation", "ELEVATION_VIEW"),
                             ("Annotation", "MODEL_VIEW"), ("Annotation", "PLAN_VIEW"),
                             ("Profile", "ELEVATION_VIEW")]:
        ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier=identifier,
                                             target_view=view, parent=model3d)
    plan = ifcopenshell.api.context.add_context(model, context_type="Plan")
    for identifier, view in [("Axis", "GRAPH_VIEW"), ("Body", "PLAN_VIEW"), ("FootPrint", "PLAN_VIEW"),
                             ("Annotation", "PLAN_VIEW"), ("Annotation", "REFLECTED_PLAN_VIEW")]:
        ifcopenshell.api.context.add_context(model, context_type="Plan", context_identifier=identifier,
                                             target_view=view, parent=plan)


def place(model, product, x=0.0, y=0.0, z=0.0, direction=(1.0, 0.0)):
    """Place a product at (x, y, z) with its x axis along `direction` (in plan)."""
    dx, dy = direction
    length = (dx * dx + dy * dy) ** 0.5
    dx, dy = dx / length, dy / length
    matrix = np.eye(4)
    matrix[:3, 0] = [dx, dy, 0.0]
    matrix[:3, 1] = [-dy, dx, 0.0]
    matrix[:3, 3] = [x, y, z]
    ifcopenshell.api.geometry.edit_object_placement(model, product=product, matrix=matrix)


# ---------------------------------------------------------------- types

def materials(model):
    made = {}
    for name, (category, description) in MATERIALS.items():
        material = ifcopenshell.api.material.add_material(model, name=name, category=category)
        if description:
            material.Description = description
        made[name] = material
    return made


def make_type(model, spec: D.Type, made_materials):
    element = ifcopenshell.api.root.create_entity(model, ifc_class=spec.ifc_class, name=spec.name,
                                                  predefined_type=spec.predefined_type or "NOTDEFINED")
    element.Description = spec.description
    if spec.layers:
        layer_set = ifcopenshell.api.material.add_material_set(model, name=spec.name, set_type="IfcMaterialLayerSet")
        for layer in spec.layers:
            item = ifcopenshell.api.material.add_layer(model, layer_set=layer_set, material=made_materials[layer.material])
            ifcopenshell.api.material.edit_layer(model, layer=item, attributes={"LayerThickness": layer.thickness,
                                                                                 "Name": layer.material})
        ifcopenshell.api.material.assign_material(model, products=[element], type="IfcMaterialLayerSet", material=layer_set)
    elif spec.ifc_class in ("IfcColumnType", "IfcBeamType", "IfcMemberType"):
        if len(spec.size) == 1:                      # a round bar: its diameter
            profile = model.create_entity("IfcCircleProfileDef", ProfileType="AREA", ProfileName=spec.name,
                                          Radius=spec.size[0] / 2)
        elif len(spec.size) == 4:                    # an I-section: width, depth, web, flange
            width, depth, web, flange = spec.size
            profile = model.create_entity("IfcIShapeProfileDef", ProfileType="AREA", ProfileName=spec.name,
                                          OverallWidth=width, OverallDepth=depth, WebThickness=web,
                                          FlangeThickness=flange)
        else:
            x, y = spec.size
            profile = model.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName=spec.name,
                                          XDim=x, YDim=y)
        profile_set = ifcopenshell.api.material.add_material_set(model, name=spec.name, set_type="IfcMaterialProfileSet")
        ifcopenshell.api.material.add_profile(model, profile_set=profile_set,
                                              material=made_materials[PROFILE_MATERIAL.get(spec.name, PROFILE_MATERIAL.get(spec.ifc_class, "Concrete"))],
                                              profile=profile, name=spec.name)
        ifcopenshell.api.material.assign_material(model, products=[element], type="IfcMaterialProfileSet",
                                                  material=profile_set)
    if spec.ifc_class in ENGINE:
        pset = ifcopenshell.api.pset.add_pset(model, product=element, name="EPset_Parametric")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": ENGINE[spec.ifc_class]})
    return element


# ---------------------------------------------------------------- elements

def _parametric(model, element, engine):
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": engine})


def _occurrence(model, ifc_class, type_name, container, name, predefined_type=None):
    element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name,
                                                  predefined_type=predefined_type)
    ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=element_type(model, type_name))
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
    return element


def wall(model, type_name, container, start, end, height, name="Wall", z=None, direction_sense="POSITIVE"):
    """A layered wall from `start` to `end` (plan, metres), its reference line on the outer face
    and its layers on the left of the direction of travel (DirectionSense POSITIVE), as Bonsai's
    Wall Tool draws it. `z` defaults to the container's elevation."""
    start, end = np.array(start, float), np.array(end, float)
    length = float(np.linalg.norm(end - start))
    element = _occurrence(model, "IfcWall", type_name, container, name)
    place(model, element, start[0], start[1], container.Elevation if z is None else z, tuple(end - start))
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.DirectionSense = direction_sense
    thickness = D.thickness(type_name)
    body = ifcopenshell.api.geometry.add_wall_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), length=length, height=height,
        thickness=thickness, direction_sense=direction_sense)
    axis = ifcopenshell.api.geometry.add_axis_representation(
        model, context=context(model, "Axis", "GRAPH_VIEW"), axis=((0.0, 0.0), (length, 0.0)))
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=axis)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbLayer2")
    return element


def join(model, first, second):
    """Join the end of `first` to the start of `second`, as Bonsai joins a polyline's corners."""
    ifcopenshell.api.geometry.connect_path(model, relating_element=second, related_element=first,
                                           relating_connection="ATSTART", related_connection="ATEND")


def close_loop(model, walls, height):
    """Join a closed run of walls corner to corner and mitre their bodies, as Bonsai does when a
    polyline is closed with C."""
    for i, wall in enumerate(walls):
        join(model, wall, walls[(i + 1) % len(walls)])
    regenerate(model, walls, height)


def regenerate(model, walls, height):
    """Rebuild the walls' bodies from their axes, layers and connections (mitres and butts)."""
    for wall in walls:
        axis = next(r for r in wall.Representation.Representations if r.RepresentationIdentifier == "Axis")
        points = axis.Items[0].Points.CoordList
        length = ((points[1][0] - points[0][0]) ** 2 + (points[1][1] - points[0][1]) ** 2) ** 0.5
        ifcopenshell.api.geometry.regenerate_wall_representation(model, wall=wall, length=length, height=height)


def slab(model, type_name, container, outline, name="Slab", z=None, direction_sense="NEGATIVE",
         predefined_type=None):
    """A layered slab with `outline` (plan, metres, anticlockwise), hanging below its level
    (DirectionSense NEGATIVE) as the Core tier's slabs do."""
    spec = D.TYPES_BY_NAME[type_name]
    element = _occurrence(model, "IfcSlab", type_name, container, name,
                          predefined_type=predefined_type or spec.predefined_type)
    place(model, element, 0.0, 0.0, container.Elevation if z is None else z)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.DirectionSense = direction_sense
    body = ifcopenshell.api.geometry.add_slab_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), depth=D.thickness(type_name),
        direction_sense=direction_sense, polyline=[tuple(p) for p in outline])
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbLayer3")
    return element


def ramp_flight(model, type_name, container, start, length, width, gradient, name="Ramp flight"):
    """A layered IfcRampFlight as Bonsai's Ramp Flight Tool makes it (Chapter 19): drawn flat as a
    slab outline from `start` (x, y, z), its north-west corner at the foot, `length` east in plan
    and `width` south, then tilted with Rotation Y so that it rises `gradient` going east. Its top
    passes through `start`, and its layers hang below it."""
    import math
    theta = math.atan(gradient)
    slope_length = length / math.cos(theta)
    element = _occurrence(model, "IfcRampFlight", type_name, container, name, predefined_type="STRAIGHT")
    matrix = np.eye(4)                    # Rotation Y of -theta: local x rises east, local y stays north
    matrix[:3, 0] = [math.cos(theta), 0.0, math.sin(theta)]
    matrix[:3, 2] = [-math.sin(theta), 0.0, math.cos(theta)]
    matrix[:3, 3] = list(start)
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.DirectionSense = "NEGATIVE"
    body = ifcopenshell.api.geometry.add_slab_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), depth=D.thickness(type_name),
        direction_sense="NEGATIVE", polyline=[(0.0, 0.0), (slope_length, 0.0), (slope_length, -width), (0.0, -width)])
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbLayer3")
    return element


def _rotation(rx, ry, rz):
    """Blender's XYZ Euler rotation, in degrees, as a 3 x 3 matrix: what you type in Placement."""
    import math
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    x = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return z @ y @ x


def member(model, type_name, container, origin, rotation, length, name="Member", predefined_type="MULLION",
           ifc_class="IfcMember"):
    """A member from its type's profile, centred on its axis (cardinal point 5), `length` along its
    local z from `origin`, turned by `rotation` (X, Y, Z in degrees), as the Member Tool places it.
    Rotation (0, 0, 0) stands it up; (0, 90, 0) lays it east; (0, 90, 90) lays it north."""
    element = _occurrence(model, ifc_class, type_name, container, name, predefined_type=predefined_type)
    matrix = np.eye(4)
    matrix[:3, :3] = _rotation(*rotation)
    matrix[:3, 3] = list(origin)
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.CardinalPoint = 5
    profile = usage.ForProfileSet.MaterialProfiles[0].Profile
    body = ifcopenshell.api.geometry.add_profile_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), profile=profile, depth=length, cardinal_point=5)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbProfile")
    return element


def plate(model, type_name, container, origin, rotation, width, height, name="Plate", predefined_type="CURTAIN_PANEL",
          fall=0.0):
    """A layered plate as the Plate Tool draws it: a `width` x `height` outline from `origin`, its
    layers building up from the outline (POSITIVE), turned by `rotation`. Rotation (90, 0, 0)
    stands it up facing south, its layers to the south of `origin`; (90, 0, 90) faces it west,
    its layers to the east."""
    element = _occurrence(model, "IfcPlate", type_name, container, name, predefined_type=predefined_type)
    matrix = np.eye(4)
    matrix[:3, :3] = _rotation(*rotation)
    matrix[:3, 3] = list(origin)
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.DirectionSense = "POSITIVE"
    body = ifcopenshell.api.geometry.add_slab_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), depth=D.thickness(type_name),
        direction_sense="POSITIVE", polyline=[(0.0, 0.0), (width, -fall), (width, height - fall), (0.0, height)])
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbLayer3")
    return element


def tilted_slab(model, type_name, container, origin, rotation, width, length, name="Slab", predefined_type=None,
                direction_sense="POSITIVE", shift=0.0):
    """A layered slab drawn flat as a `width` x `length` outline from `origin` and turned by
    `rotation` (X, Y, Z in degrees), as a roof plane or a ramp is made from the Slab Tool."""
    spec = D.TYPES_BY_NAME[type_name]
    element = _occurrence(model, "IfcSlab", type_name, container, name,
                          predefined_type=predefined_type or spec.predefined_type)
    matrix = np.eye(4)
    matrix[:3, :3] = _rotation(*rotation)
    matrix[:3, 3] = list(origin)
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.DirectionSense = direction_sense
    body = ifcopenshell.api.geometry.add_slab_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), depth=D.thickness(type_name),
        direction_sense=direction_sense, polyline=[(0.0, 0.0), (width, shift), (width, length + shift), (0.0, length)])
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbLayer3")
    return element


def clip_top(model, element, planes, under=None):
    """Clip `element`'s body above each plane, as Extend Walls To Underside does under a roof.
    Each plane is (point, normal) in world coordinates, the normal pointing up out of the wall.
    `under` is the slab the wall is clipped to, recorded as Bonsai records it."""
    import ifcopenshell.util.placement
    inverse = np.linalg.inv(ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement))
    body = next(r for r in element.Representation.Representations if r.RepresentationIdentifier == "Body")
    item = body.Items[0]
    for point, normal in planes:
        p = (inverse @ np.array([*point, 1.0]))[:3]
        n = inverse[:3, :3] @ np.array(normal, float)
        n = n / np.linalg.norm(n)
        ref = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        x = np.cross(ref, n); x /= np.linalg.norm(x)
        plane = model.createIfcPlane(model.createIfcAxis2Placement3D(
            model.createIfcCartesianPoint([float(v) for v in p]), model.createIfcDirection([float(v) for v in n]),
            model.createIfcDirection([float(v) for v in x])))
        item = model.createIfcBooleanClippingResult("DIFFERENCE", item, model.createIfcHalfSpaceSolid(plane, False))
    body.Items = [item]
    body.RepresentationType = "Clipping"
    if under is not None:
        ifcopenshell.api.geometry.connect_element(model, relating_element=under, related_element=element,
                                                  description="TOP")
    return element


_COMMON = {"IfcWall": "Pset_WallCommon", "IfcSlab": "Pset_SlabCommon", "IfcBeam": "Pset_BeamCommon",
           "IfcColumn": "Pset_ColumnCommon", "IfcMember": "Pset_MemberCommon", "IfcWindow": "Pset_WindowCommon",
           "IfcDoor": "Pset_DoorCommon", "IfcRoof": "Pset_RoofCommon", "IfcPlate": "Pset_PlateCommon",
           "IfcStair": "Pset_StairCommon", "IfcRailing": "Pset_RailingCommon", "IfcCovering": "Pset_CoveringCommon",
           "IfcStairFlight": "Pset_StairFlightCommon", "IfcTransportElement": "Pset_TransportElementCommon",
           "IfcFurniture": "Pset_FurnitureTypeCommon"}


def status(model, elements, value):
    """Record each element's phase in its common property set's Status: NEW, EXISTING, DEMOLISH
    or TEMPORARY (Chapter 46)."""
    import ifcopenshell.util.element
    for element in elements:
        name = next((n for c, n in _COMMON.items() if element.is_a(c)), None)
        if name is None:
            continue
        pset = ifcopenshell.util.element.get_pset(element, name)
        pset = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=element, name=name)
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Status": [value]})


def beam(model, type_name, container, start, end, z, name="Beam"):
    """A beam from `start` to `end` (plan) with its top at `z`, as Bonsai's Beam Tool places a
    downstand beam (cardinal point 8, top centre)."""
    start, end = np.array(start, float), np.array(end, float)
    length = float(np.linalg.norm(end - start))
    element = _occurrence(model, "IfcBeam", type_name, container, name, predefined_type="BEAM")
    direction = (end - start) / length
    matrix = np.eye(4)                    # extrusion (local z) along the beam, local y up
    matrix[:3, 2] = [direction[0], direction[1], 0.0]
    matrix[:3, 1] = [0.0, 0.0, 1.0]
    matrix[:3, 0] = np.cross(matrix[:3, 1], matrix[:3, 2])
    matrix[:3, 3] = [start[0], start[1], z]
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.CardinalPoint = 8
    profile = usage.ForProfileSet.MaterialProfiles[0].Profile
    body = ifcopenshell.api.geometry.add_profile_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), profile=profile, depth=length, cardinal_point=8)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbProfile")
    return element


def column(model, type_name, container, x, y, height, name="Column"):
    """A column with its profile centred on (x, y), from the container's level up `height`."""
    element = _occurrence(model, "IfcColumn", type_name, container, name, predefined_type="COLUMN")
    place(model, element, x, y, container.Elevation)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.CardinalPoint = 5
    profile = usage.ForProfileSet.MaterialProfiles[0].Profile
    body = ifcopenshell.api.geometry.add_profile_representation(
        model, context=context(model, "Body", "MODEL_VIEW"), profile=profile, depth=height, cardinal_point=5)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbProfile")
    return element


# ---------------------------------------------------------------- openings and stairs

def void(model, host, outline, bottom, top, name="Opening"):
    """Cut an opening through `host` with a plan `outline` (absolute plan coordinates, metres)
    from `bottom` to `top`, as Bonsai's Add Void does: an IfcOpeningElement voiding the host."""
    import ifcopenshell.api.feature
    opening = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name=name,
                                                  predefined_type="OPENING")
    place(model, opening, 0.0, 0.0, bottom)
    body = extrusion(model, outline, top - bottom)
    ifcopenshell.api.geometry.assign_representation(model, product=opening, representation=body)
    ifcopenshell.api.feature.add_feature(model, feature=opening, element=host)
    return opening


def extrusion(model, outline, height, direction=(0.0, 0.0, 1.0), position=None):
    """A Body representation: a closed plan outline extruded `height` along `direction`."""
    points = model.createIfcCartesianPointList2D([[float(x), float(y)] for x, y in outline])
    curve = model.createIfcIndexedPolyCurve(points, [model.createIfcLineIndex(list(range(1, len(outline) + 1)) + [1])], False)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, curve)
    position = position or model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
    solid = model.createIfcExtrudedAreaSolid(profile, position, model.createIfcDirection(direction), float(height))
    return model.createIfcShapeRepresentation(context(model, "Body", "MODEL_VIEW"), "Body", "SweptSolid", [solid])


def flight(model, container, name, x, y, direction, width, risers, riser, going, slab=0.25, z=None):
    """A straight concrete IfcStairFlight as Bonsai 0.9's Stair Flight Tool makes it, starting at
    (x, y) and climbing along `direction` (+1 north, -1 south): `risers` steps of `riser` height and
    `going` depth, so `risers - 1` treads. (x, y) is the flight's left edge at its foot, and it
    extends `width` to the right of the direction it climbs.

    Bonsai's flight (Chapter 49) has its origin at the right-hand corner of its foot, climbs along
    its local X and extends its width along local Y, to the left. Its profile starts `slab` below
    the floor, ends with one more going level with the floor or landing it arrives at, and has a
    nib under that last going; the underside runs parallel to the pitch. The same parameters are
    stored in BBIM_Stair, so Bonsai treats the flight as its own parametric stair and rebuilds the
    same shape when it's edited."""
    import json
    element = ifcopenshell.api.root.create_entity(model, ifc_class="IfcStairFlight", name=name,
                                                  predefined_type="STRAIGHT")
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
    z = container.Elevation if z is None else z
    treads = risers - 1
    height = risers * riser
    if isinstance(direction, tuple):
        dx, dy = direction
    else:
        dx, dy = (0.0, 1.0) if direction > 0 else (0.0, -1.0)
    # Bonsai's origin is on the right-hand edge of the climb: east going north, north going west.
    place(model, element, x + width * dy, y - width * dx, z, (dx, dy))
    # The steps, ending with one going level with the floor or landing the flight arrives at.
    profile = [(0.0, 0.0)]
    for i in range(risers):
        profile += [(i * going, (i + 1) * riser), ((i + 1) * going, (i + 1) * riser)]
    # The underside: parallel to the pitch, `slab` below the line through the nosings.
    pitch = riser / going
    length = (riser * riser + going * going) ** 0.5
    sx, sz = going + riser / length * slab, riser - going / length * slab
    b = sz - pitch * sx
    end = risers * going
    profile += [(end, height - slab), ((height - slab - b) / pitch, height - slab)]   # the top nib
    if b > -slab:
        profile.append((0.0, b))
    else:                                                                         # the bottom nib
        profile += [((-slab - b) / pitch, -slab), (0.0, -slab)]
    # The stepped outline lies in the local x-z plane and is extruded across the width (local +y).
    position = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)),
                                               model.createIfcDirection((0.0, -1.0, 0.0)),
                                               model.createIfcDirection((1.0, 0.0, 0.0)))
    body = extrusion(model, profile, width, direction=(0.0, 0.0, -1.0), position=position)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    element.NumberOfRisers, element.NumberOfTreads = risers, treads
    element.RiserHeight, element.TreadLength = riser, going
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name="Pset_StairFlightCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
        "NumberOfRiser": risers, "NumberOfTreads": treads, "RiserHeight": riser, "TreadLength": going})
    data = {"stair_type": "CONCRETE", "width": width, "height": height, "number_of_treads": treads,
            "tread_run": going, "nosing_length": 0.0, "nosing_depth": 0.0, "base_slab_depth": slab,
            "top_slab_depth": slab, "has_top_nib": True, "tread_depth": 0.25,
            "custom_first_last_tread_run": [None, None], "custom_tread_lock": True}
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name="BBIM_Stair")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Data": json.dumps(data)})
    return element
