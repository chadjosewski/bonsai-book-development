"""A small IFC4 model to build curtain walls in: a storey, a Body context, a mullion type and a
glass type, made as Bonsai makes them."""
import pathlib
import sys

import pytest

import ifcopenshell
import ifcopenshell.api.context
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.aggregate
import ifcopenshell.api.unit

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))       # project/tools


def make_model():
    model = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name="Test")
    ifcopenshell.api.unit.assign_unit(model, length={"is_metric": True, "raw": "METERS"})   # metres
    context = ifcopenshell.api.context.add_context(model, context_type="Model")
    ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Body",
                                         target_view="MODEL_VIEW", parent=context)
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Site")
    building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name="Building")
    storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name="Level 1")
    storey.Elevation = 4.5
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)

    aluminium = ifcopenshell.api.material.add_material(model, name="Aluminium", category="aluminium")
    glass = ifcopenshell.api.material.add_material(model, name="Glass", category="glass")
    mullion = ifcopenshell.api.root.create_entity(model, ifc_class="IfcMemberType", name="MU-60x200",
                                                  predefined_type="MULLION")
    profiles = ifcopenshell.api.material.add_material_set(model, name="MU-60x200", set_type="IfcMaterialProfileSet")
    profile = model.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName="MU-60x200",
                                  XDim=0.06, YDim=0.2)
    ifcopenshell.api.material.add_profile(model, profile_set=profiles, material=aluminium, profile=profile)
    ifcopenshell.api.material.assign_material(model, products=[mullion], type="IfcMaterialProfileSet", material=profiles)
    pane = ifcopenshell.api.root.create_entity(model, ifc_class="IfcPlateType", name="GL-40",
                                               predefined_type="CURTAIN_PANEL")
    layers = ifcopenshell.api.material.add_material_set(model, name="GL-40", set_type="IfcMaterialLayerSet")
    layer = ifcopenshell.api.material.add_layer(model, layer_set=layers, material=glass)
    ifcopenshell.api.material.edit_layer(model, layer=layer, attributes={"LayerThickness": 0.04})
    ifcopenshell.api.material.assign_material(model, products=[pane], type="IfcMaterialLayerSet", material=layers)
    return model, storey, mullion, pane


@pytest.fixture
def setup():
    return make_model()
