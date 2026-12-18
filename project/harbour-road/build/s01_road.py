"""RD, step 1: the access road east of the site, as IFC4X3 infrastructure (Chapter 93).

The Hafenstraße extension leaves the street east of Building B, runs east, turns north and
crosses the harbour basin on a bridge. Its own model, in IFC4X3 because roads, alignments and
bridges need it, with the project's georeferencing so it federates with the IFC4 building models.
Horizontal and vertical alignment by the PI method; the carriageway as a course swept along the
alignment; a bridge pier placed by station.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.alignment
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.unit
import ifcopenshell.util.representation

import definitions as D
import s01_setup

CHECKPOINT = "RD-01-road"

# Plan, in project coordinates (metres from grid A/1): points of intersection and curve radii.
PI_POINTS = [(95.0, -6.0), (180.0, -6.0), (240.0, 50.0), (240.0, 150.0)]
RADII = [60.0, 80.0]
# Profile: distance along and height above ±0.00 (107.50 NHN); the end is the alignment's length.
VPI = [(0.0, -0.30), (120.0, -0.30)]
END_HEIGHT = 1.20
VERTICAL_CURVES = [80.0]
START_STATION = 1000.0
CARRIAGEWAY = (6.5, 0.30)               # width, depth of the pavement build-up
PIER_STATION, PIER_DEPTH = 1180.0, 5.0  # the bridge's first pier, and how far below the road it starts


def horizontal_length():
    """The horizontal alignment's length, worked out on a scratch file: the profile has to end there."""
    scratch = ifcopenshell.api.project.create_file(version="IFC4X3_ADD2")
    ifcopenshell.api.root.create_entity(scratch, ifc_class="IfcProject")
    ifcopenshell.api.unit.assign_unit(scratch, length={"is_metric": True, "raw": "METERS"})
    alignment = ifcopenshell.api.alignment.create_by_pi_method(scratch, "scratch", hpoints=PI_POINTS, radii=RADII)
    layout = ifcopenshell.api.alignment.get_horizontal_layout(alignment)
    return sum(s.DesignParameters.SegmentLength for s in ifcopenshell.api.alignment.get_layout_segments(layout))


def build(model):
    model = ifcopenshell.api.project.create_file(version="IFC4X3_ADD2")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name="Rheinhafen Quarter")
    ifcopenshell.api.unit.assign_unit(model, length={"is_metric": True, "raw": "METERS"})
    model3d = ifcopenshell.api.context.add_context(model, context_type="Model")
    body = ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Body",
                                                target_view="MODEL_VIEW", parent=model3d)
    ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Axis",
                                         target_view="GRAPH_VIEW", parent=model3d)

    s01_setup._georeference(model)                  # the same georeferencing as the building models

    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Rheinhafen Quarter")
    road = ifcopenshell.api.root.create_entity(model, ifc_class="IfcRoad", name="Hafenstraße extension")
    carriageway = ifcopenshell.api.root.create_entity(model, ifc_class="IfcRoadPart", name="Carriageway",
                                                      predefined_type="CARRIAGEWAY")
    carriageway.UsageType = "LONGITUDINAL"
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    ifcopenshell.api.aggregate.assign_object(model, products=[road], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(model, products=[carriageway], relating_object=road)

    length = horizontal_length()
    alignment = ifcopenshell.api.alignment.create_by_pi_method(
        model, "Hafenstraße extension", hpoints=PI_POINTS, radii=RADII,
        vpoints=VPI + [(length, END_HEIGHT)], lengths=VERTICAL_CURVES, start_station=START_STATION)
    curve = ifcopenshell.api.alignment.get_curve(alignment)
    ifcopenshell.api.spatial.reference_structure(model, products=[alignment], relating_structure=road)

    def along(distance, vertical=None, upright=False):
        """A placement on the alignment; `upright` keeps its z axis vertical instead of following the grade."""
        point = model.createIfcPointByDistanceExpression(model.createIfcLengthMeasure(distance), None, vertical, None, curve)
        axis = model.createIfcDirection((0.0, 0.0, 1.0)) if upright else None
        return model.createIfcAxis2PlacementLinear(point, axis, None)

    # The carriageway's pavement: one cross-section swept the whole length (an IfcSectionedSolidHorizontal).
    width, depth = CARRIAGEWAY
    section = model.createIfcArbitraryClosedProfileDef("AREA", "Carriageway", model.createIfcPolyline(
        [model.createIfcCartesianPoint(p) for p in [(-width / 2, 0.0), (width / 2, 0.0), (width / 2, -depth),
                                                    (-width / 2, -depth), (-width / 2, 0.0)]]))
    solid = model.createIfcSectionedSolidHorizontal(curve, [section, section], [along(0.0), along(length)])
    course = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCourse", name="Pavement",
                                                 predefined_type="PAVEMENT")
    ifcopenshell.api.spatial.assign_container(model, products=[course], relating_structure=carriageway)
    course.ObjectPlacement = model.createIfcLocalPlacement(None, model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint((0.0, 0.0, 0.0))))
    ifcopenshell.api.geometry.assign_representation(model, product=course, representation=model.createIfcShapeRepresentation(
        body, "Body", "AdvancedSweptSolid", [solid]))

    # The bridge over the basin, and its first pier, placed by station.
    bridge = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBridge", name="Basin bridge", predefined_type="GIRDER")
    ifcopenshell.api.aggregate.assign_object(model, products=[bridge], relating_object=site)
    pier = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBridgePart", name="Pier 1", predefined_type="PIER")
    pier.UsageType = "LONGITUDINAL"
    ifcopenshell.api.aggregate.assign_object(model, products=[pier], relating_object=bridge)
    distance = ifcopenshell.api.alignment.distance_along_from_station(model, alignment, PIER_STATION)
    pier.ObjectPlacement = model.createIfcLinearPlacement(None, along(distance, -PIER_DEPTH, upright=True), None)
    ifcopenshell.api.alignment.add_positioning_referent(
        model, name="Pier 1 1+180.000", alignment=alignment, distance_along=distance, station=PIER_STATION,
        positioned_product=pier)
    representation = ifcopenshell.api.geometry.add_wall_representation(
        model, context=body, length=1.2, height=PIER_DEPTH - 0.5, thickness=width + 0.5)
    ifcopenshell.api.geometry.assign_representation(model, product=pier, representation=representation)
    return model
