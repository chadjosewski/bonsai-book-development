"""Chapter 21: one space per storey (Shop, Office, Office) of type SP01, two tenancy zones, and
the base quantities Bonsai adds to every element and space.

Bonsai fills Qto_*BaseQuantities automatically as elements change. The build computes them
once here with IfcOpenShell's own rules (ifc5d, IFC4QtoBaseQuantities), which give the same
values as Bonsai's Blender-based calculator for this model, without needing Blender.
"""
import ifc5d.qto

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.group
import ifcopenshell.api.root
import ifcopenshell.api.type

from common import body_context, by_name, place_relative

CHECKPOINT = "21-spaces"

HEIGHT = 3.0
# The outline Bonsai generated from the walls, as stored (it repeats one corner); 17.32 x 11.32 m
OUTLINE = [(8.66, -2.66), (-8.66, -2.66), (-8.66, 8.66), (-8.66, 8.66), (8.66, 8.66)]
SPACES = [("0.01", "Shop", "Ground Floor", 0.0), ("1.01", "Office", "Level 1", 4.0), ("2.01", "Office", "Level 2", 7.2)]
ZONES = [("Shop tenancy", "Ground floor shop", ["0.01"]), ("Office tenancy", "Levels 1 and 2 offices", ["1.01", "2.01"])]


def build(model):
    space_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSpaceType", name="SP01", predefined_type="SPACE")
    ifcopenshell.api.attribute.edit_attributes(model, product=space_type, attributes={"Description": "Usable floor space"})

    spaces = {}
    for name, long_name, storey_name, z in SPACES:
        storey = by_name(model, "IfcBuildingStorey", storey_name)
        space = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSpace", name=name)
        space.LongName = long_name
        ifcopenshell.api.aggregate.assign_object(model, relating_object=storey, products=[space])
        ifcopenshell.api.type.assign_type(model, related_objects=[space], relating_type=space_type)
        place_relative(model, space, storey, [[1, 0, 0, 9.0], [0, 1, 0, 3.0], [0, 0, 1, z], [0, 0, 0, 1]])
        _extrude(model, space)
        spaces[name] = space

    for zone_name, long_name, members in ZONES:
        zone = ifcopenshell.api.root.create_entity(model, ifc_class="IfcZone", name=zone_name)
        zone.LongName = long_name
        ifcopenshell.api.group.assign_group(model, products=[spaces[m] for m in members], group=zone)

    products = set(model.by_type("IfcElement")) | set(model.by_type("IfcSpace"))
    results = ifc5d.qto.quantify(model, products, ifc5d.qto.rules["IFC4QtoBaseQuantities"])
    # write them in a fixed order, so rebuilds give byte-identical files
    ordered = {e: {q: dict(sorted(v.items())) for q, v in sorted(results[e].items())} for e in sorted(results, key=lambda e: e.id())}
    ifc5d.qto.edit_qtos(model, ordered)
    return model


def _extrude(model, space):
    points = model.createIfcCartesianPointList2D(OUTLINE)
    curve = model.createIfcIndexedPolyCurve(points, [model.createIfcLineIndex((1, 2, 3, 4, 5, 1))], None)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, curve)
    position = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
    solid = model.createIfcExtrudedAreaSolid(profile, position, model.createIfcDirection((0.0, 0.0, 1.0)), HEIGHT)
    body = model.createIfcShapeRepresentation(body_context(model), "Body", "SweptSolid", [solid])
    ifcopenshell.api.geometry.assign_representation(model, product=space, representation=body)
