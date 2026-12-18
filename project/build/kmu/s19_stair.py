"""Chapter 19: a straight concrete stair (ST01) up to Level 1, its stairwell in the Level 1 slab,
and a frameless glass balustrade (RL01) around the stairwell.

Bonsai generates stair and railing geometry inside Blender, so the types come from the
KMU asset library (see extract_assets.py), as they would from Bonsai's asset library.
v2 fixes a v1 data error: RL01 is USERDEFINED, so it now names its ElementType. The stair position
and its TreadLength were corrected in both editions after review 1.4.
"""
import numpy as np

import ifcopenshell
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.representation

from common import LIBRARIES, by_name

CHECKPOINT = "19-stair"

STOREY_HEIGHT, RISERS, TREADS, GOING = 4.0, 23, 22, 0.28
# Runs west from near the east wall. It rises between the finished floors, +0.080 to +4.080, and its
# top tread meets the stairwell edge at x = 11.0 (v1 placed it at x 17.6, z 0: a 160 mm gap at the top).
STAIR_MATRIX = [[-1, 0, 0, 17.44], [0, -1, 0, 11.66], [0, 0, 1, 0.08], [0, 0, 0, 1]]
RAILING_MATRIX = [[1, 0, 0, 12.0], [0, 1, 0, 10.41], [0, 0, 1, 4.0], [0, 0, 0, 1]]
STAIRWELL_MATRIX = [[1, 0, 0, 14.33], [0, 1, 0, 11.06], [0, 0, 1, 3.89], [0, 0, 0, 1]]  # world


def build(model):
    assets = ifcopenshell.open(str(LIBRARIES / "KMU assets.ifc"))
    stair_type = ifcopenshell.api.project.append_asset(model, library=assets, element=by_name(assets, "IfcStairFlightType", "ST01"))
    railing_type = ifcopenshell.api.project.append_asset(model, library=assets, element=by_name(assets, "IfcRailingType", "RL01"))
    railing_type.ElementType = "FRAMELESS_PANEL"
    # TreadLength is the going (Bonsai 0.9.0post1 writes the tread thickness there: errata E-31).
    for pset in stair_type.HasPropertySets or []:
        if pset.Name == "Pset_StairFlightCommon":
            for prop in pset.HasProperties:
                if prop.Name == "TreadLength":
                    prop.NominalValue = model.createIfcPositiveLengthMeasure(GOING)

    ground, level1 = (by_name(model, "IfcBuildingStorey", n) for n in ("Ground Floor", "Level 1"))
    stair = _occurrence(model, "IfcStairFlight", "StairFlight", stair_type, ground, STAIR_MATRIX, {
        "NumberOfRisers": RISERS, "NumberOfTreads": TREADS, "RiserHeight": STOREY_HEIGHT / RISERS,
        "TreadLength": GOING, "PredefinedType": "STRAIGHT"})
    _occurrence(model, "IfcRailing", "Railing", railing_type, level1, RAILING_MATRIX, {
        "ObjectType": "FRAMELESS_PANEL", "PredefinedType": "USERDEFINED"})

    slab = next(s for s in model.by_type("IfcSlab") if ifcopenshell.util.element.get_container(s) == level1)
    stairwell = ifcopenshell.api.root.create_entity(model, ifc_class="IfcOpeningElement", name="Stairwell")
    slab_world = ifcopenshell.util.placement.get_local_placement(slab.ObjectPlacement)
    local = np.linalg.inv(slab_world) @ np.array(STAIRWELL_MATRIX, float)
    stairwell.ObjectPlacement = model.createIfcLocalPlacement(slab.ObjectPlacement, _axis(model, local))
    shape = by_name(assets, "IfcBuildingElementProxyType", "Stairwell shape")
    for representation_map in shape.RepresentationMaps:
        _copy_representation(model, representation_map.MappedRepresentation, stairwell)
    ifcopenshell.api.feature.add_feature(model, feature=stairwell, element=slab)
    return model


def _occurrence(model, ifc_class, name, element_type, storey, matrix, attributes):
    element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name)
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=storey)
    ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=element_type)
    # set directly: edit_attributes blanks PredefinedType and ObjectType when the type has them,
    # but Bonsai's stair and railing tools keep them on the occurrence too
    for attribute, value in attributes.items():
        setattr(element, attribute, value)
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=np.array(matrix, float))
    return element


def _copy_representation(model, representation, product):
    source = representation.ContextOfItems
    context = ifcopenshell.util.representation.get_context(model, "Model", source.ContextIdentifier, source.TargetView)
    items = [model.add(item) for item in representation.Items]
    copy = model.createIfcShapeRepresentation(context, representation.RepresentationIdentifier, representation.RepresentationType, items)
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=copy)


def _axis(model, matrix):
    return model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint([float(v) for v in matrix[:3, 3]]),
        model.createIfcDirection([float(v) for v in matrix[:3, 2]]),
        model.createIfcDirection([float(v) for v in matrix[:3, 0]]))
