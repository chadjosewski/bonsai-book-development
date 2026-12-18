"""Chapter 37: analytical frame on grid line B of the reference building.

Run in Blender's Text Editor with the model open in Bonsai.
Adds force units, creates five curve members and six point connections,
joins them, and links each member to the physical element it represents.
"""
import bpy
import ifcopenshell.api
import ifcopenshell.util.element
import bonsai.tool as tool

model = tool.Ifc.get()
z = 3.53  # beam centroid: underside 3.28 m + half of 0.50 m

# name: (start, end, local z axis of the section)
members = {
    "C-B2": ((6, 6, 0), (6, 6, z), (1, 0, 0)),
    "C-B3": ((12, 6, 0), (12, 6, z), (1, 0, 0)),
    "B-B1-2": ((0, 6, z), (6, 6, z), (0, 0, 1)),
    "B-B2-3": ((6, 6, z), (12, 6, z), (0, 0, 1)),
    "B-B3-4": ((12, 6, z), (18, 6, z), (0, 0, 1)),
}
nodes = {
    "N-B1": (0, 6, z), "N-B2": (6, 6, z), "N-B3": (12, 6, z), "N-B4": (18, 6, z),
    "S-B2": (6, 6, 0), "S-B3": (12, 6, 0),
}


def add(ifc_class, template, location, name):
    props = tool.Root.get_root_props()
    props.ifc_product = "IfcStructuralItem"
    props.ifc_class = ifc_class
    props.representation_template = template
    bpy.context.scene.cursor.location = location
    bpy.ops.object.select_all(action="DESELECT")
    before = set(model.by_type(ifc_class))
    bpy.ops.bim.add_element()
    element = (set(model.by_type(ifc_class)) - before).pop()
    element.Name = name
    tool.Ifc.get_object(element).name = f"{ifc_class}/{name}"
    return element


# Force units: loads are in newtons, and Bonsai's load display needs them
units = {u.UnitType: u for u in model.by_type("IfcNamedUnit")}
if "FORCEUNIT" not in units:
    newton = ifcopenshell.api.unit.add_si_unit(model, unit_type="FORCEUNIT")
    metre = units["LENGTHUNIT"]
    derived = [
        ifcopenshell.api.unit.add_derived_unit(model, "LINEARFORCEUNIT", None, {newton: 1, metre: -1}),
        ifcopenshell.api.unit.add_derived_unit(model, "PLANARFORCEUNIT", None, {newton: 1, metre: -2}),
    ]
    # N·m/m: the length appears twice, so build it directly (IFC rejects a
    # derived unit with a single element of exponent 1)
    derived.append(
        model.createIfcDerivedUnit(
            [
                model.createIfcDerivedUnitElement(newton, 1),
                model.createIfcDerivedUnitElement(metre, 1),
                model.createIfcDerivedUnitElement(metre, -1),
            ],
            "LINEARMOMENTUNIT",
        )
    )
    ifcopenshell.api.unit.assign_unit(model, units=[newton, *derived])

created = {}
for name, (start, end, axis) in members.items():
    member = add("IfcStructuralCurveMember", "EDGE", start, name)
    # The template is a 1 m edge along X; set its real end point.
    edge = member.Representation.Representations[0].Items[0]
    edge.EdgeEnd.VertexGeometry.Coordinates = tuple(float(e - s) for s, e in zip(start, end))
    # Set the section's local z axis directly: edit_structural_item_axis fails
    # on a member that has no axis yet (erratum E-11).
    member.Axis = model.createIfcDirection([float(a) for a in axis])
    tool.Geometry.reload_representation(tool.Ifc.get_object(member))
    created[name] = member

for name, location in nodes.items():
    created[name] = add("IfcStructuralPointConnection", "VERTEX", location, name)

# Which nodes each member connects to
for member, ends in {
    "C-B2": ("S-B2", "N-B2"), "C-B3": ("S-B3", "N-B3"),
    "B-B1-2": ("N-B1", "N-B2"), "B-B2-3": ("N-B2", "N-B3"), "B-B3-4": ("N-B3", "N-B4"),
}.items():
    for node in ends:
        ifcopenshell.api.structural.add_structural_member_connection(
            model, relating_structural_member=created[member], related_structural_connection=created[node]
        )

# Link analytical members to the physical elements they represent
columns = sorted(model.by_type("IfcColumn"), key=lambda e: tool.Ifc.get_object(e).location.x)
beam = model.by_type("IfcBeam")[0]
for member, physical in (("C-B2", columns[0]), ("C-B3", columns[1])):
    ifcopenshell.api.structural.assign_product(model, relating_product=created[member], related_object=physical)
for member in ("B-B1-2", "B-B2-3", "B-B3-4"):
    ifcopenshell.api.structural.assign_product(model, relating_product=created[member], related_object=beam)

# Bonsai hides structural items by default; show them
def show(layer_collection):
    if layer_collection.name == "IfcStructuralItem":
        layer_collection.hide_viewport = False
    for child in layer_collection.children:
        show(child)


show(bpy.context.view_layer.layer_collection)

print(f"Created {len(members)} members and {len(nodes)} connections")
