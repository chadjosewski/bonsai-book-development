"""Chapter 9: a new IFC4 project with metric units, as Bonsai's New Project creates it."""
import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.context
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.unit

CHECKPOINT = "09-project-setup"


def build(model=None):
    model = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name="KMU")
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={
        "LongName": "Karlsruhe mixed-use building", "Phase": "Design"})

    units = [
        ifcopenshell.api.unit.add_si_unit(model, unit_type="LENGTHUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="AREAUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="VOLUMEUNIT"),
    ]
    ifcopenshell.api.unit.assign_unit(model, units=units)

    model3d = ifcopenshell.api.context.add_context(model, context_type="Model")
    for identifier, view in [("Body", "MODEL_VIEW"), ("Axis", "GRAPH_VIEW"), ("Box", "MODEL_VIEW"),
                             ("Annotation", "SECTION_VIEW"), ("Annotation", "ELEVATION_VIEW"),
                             ("Annotation", "MODEL_VIEW"), ("Annotation", "PLAN_VIEW"),
                             ("Profile", "ELEVATION_VIEW")]:
        ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier=identifier,
                                             target_view=view, parent=model3d)
    plan = ifcopenshell.api.context.add_context(model, context_type="Plan")
    for identifier, view in [("Axis", "GRAPH_VIEW"), ("Body", "PLAN_VIEW"), ("Annotation", "PLAN_VIEW"),
                             ("Annotation", "REFLECTED_PLAN_VIEW")]:
        ifcopenshell.api.context.add_context(model, context_type="Plan", context_identifier=identifier,
                                             target_view=view, parent=plan)

    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="My Site")
    building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name="My Building")
    storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name="My Storey")
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)
    for element in (site, building, storey):
        _place(model, element)
    return model


def _place(model, element):
    import ifcopenshell.api.geometry
    import numpy as np
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=np.eye(4))
