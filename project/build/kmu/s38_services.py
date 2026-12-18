"""Chapter 38: services. A supply-air duct run on Level 1 under the ceiling: a 400 × 200 duct
type, a 13 m run east and a 6 m run south drawn with the Duct Tool, the mitre between them
replaced by a bend, the three parts put in the system SA-01 Supply air, and the flow direction set
from the first run's outlet onwards. Written as Bonsai's duct tools write it: profile-swept
segments with an axis, a bend type whose shape comes from the same generator Bonsai uses
(ShapeBuilder.mep_bend_shape), and ports at every end.

v2 corrects two v1 defects: v1's bend was mirrored, so its inlet port sat 0.8 m from the
first run's outlet (ports #8376 and #8484 in v1); and the ducts kept Quick Create's placeholder
material, Render, where the chapter now has them changed to galvanised steel."""
import json
import math

import numpy as np

import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.type
import ifcopenshell.util.placement
import ifcopenshell.util.representation
import ifcopenshell.util.shape_builder

CHECKPOINT = "38-services"

HEIGHT = 6.8                      # duct centre: 2.8 m above Level 1 (4.0 m)
RUNS = [                          # start, direction, length, as drawn: 13 m east less the bend, 6 m south less the bend
    ((2.0, 9.0, HEIGHT), (1, 0, 0), 12.5),
    ((15.0, 8.5, HEIGHT), (0, -1, 0), 5.5),
]
BEND = {"start_length": 0.10000000149011612, "end_length": 0.10000000149011612, "radius": 0.20000000298023224,
        "angle": 89.99999066533266, "lateral_axis": 0, "lateral_sign": -1.0, "z_axis_sign": -1,
        "main_profile_dimension": 0.2}   # Bonsai's stored bend data (single precision from Blender)
# The bend type's two ports, in the type's own coordinates, as Bonsai places them.
BEND_PORTS = [(0.0, 0.0, 0.0), (-0.5, 0.0, -0.5)]
DUCT_MATERIAL = ("Galvanised steel", "steel")   # Quick Create took Render; the chapter replaces it


