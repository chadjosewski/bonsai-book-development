"""Chapter 37: structural analysis model. The analytical frame on grid line B: force units, five
curve members (two columns, three beam spans) and six point connections at the beam's centroid
line, joined and linked to the physical columns and beam; fixed bases and pinned ends; a dead load
case with a 36 kN/m line load on the beam spans. The chapter's frame_b.py does the members with
Bonsai's Add Element; here the same entities are written directly."""
import numpy as np

import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.group
import ifcopenshell.api.root
import ifcopenshell.api.structural
import ifcopenshell.api.unit
import ifcopenshell.util.placement
import ifcopenshell.util.representation

CHECKPOINT = "37-structural"

Z = 3.53  # beam centroid: underside 3.28 m + half of 0.50 m

# name: (start, end, local z axis of the section), as in project/scripts/frame_b.py
MEMBERS = {
    "C-B2": ((6, 6, 0), (6, 6, Z), (1, 0, 0)),
    "C-B3": ((12, 6, 0), (12, 6, Z), (1, 0, 0)),
    "B-B1-2": ((0, 6, Z), (6, 6, Z), (0, 0, 1)),
    "B-B2-3": ((6, 6, Z), (12, 6, Z), (0, 0, 1)),
    "B-B3-4": ((12, 6, Z), (18, 6, Z), (0, 0, 1)),
}
NODES = {"N-B1": (0, 6, Z), "N-B2": (6, 6, Z), "N-B3": (12, 6, Z), "N-B4": (18, 6, Z), "S-B2": (6, 6, 0), "S-B3": (12, 6, 0)}
ENDS = {"C-B2": ("S-B2", "N-B2"), "C-B3": ("S-B3", "N-B3"), "B-B1-2": ("N-B1", "N-B2"),
        "B-B2-3": ("N-B2", "N-B3"), "B-B3-4": ("N-B3", "N-B4")}
FIXED, PINNED = (True,) * 6, (True, True, True, False, False, False)
SUPPORTS = {"S-B2": ("Fixed", FIXED), "S-B3": ("Fixed", FIXED), "N-B1": ("Pinned", PINNED), "N-B4": ("Pinned", PINNED)}
STIFFNESS = ("TranslationalStiffnessX", "TranslationalStiffnessY", "TranslationalStiffnessZ",
             "RotationalStiffnessX", "RotationalStiffnessY", "RotationalStiffnessZ")
BEAMS = ("B-B1-2", "B-B2-3", "B-B3-4")
# Chapter 37 assigns all eleven structural items to the analysis model. In v1 only S-B3 ended up
# assigned (the node selected when the model was made); this checkpoint follows the chapter.
IN_MODEL = (*MEMBERS, *NODES)
V1_CORRECTIONS = [
    ("/structural/items:", "v1 assigned only S-B3 to the analysis model; Chapter 37 assigns all eleven structural items, "
     "which this checkpoint does"),
    ("/structural/models:", "the analysis model's member list follows from the same correction"),
]


