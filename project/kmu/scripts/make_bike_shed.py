"""How the received bike shed model for Chapter 9 was made.

Run with IfcOpenShell (bundled with Bonsai) from the project folder:

    python scripts/make_bike_shed.py received/bike-shed-ifc2x3.ifc

It writes the kind of file an office receives from older software: IFC2X3,
lengths in millimetres, a header from another program. The shed is 6.0 x 4.0 m
with four 240 mm brick walls, 2.4 m high, of one wall type with a material
layer set, and Pset_WallCommon on each wall. Chapter 9 migrates it to IFC4
and converts it to metres with IfcPatch.

The GlobalIds and the header are fixed, so running it again gives the same file.

Licence: GPL-3.0-or-later.
"""
import sys
import uuid

import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.api.unit
import ifcopenshell.guid

NAMESPACE = uuid.UUID("5d1c1b52-8f0e-4f4e-9a3c-6b0e4b1f2a77")

target = sys.argv[1]
model = ifcopenshell.api.project.create_file(version="IFC4")

project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name="Bike shed")
ifcopenshell.api.unit.assign_unit(model, units=[
    ifcopenshell.api.unit.add_si_unit(model, unit_type="LENGTHUNIT"),
    ifcopenshell.api.unit.add_si_unit(model, unit_type="AREAUNIT"),
    ifcopenshell.api.unit.add_si_unit(model, unit_type="VOLUMEUNIT"),
])
model3d = ifcopenshell.api.context.add_context(model, context_type="Model")
body = ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Body",
                                            target_view="MODEL_VIEW", parent=model3d)

site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Site")
building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name="Bike shed")
storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name="Ground")
ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)
for element in (site, building, storey):
    ifcopenshell.api.geometry.edit_object_placement(model, product=element)

wall_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcWallType", name="BW-240")
layer_set = ifcopenshell.api.material.add_material_set(model, name="BW-240", set_type="IfcMaterialLayerSet")
brick = ifcopenshell.api.material.add_material(model, name="Brick")
layer = ifcopenshell.api.material.add_layer(model, layer_set=layer_set, material=brick)
ifcopenshell.api.material.edit_layer(model, layer=layer, attributes={"LayerThickness": 0.24})
ifcopenshell.api.material.assign_material(model, products=[wall_type], type="IfcMaterialLayerSet",
                                          material=layer_set)

corners = [(0, 0), (6, 0), (6, 4), (0, 4)]
for i in range(4):
    start, end = np.array(corners[i], float), np.array(corners[(i + 1) % 4], float)
    direction = end - start
    angle = np.arctan2(direction[1], direction[0])
    matrix = np.eye(4)
    matrix[:2, :2] = [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    matrix[:2, 3] = start
    wall = ifcopenshell.api.root.create_entity(model, ifc_class="IfcWallStandardCase", name=f"W{i + 1}")
    ifcopenshell.api.type.assign_type(model, related_objects=[wall], relating_type=wall_type)
    ifcopenshell.api.geometry.edit_object_placement(model, product=wall, matrix=matrix)
    representation = ifcopenshell.api.geometry.add_wall_representation(
        model, context=body, length=float(np.linalg.norm(direction)), height=2.4, thickness=0.24)
    ifcopenshell.api.geometry.assign_representation(model, product=wall, representation=representation)
    ifcopenshell.api.spatial.assign_container(model, products=[wall], relating_structure=storey)
    pset = ifcopenshell.api.pset.add_pset(model, product=wall, name="Pset_WallCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": True, "LoadBearing": True})

# Modelled in IFC4 and metres, then turned into what older software writes: millimetres,
# then IFC2X3. The Migrate recipe adds the owner history IFC2X3 requires.
import logging
import ifcpatch
logging.disable(logging.WARNING)   # Migrate reports every IFC4 attribute it drops
model = ifcpatch.execute({"input": target, "file": model, "recipe": "ConvertLengthUnit", "arguments": ["MILLIMETER"]})
model = ifcpatch.execute({"input": target, "file": model, "recipe": "Migrate", "arguments": ["IFC2X3"]})

# Migrate makes an owner history per entity, with a placeholder person and application.
# Older software writes one, naming its author and itself: keep the first and fill it in.
histories = model.by_type("IfcOwnerHistory")
history = histories[0]
for entity in model.by_type("IfcRoot"):
    entity.OwnerHistory = history
for duplicate in histories[1:]:
    user, application = duplicate.OwningUser, duplicate.OwningApplication
    model.remove(duplicate)
    for item in (user, user.ThePerson, user.TheOrganization, application):
        if item.id() and not model.get_total_inverses(item):
            model.remove(item)
history.OwningUser.ThePerson.FamilyName = "Engineer"
history.OwningUser.ThePerson.GivenName = "Site"
history.OwningUser.TheOrganization.Name = "Example Surveyors"
application = history.OwningApplication
application.ApplicationDeveloper = history.OwningUser.TheOrganization
application.Version, application.ApplicationFullName, application.ApplicationIdentifier = "7.1", "Example CAD", "ExampleCAD"

# Fixed GlobalIds, timestamps and header, so the file is the same every time.
for n, entity in enumerate(model.by_type("IfcRoot")):
    entity.GlobalId = ifcopenshell.guid.compress(uuid.uuid5(NAMESPACE, f"{entity.is_a()}/{n}").hex)
for history in model.by_type("IfcOwnerHistory"):
    history.CreationDate = 1262304000   # 2010-01-01
model.header.file_name.name = "bike-shed-ifc2x3.ifc"
model.header.file_name.time_stamp = "2010-01-01T00:00:00"
model.header.file_name.author = ("Site Engineer",)
model.header.file_name.organization = ("Example Surveyors",)
model.header.file_name.originating_system = "Example CAD 7.1"
model.header.file_name.preprocessor_version = "Example CAD 7.1"
model.write(target)
print(model.schema, len(list(model)), "entities ->", target)
