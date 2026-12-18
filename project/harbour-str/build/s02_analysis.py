"""STR, step 2: the structure as Chapter 74 develops it (BRIEF.md § 4).

- The existing gallery beams bear 200 mm into the warehouse's brick walls, in pockets cut into
  the walls, so the beam and the wall no longer claim the same volume.
- A steel cap plate and four bolts connect the new gallery-edge column to the beam above it.
- The transfer structure under Building A's double shop gets an analysis model, generated from
  the physical members: curve members on their axes, nodes where they meet, fixed bases, and a
  dead load case with the columns above as point loads.
- Transfer beam A 3-5 is reinforced: bottom and top bars and links.

The loads are round teaching figures, not the engineer's design (Chapter 74).

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.group
import ifcopenshell.api.material
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.structural
import ifcopenshell.api.unit
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.representation

CHECKPOINT = "STR-02-analysis"

BEARING = 0.20          # how far each gallery beam runs into the wall
CLEARANCE = 0.01        # pocket clearance round the beam, each side
LOAD_ABOVE = -1_200_000  # N: each column standing on a transfer beam (teaching figure)


def named(model, ifc_class, name):
    return next(e for e in model.by_type(ifc_class) if e.Name == name)


def world_box(element):
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    verts = np.array(ifcopenshell.geom.create_shape(settings, element).geometry.verts).reshape(-1, 3)
    return verts.min(axis=0), verts.max(axis=0)


def body(model):
    return ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")


def box_representation(model, lo, hi):
    """A box from world corner lo to hi, for an element placed at the world origin."""
    profile = model.createIfcRectangleProfileDef("AREA", None, model.createIfcAxis2Placement2D(
        model.createIfcCartesianPoint(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2))), hi[0] - lo[0], hi[1] - lo[1])
    solid = model.createIfcExtrudedAreaSolid(profile, model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint((0.0, 0.0, float(lo[2])))), model.createIfcDirection((0.0, 0.0, 1.0)),
        float(hi[2] - lo[2]))
    return model.createIfcShapeRepresentation(body(model), "Body", "SweptSolid", [solid])


def place_at_origin(model, element):
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=np.eye(4), is_si=True)


# --- Bearings: beams into the walls, pockets cut for them ------------------------------------

def bearings(model):
    walls = [named(model, "IfcWall", f"Warehouse wall {side} ground floor") for side in ("south", "north")]
    for n in (1, 2, 3):
        beam = named(model, "IfcBeam", f"Warehouse beam {n}")
        placement = beam.ObjectPlacement.RelativePlacement
        x, y, z = placement.Location.Coordinates
        placement.Location.Coordinates = (x, y - BEARING, z)
        solid = beam.Representation.Representations[0].Items[0]
        solid.Depth = solid.Depth + 2 * BEARING
        lo, hi = world_box(beam)
        for wall, (y0, y1) in zip(walls, ((lo[1], lo[1] + BEARING), (hi[1] - BEARING, hi[1]))):
            pocket = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement",
                                                         name=f"Pocket for warehouse beam {n}")
            place_at_origin(model, pocket)
            ifcopenshell.api.geometry.assign_representation(model, product=pocket, representation=box_representation(
                model, (lo[0] - CLEARANCE, y0 - (CLEARANCE if y0 == lo[1] else 0), lo[2] - CLEARANCE),
                (hi[0] + CLEARANCE, y1 + (CLEARANCE if y1 == hi[1] else 0), hi[2] + CLEARANCE)))
            ifcopenshell.api.feature.add_feature(model, feature=pocket, element=wall)


# --- A steel connection: cap plate and bolts ----------------------------------------------------

def cap_plate(model):
    column = named(model, "IfcColumn", "Market hall column, gallery edge")
    beam = named(model, "IfcBeam", "Warehouse beam 3")
    thickness = 0.015
    column.Representation.Representations[0].Items[0].Depth -= thickness   # the plate sits on the column
    lo, hi = world_box(column)
    cx, cy, top = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]
    container = ifcopenshell.util.element.get_container(column)
    steel = next(m for m in model.by_type("IfcMaterial") if m.Name == "Steel")

    plate = ifcopenshell.api.root.create_entity(model, ifc_class="IfcPlate", name="Cap plate, gallery edge column",
                                                predefined_type="SHEET")
    ifcopenshell.api.spatial.assign_container(model, products=[plate], relating_structure=container)
    place_at_origin(model, plate)
    ifcopenshell.api.geometry.assign_representation(model, product=plate, representation=box_representation(
        model, (cx - 0.125, cy - 0.125, top), (cx + 0.125, cy + 0.125, top + thickness)))
    ifcopenshell.api.material.assign_material(model, products=[plate], material=steel)

    bolts = []
    for dx in (-0.05, 0.05):
        for dy in (-0.09, 0.09):
            bolt = ifcopenshell.api.root.create_entity(model, ifc_class="IfcMechanicalFastener",
                                                       name="Bolt M16 x 60", predefined_type="BOLT")
            bolt.NominalDiameter, bolt.NominalLength = 0.016, 0.06
            ifcopenshell.api.spatial.assign_container(model, products=[bolt], relating_structure=container)
            place_at_origin(model, bolt)
            axis = model.createIfcPolyline([model.createIfcCartesianPoint((cx + dx, cy + dy, top - 0.02)),
                                            model.createIfcCartesianPoint((cx + dx, cy + dy, top + 0.04))])
            rep = model.createIfcShapeRepresentation(body(model), "Body", "AdvancedSweptSolid",
                                                     [model.createIfcSweptDiskSolid(axis, 0.008, None, None, None)])
            ifcopenshell.api.geometry.assign_representation(model, product=bolt, representation=rep)
            ifcopenshell.api.material.assign_material(model, products=[bolt], material=steel)
            bolts.append(bolt)

    model.createIfcRelConnectsWithRealizingElements(
        ifcopenshell.guid.new(), None, "Cap plate connection", None, None, column, beam, [plate] + bolts,
        "BOLTED_CAP_PLATE")


# --- The analysis model, generated from the physical members ------------------------------------

def physical_axis(element):
    """The member's analysis line: a column's centre line; a beam's centroid line along its length."""
    lo, hi = world_box(element)
    centre = (lo + hi) / 2
    if element.is_a("IfcColumn"):
        return np.array([centre[0], centre[1], lo[2]]), np.array([centre[0], centre[1], hi[2]])
    along = int(np.argmax(hi[:2] - lo[:2]))
    start, end = centre.copy(), centre.copy()
    start[along], end[along] = lo[along], hi[along]
    return start, end


