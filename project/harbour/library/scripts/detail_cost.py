"""Make two test projects of 200 cycle stands each: one from the 36-triangle mesh, one from the same
mesh subdivided to about 9,000 triangles (Chapter 51.1).

    python detail_cost.py ../manufacturer/RAD-Velo2.obj out/

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
import trimesh

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.api.unit

COUNT, SPACING = 200, 1.0
mesh = trimesh.load(sys.argv[1], force="mesh")
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

for label, detail in (("simple", mesh), ("detailed", mesh.subdivide().subdivide().subdivide().subdivide())):
    model = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name="Cycle stands")
    ifcopenshell.api.unit.assign_unit(model)
    context = ifcopenshell.api.context.add_context(model, context_type="Model")
    body = ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Body",
                                                target_view="MODEL_VIEW", parent=context)
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Site")
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    stand = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurnitureType", name="Velo 2",
                                                predefined_type="USERDEFINED")
    representation = ifcopenshell.api.geometry.add_mesh_representation(
        model, context=body, vertices=[detail.vertices.tolist()], faces=[detail.faces.tolist()])
    ifcopenshell.api.geometry.assign_representation(model, product=stand, representation=representation)
    for i in range(COUNT):
        element = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurniture", name=f"Stand {i + 1}")
        ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=stand)
        ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=site)
        matrix = np.eye(4)
        matrix[:3, 3] = ((i % 20) * SPACING, (i // 20) * 2.0, 0.0)
        ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    path = out / f"stands-{label}.ifc"
    model.write(path)
    print(f"{label}: {len(detail.faces)} triangles per stand, {path.stat().st_size / 1e6:.2f} MB")
