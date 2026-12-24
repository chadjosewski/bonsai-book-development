"""ARC, step 6: Building A's windows and doors (BRIEF.md § 5).

The punched windows and the ground floor's service doors in the EW-385 walls, two per 8 m bay
and aligned on every floor; the entrances in the ground floor curtain wall, each a door in place
of one module's glass; and a door from the corridor into each core's lift lobby on every storey
the core serves.

Each type gets its Profile, Body and Plan representations from ifcopenshell.api.geometry's
add_window_representation / add_door_representation and its parameters as JSON in BBIM_Window /
BBIM_Door, as Bonsai's window and door tools leave them, so the types can be edited in Bonsai.
Each opening is the type's elevation profile extruded through the wall, one shared map per type.
Chapter 46 (windows and doors at scale) works through it.

Licence: GPL-3.0-or-later.
"""
import json

import numpy as np

import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.representation
import ifcopenshell.util.shape_builder

import definitions as D
import kit
import s05_envelope as envelope

CHECKPOINT = "ARC-06-openings"

# Bonsai's window and door parameters, per type. Frames in the ETICS walls sit WINDOW_SETBACK
# behind the outer face, in front of the concrete; the core doors' linings fill the 250 mm wall;
# the curtain wall doors' frames are as deep as its mullions' glazing pocket.
_ETICS = {"lining_depth": 0.07, "lining_thickness": 0.06, "lining_offset": D.WINDOW_SETBACK,
          "lining_to_panel_offset_x": 0.025, "lining_to_panel_offset_y": 0.025}
WINDOWS = {
    name: ("SINGLE_PANEL", dict(_ETICS, mullion_thickness=0.06, first_mullion_offset=0.3),
           {"frame_depth": [0.06], "frame_thickness": [0.06]})
    for name in ("W-135-200", "W-135-240", "W-135-120")}
_DOOR = {"transom_thickness": 0.0, "casing_thickness": 0.0, "casing_depth": 0.0,
         "threshold_thickness": 0.0, "threshold_depth": 0.0, "threshold_offset": 0.0}
DOORS = {
    "D-135-230": ("DOUBLE_DOOR_SINGLE_SWING", dict(_ETICS, **_DOOR),
                  {"panel_depth": 0.05, "panel_width_ratio": 1.0}, True),
    "D-129-230": ("DOUBLE_DOOR_SINGLE_SWING",
                  dict(_DOOR, lining_depth=D.MULLION[1] / 2, lining_thickness=0.04, lining_offset=0.0,
                       lining_to_panel_offset_x=0.025, lining_to_panel_offset_y=0.025),
                  {"panel_depth": 0.05, "panel_width_ratio": 1.0}, True),
    "D-100-210": ("SINGLE_SWING_LEFT",
                  dict(_DOOR, lining_depth=D.CORE_WALL, lining_thickness=0.05, lining_offset=0.0,
                       lining_to_panel_offset_x=0.025, lining_to_panel_offset_y=0.025,
                       casing_thickness=0.075, casing_depth=0.005),
                  {"panel_depth": 0.05, "panel_width_ratio": 1.0}, False),
}


def build(model):
    import glazed_doors                              # it imports this module

    # The balcony door's type, added with the openings: the project template doesn't have it.
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for spec in D.TYPES:
        if spec.step == 6:
            kit.make_type(model, spec, made)
    types = {name: _window_type(model, name, *spec) for name, spec in WINDOWS.items()}
    types |= {name: _door_type(model, name, *spec) for name, spec in DOORS.items()}
    types[D.BALCONY_DOOR] = glazed_doors.balcony_type(model)
    maps = {}

    # Punched windows and service doors in the ETICS walls.
    x1, y1 = D.FOOTPRINT_A
    centre_point = {"north": lambda c: (c, y1), "south": lambda c: (c, 0.0),
                    "east": lambda c: (x1, c), "west": lambda c: (0.0, c)}
    for storey in D.WINDOWS_BY_FLOOR:
        container = kit.storey(model, storey)
        counts = {}
        for side, type_name, c in D.window_positions(storey):
            wall = kit.by_name(model, "IfcWall", f"{storey} external wall {side}")
            door = D.TYPES_BY_NAME[type_name].ifc_class == "IfcDoorType"
            kind = ("balcony door" if type_name == D.BALCONY_DOOR else "service door") if door else "window"
            counts[(kind, side)] = counts.get((kind, side), 0) + 1
            _fill(model, container, wall, types[type_name], maps, centre_point[side](c),
                  f"{storey} {kind} {side} {counts[(kind, side)]}")

    # A door from the corridor into each core's lift lobby, on every storey the core serves.
    names = [s.name for s in D.STOREYS_A]
    lobby = (D.GRID_X["3"] - D.GRID_X["2"]) - 3 * D.CORE_WALL - D.STAIR_WIDTH - D.LIFT_SHAFT
    lobby_centre = D.CORE_WALL + D.STAIR_WIDTH + lobby / 2          # from the core's west grid line
    for core, (first, _) in D.CORE_BAYS.items():
        short = core.split()[0]
        for spec in D.STOREYS_A[:names.index(D.CORE_TOPS[core]) + 1]:
            container = kit.storey(model, spec.name)
            wall = _contained(model, container, "IfcWall", f"{short} core wall south")
            door = _fill(model, container, wall, types["D-100-210"], maps,
                         (D.GRID_X[first] + lobby_centre, D.GRID_Y["C"]), f"{short} core door {spec.name}")
            if spec.height is None:                     # the east core's door onto the roof
                pset = ifcopenshell.api.pset.add_pset(model, product=door, name="Pset_DoorCommon")
                ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": True})

    _entrances(model, types["D-129-230"])
    return model