def snap(axes, tolerance=0.5):
    """Beam ends move onto the column lines they meet; column ends onto the beams they meet."""
    columns = [e for e in axes if e.is_a("IfcColumn")]
    beams = [e for e in axes if e.is_a("IfcBeam")]
    for beam in beams:
        for i in (0, 1):
            point = axes[beam][i]
            for column in columns:
                c = axes[column][0]
                if np.hypot(*(point[:2] - c[:2])) < tolerance:
                    point[:2] = c[:2]
    for column in columns:
        for i in (0, 1):
            point = axes[column][i]
            for beam in beams:
                a, b = axes[beam]
                inside = all(min(a[k], b[k]) - 1e-6 <= point[k] <= max(a[k], b[k]) + 1e-6 for k in (0, 1))
                if inside and abs(point[2] - a[2]) < 1.0:
                    point[2] = a[2]
    return axes


def analysis_model(model):
    ifcopenshell.api.unit.assign_unit(model, units=[ifcopenshell.api.unit.add_si_unit(model, unit_type="FORCEUNIT")])
    parent = ifcopenshell.util.representation.get_context(model, "Model")
    graph = ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Reference",
                                                 target_view="GRAPH_VIEW", parent=parent)
    sam = ifcopenshell.api.structural.add_structural_analysis_model(model)
    ifcopenshell.api.structural.edit_structural_analysis_model(model, structural_analysis_model=sam, attributes={
        "Name": "Building A transfer structure", "PredefinedType": "LOADING_3D"})

    physical = [named(model, "IfcBeam", f"Transfer beam {g} 3-5") for g in "AB"]
    physical += [named(model, "IfcColumn", f"Ground floor column {n}/{g}") for n in (3, 5) for g in "AB"]
    physical += [named(model, "IfcColumn", f"Level 1 column 4/{g}") for g in "AB"]
    axes = snap({e: physical_axis(e) for e in physical})

    nodes = {}

    def node(point):
        key = tuple(np.round(point, 3))
        if key not in nodes:
            n = ifcopenshell.api.root.create_entity(model, ifc_class="IfcStructuralPointConnection",
                                                    name=f"N {key[0]:.1f}/{key[1]:.1f}/{key[2]:.2f}")
            place_at_origin(model, n)
            vertex = model.createIfcVertexPoint(model.createIfcCartesianPoint(tuple(map(float, key))))
            n.Representation = model.createIfcProductDefinitionShape(None, None, [
                model.createIfcTopologyRepresentation(graph, "Reference", "Vertex", [vertex])])
            nodes[key] = n
        return nodes[key]

    members = []
    for element, (start, end) in axes.items():
        member = ifcopenshell.api.root.create_entity(model, ifc_class="IfcStructuralCurveMember",
                                                     name=f"M {element.Name}", predefined_type="RIGID_JOINED_MEMBER")
        place_at_origin(model, member)
        a, b = node(start), node(end)
        edge = model.createIfcEdge(a.Representation.Representations[0].Items[0],
                                   b.Representation.Representations[0].Items[0])
        member.Representation = model.createIfcProductDefinitionShape(None, None, [
            model.createIfcTopologyRepresentation(graph, "Reference", "Edge", [edge])])
        member.Axis = model.createIfcDirection((1.0, 0.0, 0.0) if element.is_a("IfcColumn") else (0.0, 0.0, 1.0))
        for n in (a, b):
            ifcopenshell.api.structural.add_structural_member_connection(
                model, relating_structural_member=member, related_structural_connection=n)
        ifcopenshell.api.structural.assign_product(model, relating_product=element, related_object=member)
        members.append(member)

    # Members that cross another member's node part-way along are split at it for the
    # analysis software; here, the columns above meet the transfer beams mid-span.
    for member, element in zip(members, axes):
        if not element.is_a("IfcBeam"):
            continue
        a, b = axes[element]
        for key, n in nodes.items():
            p = np.array(key)
            if (abs(p[2] - a[2]) < 1e-6 and min(a[0], b[0]) < p[0] < max(a[0], b[0])
                    and abs(p[1] - a[1]) < 1e-6):
                ifcopenshell.api.structural.add_structural_member_connection(
                    model, relating_structural_member=member, related_structural_connection=n)

    ifcopenshell.api.structural.assign_structural_analysis_model(
        model, products=members + list(nodes.values()), structural_analysis_model=sam)

    rigid = {"type": "IfcBoolean", "value": True}
    fixed = {f"{kind}Stiffness{a}": rigid for kind in ("Translational", "Rotational") for a in "XYZ"}
    for key, n in nodes.items():
        if key[2] == 0.0:
            condition = ifcopenshell.api.structural.add_structural_boundary_condition(model, name="Fixed", connection=n)
            ifcopenshell.api.structural.edit_structural_boundary_condition(model, condition=condition, attributes=fixed)

    case = ifcopenshell.api.structural.add_structural_load_case(
        model, name="G - Dead load", action_type="PERMANENT_G", action_source="DEAD_LOAD_G")
    group = ifcopenshell.api.structural.add_structural_load_group(
        model, name="G - Columns above", action_type="PERMANENT_G", action_source="DEAD_LOAD_G")
    ifcopenshell.api.group.assign_group(model, products=[group], group=case)
    load = ifcopenshell.api.structural.add_structural_load(model, name="Column above, 1200 kN",
                                                           ifc_class="IfcStructuralLoadSingleForce")
    ifcopenshell.api.structural.edit_structural_load(model, structural_load=load, attributes={"ForceZ": LOAD_ABOVE})
    tops = [nodes[k] for k in nodes if k[2] == max(k[2] for k in nodes)]
    for n in tops:
        activity = ifcopenshell.api.structural.add_structural_activity(
            model, applied_load=load, structural_member=n, ifc_class="IfcStructuralPointAction")
        ifcopenshell.api.group.assign_group(model, products=[activity], group=group)
    sam.LoadedBy = [case]
    return sam


