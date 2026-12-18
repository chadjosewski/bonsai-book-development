"""Chapter 22: a shop counter modelled as a plain Blender box and assigned an IFC class
(IfcFurniture, USERDEFINED "COUNTER"), the chapter's example of a custom element."""
import numpy as np

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.spatial

from common import box_representation, by_name

CHECKPOINT = "22-custom-elements"


def build(model):
    counter = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurniture", name="Shop counter")
    counter.PredefinedType = "USERDEFINED"
    counter.ObjectType = "COUNTER"
    ifcopenshell.api.spatial.assign_container(model, products=[counter], relating_structure=by_name(model, "IfcBuildingStorey", "Ground Floor"))
    matrix = np.eye(4)
    matrix[:3, 3] = (4.0, 8.5, 0.58)          # centre of a 2.4 x 0.6 x 1.0 m box standing on the floor finish
    ifcopenshell.api.geometry.edit_object_placement(model, product=counter, matrix=matrix)
    body, _ = box_representation(model, (2.4, 0.6, 1.0), with_box=False)
    ifcopenshell.api.geometry.assign_representation(model, product=counter, representation=body)
    return model
