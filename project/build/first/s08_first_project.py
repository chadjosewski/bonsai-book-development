"""Chapter 8: the throwaway first project. New Metric (m) Project, then Blender's default
2 m cube given the class IfcColumn, named C-01 and moved up 1 m so it sits on the storey.

The project and its contexts are made as Bonsai's New Metric (m) Project makes them (the same
as KMU's chapter 9 step, with Bonsai's default names). The cube keeps the mesh Bonsai writes
for a plain Blender object: a polygonal face set in the Body context.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np

import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.util.representation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kmu"))
import s09_project_setup  # noqa: E402

CHECKPOINT = "08-first-project"


def build(model=None):
    model = s09_project_setup.build()
    project = model.by_type("IfcProject")[0]
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={
        "Name": "My Project", "LongName": None, "Phase": None})
    storey = model.by_type("IfcBuildingStorey")[0]
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")

    column = ifcopenshell.api.root.create_entity(model, ifc_class="IfcColumn", predefined_type="COLUMN",
                                                 name="C-01")
    vertices = [[(x, y, z) for x in (-1.0, 1.0) for y in (-1.0, 1.0) for z in (-1.0, 1.0)]]
    # Blender's cube: six quads, outward normals; vertex index = 4x + 2y + z with 0 for -1, 1 for +1
    faces = [[(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]]
    representation = ifcopenshell.api.geometry.add_mesh_representation(
        model, context=body, vertices=vertices, faces=faces)
    ifcopenshell.api.geometry.assign_representation(model, product=column, representation=representation)
    matrix = np.eye(4)
    matrix[2, 3] = 1.0   # G Z 1
    ifcopenshell.api.geometry.edit_object_placement(model, product=column, matrix=matrix)
    ifcopenshell.api.spatial.assign_container(model, products=[column], relating_structure=storey)
    return model