# --- Reinforcement ----------------------------------------------------------------------------

def bar(model, host, name, points, diameter, predefined_type, steel):
    rebar = ifcopenshell.api.root.create_entity(model, ifc_class="IfcReinforcingBar", name=name,
                                                predefined_type=predefined_type)
    rebar.NominalDiameter = diameter
    rebar.CrossSectionArea = np.pi * diameter ** 2 / 4
    rebar.BarLength = float(sum(np.linalg.norm(np.subtract(b, a)) for a, b in zip(points, points[1:])))
    rebar.BarSurface = "TEXTURED"
    place_at_origin(model, rebar)
    curve = model.createIfcPolyline([model.createIfcCartesianPoint(tuple(map(float, p))) for p in points])
    rep = model.createIfcShapeRepresentation(body(model), "Body", "AdvancedSweptSolid",
                                             [model.createIfcSweptDiskSolid(curve, diameter / 2, None, None, None)])
    ifcopenshell.api.geometry.assign_representation(model, product=rebar, representation=rep)
    ifcopenshell.api.material.assign_material(model, products=[rebar], material=steel)
    return rebar


def reinforcement(model):
    beam = named(model, "IfcBeam", "Transfer beam A 3-5")
    (x0, y0, z0), (x1, y1, z1) = world_box(beam)
    steel = ifcopenshell.api.material.add_material(model, name="B500B", category="steel")
    cover, link = 0.040, 0.010
    bars = []
    # Links: closed rectangles every 200 mm
    ly0, ly1 = y0 + cover + link / 2, y1 - cover - link / 2
    lz0, lz1 = z0 + cover + link / 2, z1 - cover - link / 2
    for i, x in enumerate(np.arange(x0 + 0.10, x1 - 0.05, 0.20)):
        loop = [(x, ly0, lz0), (x, ly1, lz0), (x, ly1, lz1), (x, ly0, lz1), (x, ly0, lz0)]
        bars.append(bar(model, beam, f"Link {i + 1:02d} d10", loop, link, "LIGATURE", steel))
    # Bottom bars, 6 d25; top bars, 3 d16, inside the links
    for count, d, z, label in ((6, 0.025, lz0 + link / 2 + 0.0125, "Bottom"), (3, 0.016, lz1 - link / 2 - 0.008, "Top")):
        ys = np.linspace(ly0 + link / 2 + d / 2, ly1 - link / 2 - d / 2, count)
        for i, y in enumerate(ys):
            bars.append(bar(model, beam, f"{label} bar {i + 1} d{int(d * 1000)}",
                            [(x0 + cover, y, z), (x1 - cover, y, z)], d, "MAIN", steel))
    ifcopenshell.api.aggregate.assign_object(model, products=bars, relating_object=beam)
    return bars


def build(model):
    bearings(model)
    cap_plate(model)
    analysis_model(model)
    reinforcement(model)
    return model