def build(model):
    _force_units(model)
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    parent = ifcopenshell.util.representation.get_context(model, "Model")
    ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Reference",
                                         target_view="GRAPH_VIEW", parent=parent)

    analysis = ifcopenshell.api.structural.add_structural_analysis_model(model)
    ifcopenshell.api.structural.edit_structural_analysis_model(model, structural_analysis_model=analysis, attributes={
        "Name": "Frame B, ground floor", "Description": "Analytical frame on grid line B", "PredefinedType": "LOADING_3D"})

    items = {}
    for name, (start, end, axis) in MEMBERS.items():
        member = _item(model, "IfcStructuralCurveMember", name, start, body, "Edge", model.createIfcEdge(
            _vertex(model, (0, 0, 0)), _vertex(model, np.subtract(end, start))))
        member.PredefinedType = "RIGID_JOINED_MEMBER"
        member.Axis = model.createIfcDirection([float(a) for a in axis])
        items[name] = member
    for name, location in NODES.items():
        items[name] = _item(model, "IfcStructuralPointConnection", name, location, body, "Vertex", _vertex(model, (0, 0, 0)))
    for member, ends in ENDS.items():
        for node in ends:
            ifcopenshell.api.structural.add_structural_member_connection(
                model, relating_structural_member=items[member], related_structural_connection=items[node])

    columns = sorted(model.by_type("IfcColumn"), key=lambda e: float(ifcopenshell.util.placement.get_local_placement(e.ObjectPlacement)[0][3]))
    beam = model.by_type("IfcBeam")[0]
    for member, physical in (("C-B2", columns[0]), ("C-B3", columns[1]), *((b, beam) for b in BEAMS)):
        ifcopenshell.api.structural.assign_product(model, relating_product=items[member], related_object=physical)
    ifcopenshell.api.structural.assign_structural_analysis_model(
        model, products=[items[n] for n in IN_MODEL], structural_analysis_model=analysis)

    for node, (name, stiffness) in SUPPORTS.items():
        condition = ifcopenshell.api.structural.add_structural_boundary_condition(model, name=name, connection=items[node])
        for attribute, fixed in zip(STIFFNESS, stiffness):
            setattr(condition, attribute, model.createIfcBoolean(fixed))

    load = ifcopenshell.api.structural.add_structural_load(model, name="Slab and finishes, 36 kN/m",
                                                            ifc_class="IfcStructuralLoadLinearForce")
    ifcopenshell.api.structural.edit_structural_load(model, structural_load=load, attributes={"LinearForceZ": -36000.0})
    case = ifcopenshell.api.structural.add_structural_load_case(model, name="G - Dead load", action_type="PERMANENT_G",
                                                                action_source="DEAD_LOAD_G")
    group = ifcopenshell.api.structural.add_structural_load_group(model, name="G - Beam line load")
    ifcopenshell.api.group.assign_group(model, group=case, products=[group])
    activities = [ifcopenshell.api.structural.add_structural_activity(
        model, applied_load=load, structural_member=items[b], ifc_class="IfcStructuralLinearAction") for b in BEAMS]
    ifcopenshell.api.group.assign_group(model, group=group, products=activities)
    analysis.LoadedBy = [case]   # Bonsai doesn't link them; the chapter does it in the console

    _v1_side_effect(model)
    return model


def _v1_side_effect(model):
    """Not part of the chapter: during v1's session for this step, Bonsai rewrote the ground floor
    plan's grid A–C dimension as a GeometricSet (same points). Recorded so the checkpoint matches."""
    for annotation in model.by_type("IfcAnnotation"):
        if annotation.ObjectType != "DIMENSION":
            continue
        for representation in annotation.Representation.Representations:
            points = representation.Items[0].Elements[0].Points.CoordList
            if len(points) == 3 and all(abs(p[0] + 11.8) < 1e-6 for p in points):
                representation.RepresentationType = "GeometricSet"


def _force_units(model):
    """As frame_b.py: N, N/m, N/m² and N·m/m, which Bonsai's load display needs."""
    units = {u.UnitType: u for u in model.by_type("IfcNamedUnit")}
    newton = ifcopenshell.api.unit.add_si_unit(model, unit_type="FORCEUNIT")
    metre = units["LENGTHUNIT"]
    derived = [
        ifcopenshell.api.unit.add_derived_unit(model, "LINEARFORCEUNIT", None, {newton: 1, metre: -1}),
        ifcopenshell.api.unit.add_derived_unit(model, "PLANARFORCEUNIT", None, {newton: 1, metre: -2}),
        model.createIfcDerivedUnit([model.createIfcDerivedUnitElement(newton, 1), model.createIfcDerivedUnitElement(metre, 1),
                                    model.createIfcDerivedUnitElement(metre, -1)], "LINEARMOMENTUNIT"),
    ]
    ifcopenshell.api.unit.assign_unit(model, units=[newton, *derived])


def _vertex(model, point):
    return model.createIfcVertexPoint(model.createIfcCartesianPoint([float(v) for v in point]))


def _item(model, ifc_class, name, location, context, kind, topology):
    """What Bonsai's Add Element writes for a structural item: placed at the cursor, with a
    topology representation (an edge for a member, a vertex for a connection)."""
    item = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name)
    matrix = np.eye(4)
    matrix[:3, 3] = location
    ifcopenshell.api.geometry.edit_object_placement(model, product=item, matrix=matrix)
    representation = model.createIfcTopologyRepresentation(context, "Body", kind, [topology])
    ifcopenshell.api.geometry.assign_representation(model, product=item, representation=representation)
    return item
