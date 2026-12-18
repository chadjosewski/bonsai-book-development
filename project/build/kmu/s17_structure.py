"""Chapter 17: CO-300 columns on B/02 and B/03, and a BE-300x500 beam along grid B."""
import numpy as np

import ifcopenshell
import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type

from common import LIBRARIES, axis_context, body_context, by_name

CHECKPOINT = "17-structure"

COLUMN_HEIGHT = 3.28            # ground floor 4.00 - slab 0.22 - beam 0.50
COLUMNS = [(6.0, 6.0), (12.0, 6.0)]
BEAM_Z = 3.78                    # top of the beam at the underside of the Level 1 slab
BEAM_START, BEAM_LENGTH = (0.0, 6.0), 18.0


def build(model):
    concrete = by_name(model, "IfcMaterial", "Reinforced concrete")
    library = ifcopenshell.open(str(LIBRARIES / "IFC4 Demo Library.ifc"))
    ifcopenshell.api.project.append_asset(model, library=library, element=by_name(library, "IfcBeamType", "B1"))

    rc300 = _profile(model, "RC 300x300", 0.3, 0.3)
    rc500 = _profile(model, "RC 300x500", 0.3, 0.5)
    column_type = _profile_type(model, "IfcColumnType", "C1", "CO-300", rc300, concrete)
    beam_type = _profile_type(model, "IfcBeamType", "B1", "BE-300x500", rc500, concrete)

    ground = by_name(model, "IfcBuildingStorey", "Ground Floor")
    for x, y in COLUMNS:
        column = _member(model, "IfcColumn", "Column", column_type, ground)
        matrix = np.eye(4)
        matrix[:3, 3] = [x, y, 0.0]
        ifcopenshell.api.geometry.edit_object_placement(model, product=column, matrix=matrix)
        _geometry(model, column, rc300, (0.0, 0.0), COLUMN_HEIGHT)
        _usage(column).CardinalPoint = 5          # mid-depth centre

    beam = _member(model, "IfcBeam", "Beam", beam_type, ground)
    matrix = np.array([[0.0, 0.0, 1.0, BEAM_START[0]],
                       [1.0, 0.0, 0.0, BEAM_START[1]],
                       [0.0, 1.0, 0.0, BEAM_Z],
                       [0.0, 0.0, 0.0, 1.0]])
    ifcopenshell.api.geometry.edit_object_placement(model, product=beam, matrix=matrix)
    _geometry(model, beam, rc500, (0.0, -0.25), BEAM_LENGTH)
    _usage(beam).CardinalPoint = 8                 # top centre
    return model


def _profile(model, name, x, y):
    return model.createIfcRectangleProfileDef("AREA", name, None, x, y)


def _profile_type(model, ifc_class, source, name, profile, material):
    element_type = ifcopenshell.api.root.copy_class(model, product=by_name(model, ifc_class, source))
    ifcopenshell.api.attribute.edit_attributes(model, product=element_type, attributes={"Name": name})
    profile_set = ifcopenshell.api.material.add_material_set(model, name=name, set_type="IfcMaterialProfileSet")
    item = ifcopenshell.api.material.add_profile(model, profile_set=profile_set, material=material, profile=profile)
    item.Name = profile.ProfileName
    ifcopenshell.api.material.unassign_material(model, products=[element_type])
    ifcopenshell.api.material.assign_material(model, products=[element_type], type="IfcMaterialProfileSet", material=profile_set)
    return element_type


def _member(model, ifc_class, name, element_type, storey):
    element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name)
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=storey)
    ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=element_type)
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": "Bonsai.DumbProfile"})
    return element


def _geometry(model, element, profile, offset, depth):
    position = model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint((offset[0], offset[1], 0.0)), model.createIfcDirection((0.0, 0.0, 1.0)), model.createIfcDirection((1.0, 0.0, 0.0)))
    solid = model.createIfcExtrudedAreaSolid(profile, position, model.createIfcDirection((0.0, 0.0, 1.0)), depth)
    body = model.createIfcShapeRepresentation(body_context(model), "Body", "SweptSolid", [solid])
    axis_points = model.createIfcCartesianPointList3D([[0.0, 0.0, 0.0], [0.0, 0.0, depth]])
    axis = model.createIfcShapeRepresentation(axis_context(model), "Axis", "Curve3D", [model.createIfcIndexedPolyCurve(axis_points, None, False)])
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=axis)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)


def _usage(element):
    return next(r.RelatingMaterial for r in element.HasAssociations if r.is_a("IfcRelAssociatesMaterial"))