# ---------------------------------------------------------------- filled openings

def _fill(model, container, wall, element_type, maps, centre, name):
    """An opening in `wall` centred on the plan point `centre`, at the type's sill, filled with an
    occurrence of `element_type`, as Bonsai's window and door tools place one."""
    spec = D.TYPES_BY_NAME[element_type.Name]
    filling = _filling(model, container, element_type, name)
    matrix = ifcopenshell.util.placement.get_local_placement(wall.ObjectPlacement)
    start, along = matrix[:2, 3], matrix[:2, 0]
    offset = float(np.dot(np.array(centre) - start, along)) - spec.size[0] / 2
    opening = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name=f"{name} opening",
                                                  predefined_type="OPENING")
    opening.ObjectPlacement = model.createIfcLocalPlacement(wall.ObjectPlacement, _axis(model, (offset, 0.0, spec.sill)))
    if element_type.Name not in maps:
        maps[element_type.Name] = _opening_map(model, element_type)
    _map_onto(model, opening, maps[element_type.Name])
    filling.ObjectPlacement = model.createIfcLocalPlacement(opening.ObjectPlacement, _axis(model, (0.0, 0.0, 0.0)))
    ifcopenshell.api.feature.add_feature(model, feature=opening, element=wall)
    ifcopenshell.api.feature.add_filling(model, opening=opening, element=filling)
    _move_aspects(model, element_type, filling)
    return filling


def _filling(model, container, element_type, name):
    """Create a typed occurrence for either a new opening or a retained one.

    The type schedule also describes custom parts, which have no BBIM_Window parameters.
    """
    spec = D.TYPES_BY_NAME[element_type.Name]
    door = element_type.is_a("IfcDoorType")
    ifc_class = "IfcDoor" if door else "IfcWindow"
    filling = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name,
                                                  predefined_type="DOOR" if door else "WINDOW")
    ifcopenshell.api.spatial.assign_container(model, products=[filling], relating_structure=container)
    ifcopenshell.api.type.assign_type(model, related_objects=[filling], relating_type=element_type)
    width, height = spec.size
    attributes = {"OverallHeight": height, "OverallWidth": width}
    if door:
        attributes["OperationType"] = element_type.OperationType
    else:
        attributes["PartitioningType"] = element_type.PartitioningType
    ifcopenshell.api.attribute.edit_attributes(model, product=filling, attributes=attributes)
    return filling


def _entrances(model, element_type):
    """Each unit's entrance: the glass of one curtain wall module (two for the double shop) gives
    way to a door with a transom and glass above, and the bottom transom stops at the doors so the
    entrance is level."""
    spec = D.STOREYS_A[1]
    container = kit.storey(model, spec.name)
    curtain_wall = kit.by_name(model, "IfcCurtainWall", f"{spec.name} curtain wall south")
    half, w, t = D.CURTAIN_WALL_DEPTH / 2, D.MULLION[0] / 2, D.MULLION[0]
    start, direction = (half, half), (1.0, 0.0)
    end = D.curtain_wall_panels(D.FOOTPRINT_A[0])[0]
    width, height = D.TYPES_BY_NAME[element_type.Name].size
    parts, spans = [], []
    for unit, modules in D.entrance_panels().items():
        for n, k in enumerate(modules, start=1):
            a = end + k * D.CURTAIN_WALL_MODULE + w                     # the mullions' faces, in plan
            b = a + D.CURTAIN_WALL_MODULE - 2 * w
            assert abs((b - a) - width) < 1e-9, f"{element_type.Name} doesn't fit a module"
            glass = kit.by_name(model, "IfcPlate", f"{spec.name} glass south {k + 2}")
            x = ifcopenshell.util.placement.get_local_placement(glass.ObjectPlacement)[0, 3]
            assert abs(x - a) < 1e-6, f"module {k}'s glass starts at {x:.3f}, not {a:.3f}"
            outline = glass.Representation.Representations[0].Items[0].SweptArea.OuterCurve.Points.CoordList
            top = t + max(point[1] for point in outline)
            ifcopenshell.api.root.remove_product(model, product=glass)

            label = unit if len(modules) == 1 else f"{unit} {n}"
            door = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDoor", name=f"{label} entrance",
                                                       predefined_type="DOOR")
            ifcopenshell.api.type.assign_type(model, related_objects=[door], relating_type=element_type)
            data = json.loads(ifcopenshell.util.element.get_pset(element_type, "BBIM_Door", "Data"))
            ifcopenshell.api.attribute.edit_attributes(model, product=door, attributes={
                "OverallHeight": height, "OverallWidth": width, "OperationType": data["door_type"]})
            # The frame centred on the glass line.
            kit.place(model, door, a, half - DOORS[element_type.Name][1]["lining_depth"] / 2, spec.elevation)
            _move_aspects(model, element_type, door)
            parts.append(door)
            parts.append(envelope._transom(model, container, spec, start, direction, a - half, b - half, height,
                                           f"{label} entrance head"))
            parts.append(envelope._plate(model, container, spec, start, direction, a - half, b - half,
                                         height + t, top, f"{label} entrance fanlight"))
            spans.append((a - half, b - half))

    # The bottom transom, in lengths between the doors.
    bottom = kit.by_name(model, "IfcMember", f"{spec.name} transom south bottom")
    a = ifcopenshell.util.placement.get_local_placement(bottom.ObjectPlacement)[0, 3] - half
    b = a + bottom.Representation.Representations[0].Items[0].Depth
    ifcopenshell.api.root.remove_product(model, product=bottom)
    edges = [a] + [x for span in sorted(spans) for x in span] + [b]
    for i, (p, q) in enumerate(zip(edges[::2], edges[1::2]), start=1):
        parts.append(envelope._transom(model, container, spec, start, direction, p, q, 0.0, f"south bottom {i}"))
    ifcopenshell.api.aggregate.assign_object(model, products=parts, relating_object=curtain_wall)


