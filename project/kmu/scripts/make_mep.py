"""How the consultant's services model for Part 7 was made.

Run with IfcOpenShell (bundled with Bonsai) from the project folder:

    python scripts/make_mep.py 39-handover.ifc disciplines/kmu-mep.ifc

It extracts the duct work from the architectural model (system SA-01 on
Level 1), then adds a second supply air system, SA-02, in the ground floor
ceiling: a run along the north of the shop and a branch that crosses the
beam on grid line B. That branch is the clash found in Chapter 40.
"""
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.aggregate
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.representation
import ifcpatch

source, target = sys.argv[1], sys.argv[2]

model = ifcpatch.execute(
    {
        "input": source,
        "file": ifcopenshell.open(source),
        "recipe": "ExtractElements",
        "arguments": ["IfcDuctSegment, IfcDuctFitting"],
    }
)

project = model.by_type("IfcProject")[0]
project.Description = "Mechanical services, consultant model"
storey = next((s for s in model.by_type("IfcBuildingStorey") if s.Name == "Ground Floor"), None)
if not storey:
    # ExtractElements only keeps storeys that contain extracted elements.
    # Recreate the ground floor with the architect's GlobalId, so the two
    # models agree on which storey is which.
    original = next(s for s in ifcopenshell.open(source).by_type("IfcBuildingStorey") if s.Name == "Ground Floor")
    storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name="Ground Floor")
    storey.GlobalId, storey.Elevation = original.GlobalId, original.Elevation
    ifcopenshell.api.aggregate.assign_object(
        model, products=[storey], relating_object=model.by_type("IfcBuilding")[0]
    )
    ifcopenshell.api.geometry.edit_object_placement(model, product=storey)
duct_type = next(t for t in model.by_type("IfcDuctSegmentType") if t.Name == "DU-400x200")
material_profile = ifcopenshell.util.element.get_material(duct_type).MaterialProfiles[0]
profile = material_profile.Profile
# Quick Create gave the architect's duct type the project's first material
# (render); the consultant's ducts are galvanised steel.
steel = ifcopenshell.api.material.add_material(model, name="Galvanised steel", category="steel")
material_profile.Material = steel
body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")


def placement(origin, direction):
    z = np.array(direction, dtype=float)
    z /= np.linalg.norm(z)
    y = np.array([0.0, 0.0, 1.0])
    x = np.cross(y, z)
    matrix = np.eye(4)
    matrix[:3, 0], matrix[:3, 1], matrix[:3, 2], matrix[:3, 3] = x, y, z, origin
    return matrix


def add_port(segment, origin, direction, flow):
    port = ifcopenshell.api.system.add_port(model, element=segment)
    port.PredefinedType = "DUCT"
    port.SystemType = "VENTILATION"
    port.FlowDirection = flow
    ifcopenshell.api.geometry.edit_object_placement(model, product=port, matrix=placement(origin, direction))
    return port


def add_segment(name, start, end):
    start, end = np.array(start, dtype=float), np.array(end, dtype=float)
    segment = ifcopenshell.api.root.create_entity(
        model, ifc_class="IfcDuctSegment", name=name, predefined_type="RIGIDSEGMENT"
    )
    ifcopenshell.api.type.assign_type(model, related_objects=[segment], relating_type=duct_type)
    ifcopenshell.api.spatial.assign_container(model, products=[segment], relating_structure=storey)
    ifcopenshell.api.geometry.edit_object_placement(
        model, product=segment, matrix=placement(start, end - start)
    )
    representation = ifcopenshell.api.geometry.add_profile_representation(
        model, context=body, profile=profile, depth=float(np.linalg.norm(end - start)), cardinal_point=5
    )
    ifcopenshell.api.geometry.assign_representation(model, product=segment, representation=representation)
    add_port(segment, start, start - end, "SINK")
    add_port(segment, end, end - start, "SOURCE")
    return segment


z = 3.6  # centre line: 3.50 to 3.70, under the Level 1 slab at 3.78
run = add_segment("SA-02 main", (1.0, 9.0, z), (17.0, 9.0, z))
branch = add_segment("SA-02 branch", (9.0, 8.8, z), (9.0, 2.0, z))

system = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionSystem")
system.Name = "SA-02 Supply air"
system.PredefinedType = "VENTILATION"
ifcopenshell.api.system.assign_system(model, products=[run, branch], system=system)

existing = next((s for s in model.by_type("IfcDistributionSystem") if s.Name == "SA-01 Supply air"), None)
if not existing:
    sa01 = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionSystem")
    sa01.Name, sa01.PredefinedType = "SA-01 Supply air", "VENTILATION"
    level1 = [e for e in model.by_type("IfcDuctSegment") + model.by_type("IfcDuctFitting") if e not in (run, branch)]
    ifcopenshell.api.system.assign_system(model, products=level1, system=sa01)

model.write(target)
print(target, len(model.by_type("IfcDuctSegment")), "segments")
