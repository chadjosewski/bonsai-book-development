"""Chapter 10: the site, the building and four storeys."""
import numpy as np

import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.root

from common import by_name

CHECKPOINT = "10-spatial-structure"

STOREYS = [("Ground Floor", 0.0), ("Level 1", 4.0), ("Level 2", 7.2), ("Roof", 10.4)]


def build(model):
    edit = ifcopenshell.api.attribute.edit_attributes
    edit(model, product=by_name(model, "IfcSite", "My Site"), attributes={"Name": "Site"})
    building = by_name(model, "IfcBuilding", "My Building")
    edit(model, product=building, attributes={"Name": "Building A", "LongName": "Karlsruhe mixed-use building"})
    ground = by_name(model, "IfcBuildingStorey", "My Storey")
    edit(model, product=ground, attributes={"Name": "Ground Floor", "Elevation": 0.0})

    for name, elevation in STOREYS[1:]:
        storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name=name)
        ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)
        matrix = np.eye(4)
        matrix[2, 3] = elevation
        ifcopenshell.api.geometry.edit_object_placement(model, product=storey, matrix=matrix)
        edit(model, product=storey, attributes={"Elevation": elevation})
    return model