def _contained(model, container, ifc_class, name):
    found = [e for rel in container.ContainsElements for e in rel.RelatedElements
             if e.is_a(ifc_class) and e.Name == name]
    if len(found) != 1:
        raise LookupError(f"{len(found)} {ifc_class} named {name!r} in {container.Name}")
    return found[0]


# ---------------------------------------------------------------- types

# Bonsai's window and door tools name the parts of the Body shape (Lining, Framing, Glazing...)
# with shape aspects. Bonsai makes a type from the first element you place, so the aspects belong
# to that first element's shape: they are held here until the type's first occurrence exists.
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
    if filling.Representation is None:
        filling.Representation = model.createIfcProductDefinitionShape(None, None, [])
    for aspect in holder.HasShapeAspects:
        aspect.PartOfProductDefinitionShape = filling.Representation
    model.remove(holder)


def _window_type(model, name, partitioning, lining, panels):
    element_type = kit.element_type(model, name)
    width, height = D.TYPES_BY_NAME[name].size
    element_type.PredefinedType = "WINDOW"
    element_type.PartitioningType = partitioning
    camel_lining = {_camel(k): v for k, v in lining.items()}
    count = len(panels["frame_depth"])
    camel_panels = [{"FrameDepth": panels["frame_depth"][i], "FrameThickness": panels["frame_thickness"][i]}
                    for i in range(count)]
    for context in _contexts(model):
        representation = ifcopenshell.api.geometry.add_window_representation(
            model, context=context, overall_height=height, overall_width=width, partition_type=partitioning,
            lining_properties=camel_lining, panel_properties=camel_panels,
            part_of_product=_aspects_holder(model, element_type, context))
        ifcopenshell.api.geometry.assign_representation(model, product=element_type, representation=representation)
    _bbim(model, element_type, "BBIM_Window", {
        "window_type": partitioning, "overall_height": height, "overall_width": width,
        "lining_properties": lining, "panel_properties": panels})
    _common(model, element_type, "Pset_WindowCommon", True)
    return element_type


def _door_type(model, name, operation, lining, panel, external):
    element_type = kit.element_type(model, name)
    width, height = D.TYPES_BY_NAME[name].size
    element_type.PredefinedType = "DOOR"
    element_type.OperationType = operation
    camel_lining = {_camel(k): v for k, v in lining.items()}
    camel_panel = {"PanelDepth": panel["panel_depth"], "PanelWidth": panel["panel_width_ratio"]}
    for context in _contexts(model):
        representation = ifcopenshell.api.geometry.add_door_representation(
            model, context=context, overall_height=height, overall_width=width, operation_type=operation,
            lining_properties=camel_lining, panel_properties=camel_panel,
            part_of_product=_aspects_holder(model, element_type, context))
        if representation:
            ifcopenshell.api.geometry.assign_representation(model, product=element_type, representation=representation)
    _bbim(model, element_type, "BBIM_Door", {
        "door_type": operation, "overall_height": height, "overall_width": width,
        "lining_properties": lining, "panel_properties": panel})
    _common(model, element_type, "Pset_DoorCommon", external)
    return element_type


def _common(model, element_type, name, external, glazing=None):
    pset = ifcopenshell.api.pset.add_pset(model, product=element_type, name=name)
    properties = {"IsExternal": external}
    if glazing:
        properties["GlazingAreaFraction"] = glazing
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties=properties)


def _contexts(model):
    """Profile first, then Body, then Plan, the order Bonsai uses."""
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
    curve_2d = model.createIfcIndexedPolyCurve(
        Points=points, Segments=[builder.deep_copy(s) for s in curve_3d.Segments] if curve_3d.Segments else None)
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