def build(model):
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    axis_context = ifcopenshell.util.representation.get_context(model, "Model", "Axis", "GRAPH_VIEW")
    level1 = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 1")

    # Quick Create IfcDuctSegmentType: a rectangular profile in a material profile set.
    duct_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDuctSegmentType", name="DU-400x200",
                                                    predefined_type="RIGIDSEGMENT")
    profile = model.createIfcRectangleProfileDef("AREA", "Duct 400x200", None, 0.4, 0.2)
    profile_set = ifcopenshell.api.material.add_material_set(model, set_type="IfcMaterialProfileSet")
    profile_set.Name = None
    material = ifcopenshell.api.material.add_material(model, name=DUCT_MATERIAL[0], category=DUCT_MATERIAL[1])
    ifcopenshell.api.material.add_profile(model, profile_set=profile_set, material=material, profile=profile)
    ifcopenshell.api.material.assign_material(model, products=[duct_type], material=profile_set)

    segments = []
    for start, direction, length in RUNS:
        segment = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDuctSegment", name="DuctSegment")
        segment.PredefinedType = None
        ifcopenshell.api.spatial.assign_container(model, products=[segment], relating_structure=level1)
        ifcopenshell.api.type.assign_type(model, related_objects=[segment], relating_type=duct_type)
        ifcopenshell.api.geometry.edit_object_placement(model, product=segment, matrix=_run_matrix(start, direction))
        axis = model.createIfcShapeRepresentation(axis_context, "Axis", "Curve3D", [model.createIfcIndexedPolyCurve(
            model.createIfcCartesianPointList3D([(0.0, 0.0, 0.0), (0.0, 0.0, float(length))]), None, False)])
        solid = model.createIfcExtrudedAreaSolid(profile, _origin(model), model.createIfcDirection((0.0, 0.0, 1.0)), float(length))
        for representation in (axis, model.createIfcShapeRepresentation(body, "Body", "SweptSolid", [solid])):
            ifcopenshell.api.geometry.assign_representation(model, product=segment, representation=representation)
        pset = ifcopenshell.api.pset.add_pset(model, product=segment, name="EPset_Parametric")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": "Bonsai.DumbProfile"})
        ports = [_port(model, segment, (0.0, 0.0, 0.0)), _port(model, segment, (0.0, 0.0, float(length)))]
        segments.append((segment, ports))

    # Replace the mitre with a bend: a fitting type with the generated shape and two type ports.
    builder = ifcopenshell.util.shape_builder.ShapeBuilder(model)
    bend_shape, _ = builder.mep_bend_shape(
        segments[0][0], BEND["start_length"], BEND["end_length"], math.radians(BEND["angle"]), BEND["radius"],
        bend_vector=np.array((-1.0, 0.0, 0.0)), flip_z_axis=BEND["z_axis_sign"] < 0)
    bend_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDuctFittingType", name="Bend", predefined_type="BEND")
    ifcopenshell.api.geometry.assign_representation(model, product=bend_type, representation=bend_shape)
    pset = ifcopenshell.api.pset.add_pset(model, product=bend_type, name="BBIM_Fitting")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Data": json.dumps(BEND)})
    for location in BEND_PORTS:
        port = ifcopenshell.api.system.add_port(model)
        port.PredefinedType, port.FlowDirection = "DUCT", "NOTDEFINED"
        ifcopenshell.api.system.assign_port(model, element=bend_type, port=port)
        m = np.eye(4)
        m[:3, 3] = location
        ifcopenshell.api.geometry.edit_object_placement(model, product=port, matrix=m, is_si=True)

    bend = ifcopenshell.api.root.create_entity(model, ifc_class="IfcDuctFitting", name="DuctFitting")
    bend.PredefinedType = None
    ifcopenshell.api.spatial.assign_container(model, products=[bend], relating_structure=level1)
    ifcopenshell.api.geometry.edit_object_placement(model, product=bend, matrix=_run_matrix(*RUNS[1][:2]))
    ifcopenshell.api.type.assign_type(model, related_objects=[bend], relating_type=bend_type)
    bend_inlet = _port(model, bend, BEND_PORTS[1])
    bend_outlet = _port(model, bend, BEND_PORTS[0])

    (first, (first_in, first_out)), (second, (second_in, second_out)) = segments
    # Joined ports start undirected (NOTDEFINED): Bonsai stores that as a link each way.
    ifcopenshell.api.system.connect_port(model, port1=first_out, port2=bend_inlet)
    ifcopenshell.api.system.connect_port(model, port1=bend_outlet, port2=second_in)

    system = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionSystem")
    system.Name, system.PredefinedType = "SA-01 Supply air", "VENTILATION"
    ifcopenshell.api.system.assign_system(model, products=[first, second, bend], system=system)

    # Flow: setting SOURCE on the first run's outlet reconnects that joint one way (SOURCE to
    # SINK). Establish Path Direction then sets the ports downstream, but only their direction:
    # the bend-to-second-run joint keeps its two links.
    ifcopenshell.api.system.connect_port(model, port1=first_out, port2=bend_inlet, direction="SOURCE")
    for port, direction in ((bend_outlet, "SOURCE"), (second_in, "SINK"), (second_out, "SOURCE")):
        port.FlowDirection = direction

    # Port nesting is an ordered list but the API fills it from a Python set: fix the order.
    for rel in model.by_type("IfcRelNests"):
        if rel.RelatedObjects and all(o.is_a("IfcDistributionPort") for o in rel.RelatedObjects):
            rel.RelatedObjects = sorted(rel.RelatedObjects, key=lambda o: o.id())
    return model


def _run_matrix(start, direction):
    """Bonsai's segment placement: local Z along the run, local Y up."""
    z = np.array(direction, float)
    y = np.array((0.0, 0.0, 1.0))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, z), y, z, start
    return m


def _origin(model):
    return model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)),
                                           model.createIfcDirection((0.0, 0.0, 1.0)), model.createIfcDirection((1.0, 0.0, 0.0)))


def _port(model, element, local):
    """A port on an element, placed relative to it, axes as the element's."""
    port = ifcopenshell.api.system.add_port(model, element=element)
    port.PredefinedType, port.FlowDirection = "DUCT", "NOTDEFINED"
    m = np.array(ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement), float)
    m[:3, 3] = (m @ np.array((*local, 1.0)))[:3]
    ifcopenshell.api.geometry.edit_object_placement(model, product=port, matrix=m, is_si=True)
    return port
