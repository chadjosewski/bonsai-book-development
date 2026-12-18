"""Chapter 11: a structural grid, A–C at 6 m and 01–04 at 6 m, on the ground floor."""
import numpy as np

import ifcopenshell.api.geometry
import ifcopenshell.api.grid
import ifcopenshell.api.root
import ifcopenshell.api.spatial

from common import by_name

CHECKPOINT = "11-grids"

U_AXES = [("A", 0.0), ("B", 6.0), ("C", 12.0)]          # along x, at these y
V_AXES = [("01", 0.0), ("02", 6.0), ("03", 12.0), ("04", 18.0)]  # along y, at these x
EXTENSION = 2.0


def build(model):
    grid = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGrid", name="Grid")
    ifcopenshell.api.geometry.edit_object_placement(model, product=grid, matrix=np.eye(4))
    ifcopenshell.api.spatial.assign_container(model, products=[grid],
                                              relating_structure=by_name(model, "IfcBuildingStorey", "Ground Floor"))
    x_max = max(x for _, x in V_AXES) + EXTENSION
    y_max = max(y for _, y in U_AXES) + EXTENSION
    for tag, y in U_AXES:
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="UAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([-EXTENSION, y, 0.0]), p2=np.array([x_max, y, 0.0]), grid_axis=axis)
    for tag, x in V_AXES:
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="VAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x, -EXTENSION, 0.0]), p2=np.array([x, y_max, 0.0]), grid_axis=axis)
    return model
