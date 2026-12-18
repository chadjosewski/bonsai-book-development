"""Helpers for the Moorbrück gas plant's build steps: a new model with the plant's georeference and
spatial structure, solids, placements, ports, property sets and types.

Licence: GPL-3.0-or-later.
"""
import math

import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.georeference
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.type
import ifcopenshell.api.unit

import definitions as D

AREAS = ["Inlet", "Compression", "Dehydration", "Metering and export", "Liquids", "Relief", "Utilities",
         "Pipe rack", "Buildings and roads"]
AREA_OF = {"V-101": "Inlet", "V-102": "Inlet", "V-103": "Inlet", "V-201A": "Compression", "V-201B": "Compression",
           "K-201A": "Compression", "K-201B": "Compression", "E-201A": "Compression", "E-201B": "Compression",
           "C-301": "Dehydration", "E-301": "Dehydration", "X-302": "Dehydration", "FT-401A": "Metering and export",
           "FT-401B": "Metering and export", "V-501": "Metering and export", "T-601": "Liquids", "T-602": "Liquids",
           "T-603": "Liquids", "P-601A": "Liquids", "P-601B": "Liquids", "P-603": "Liquids", "V-701": "Relief",
           "FL-701": "Relief", "V-801": "Utilities", "X-901": "Utilities", "V-901": "Utilities", "V-902": "Utilities"}


def new_model(long_name, discipline):
    model = ifcopenshell.api.project.create_file(version=D.SCHEMA)
    model.header.file_description.description = ("ViewDefinition [ReferenceView]",)
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name=D.PROJECT)
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={"LongName": long_name,
                                                                                    "Phase": "FEED"})
    ifcopenshell.api.unit.assign_unit(model, length={"is_metric": True, "raw": "METERS"})
    model3d = ifcopenshell.api.context.add_context(model, context_type="Model")
    ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Body",
                                         target_view="MODEL_VIEW", parent=model3d)
    ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Axis",
                                         target_view="GRAPH_VIEW", parent=model3d)
    plan = ifcopenshell.api.context.add_context(model, context_type="Plan")
    ifcopenshell.api.context.add_context(model, context_type="Plan", context_identifier="Annotation",
                                         target_view="PLAN_VIEW", parent=plan)
    ifcopenshell.api.georeference.add_georeferencing(model)
    ifcopenshell.api.georeference.edit_georeferencing(
        model, projected_crs={"Name": "EPSG:25832", "Description": "ETRS89 / UTM zone 32N",
                              "GeodeticDatum": "ETRS89", "VerticalDatum": "DHHN2016"},
        coordinate_operation={"Eastings": D.ORIGIN[0], "Northings": D.ORIGIN[1], "OrthogonalHeight": D.ORIGIN[2],
                              "XAxisAbscissa": 1.0, "XAxisOrdinate": 0.0, "Scale": 1.0})
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name=D.SITE)
    site.RefElevation = D.ORIGIN[2]
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    place(model, site)
    facility = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFacility", name=D.PROJECT)
    facility.LongName = discipline
    ifcopenshell.api.aggregate.assign_object(model, products=[facility], relating_object=site)
    place(model, facility)
    for name in AREAS:
        part = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFacilityPartCommon", name=name, predefined_type="ABOVEGROUND")
        part.UsageType = "REGION"
        ifcopenshell.api.aggregate.assign_object(model, products=[part], relating_object=facility)
        place(model, part)
    return model


def area(model, name):
    return next(p for p in model.by_type("IfcFacilityPartCommon") if p.Name == name)


def body(model):
    return next(c for c in model.by_type("IfcGeometricRepresentationSubContext")
                if c.ContextIdentifier == "Body" and c.TargetView == "MODEL_VIEW")


def frame(z, x_hint=None):
    """An orthonormal frame whose Z is z."""
    z = np.array(z, float)
    z /= np.linalg.norm(z)
    if x_hint is not None:
        x = np.cross(np.array(x_hint, float), z)   # the hint is "up" for the frame: x is square to it
    elif abs(z[2]) > 0.9:
        x = np.array([1.0, 0.0, 0.0]) - z[0] * z   # vertical: x stays east, so an upright frame is the identity
    else:
        x = np.cross(np.array([0.0, 0.0, 1.0]), z)   # horizontal: x level, y up
    if np.linalg.norm(x) < 1e-9:
        x = np.cross(np.array([0.0, 1.0, 0.0]), z)
    x /= np.linalg.norm(x)
    return x, np.cross(z, x), z


def place(model, product, origin=(0.0, 0.0, 0.0), z_axis=(0.0, 0.0, 1.0), x_hint=None):
    matrix = np.eye(4)
    x, y, z = frame(z_axis, x_hint)
    matrix[:3, 0], matrix[:3, 1], matrix[:3, 2], matrix[:3, 3] = x, y, z, origin
    ifcopenshell.api.geometry.edit_object_placement(model, product=product, matrix=matrix, is_si=True)


def _point(model, p):
    return model.createIfcCartesianPoint([float(v) for v in p])


def _axis(model, origin, z, x=None):
    xx, _, zz = frame(z, x)
    return model.createIfcAxis2Placement3D(_point(model, origin), model.createIfcDirection([float(v) for v in zz]),
                                           model.createIfcDirection([float(v) for v in xx]))


def cylinder(model, origin, direction, diameter, length, inner=None):
    """A round solid of the given diameter from origin along direction (local coordinates)."""
    if inner:
        profile = model.createIfcCircleHollowProfileDef("AREA", None, None, diameter / 2, (diameter - inner) / 2)
    else:
        profile = model.createIfcCircleProfileDef("AREA", None, None, diameter / 2)
    return model.createIfcExtrudedAreaSolid(profile, _axis(model, origin, direction),
                                            model.createIfcDirection([0.0, 0.0, 1.0]), float(length))


def cuboid(model, centre_base, size):
    """A box (x, y, z) standing on centre_base, in local coordinates."""
    w, d, h = size
    profile = model.createIfcRectangleProfileDef("AREA", None, None, float(w), float(d))
    return model.createIfcExtrudedAreaSolid(profile, _axis(model, centre_base, (0, 0, 1)),
                                            model.createIfcDirection([0.0, 0.0, 1.0]), float(h))


def disk(model, points, radius, inner=None, arc=False):
    """A swept disk along a polyline, or along a three-point arc."""
    curve = model.createIfcIndexedPolyCurve(model.createIfcCartesianPointList3D([[float(v) for v in p] for p in points]),
                                            [model.createIfcArcIndex([1, 2, 3])] if arc else None, False)
    return model.createIfcSweptDiskSolid(curve, float(radius), float(inner) if inner else None, None, None)


def elbow(model, bend_radius, radius, inner=None):
    """A 90-degree elbow in its own coordinates: the pipe's section swept along a quarter circle of
    the bend radius, from the origin heading +X to (R, R, 0) heading +Y. The arc is trimmed by its
    end points, so it doesn't depend on the file's angle unit."""
    R = float(bend_radius)
    circle = model.createIfcCircle(_axis(model, (0.0, R, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)), R)
    arc = model.createIfcTrimmedCurve(circle, [_point(model, (0.0, 0.0, 0.0))], [_point(model, (R, R, 0.0))], True, "CARTESIAN")
    if inner:
        section = model.createIfcCircleHollowProfileDef("AREA", None, None, float(radius), float(radius - inner))
    else:
        section = model.createIfcCircleProfileDef("AREA", None, None, float(radius))
    return model.createIfcFixedReferenceSweptAreaSolid(section, None, arc, None, None, model.createIfcDirection([0.0, 0.0, 1.0]))


def type_representation(model, type_, items, kind="SweptSolid"):
    """Give a type its body, once: Bonsai maps it onto every occurrence the type is assigned to."""
    if type_.RepresentationMaps:
        return
    rep = model.createIfcShapeRepresentation(body(model), "Body", kind, items)
    ifcopenshell.api.geometry.assign_representation(model, product=type_, representation=rep)


def sphere_cap(model, centre, direction, diameter):
    """A vessel head, approximated by a short wide cylinder and a narrower one."""
    return [cylinder(model, centre, direction, diameter, diameter * 0.12),
            cylinder(model, np.array(centre) + np.array(direction) * diameter * 0.12, direction, diameter * 0.75,
                     diameter * 0.1)]   # 0.22 × the diameter deep in all


def represent(model, product, items):
    representation = model.createIfcShapeRepresentation(body(model), "Body", "SweptSolid" if all(
        i.is_a("IfcExtrudedAreaSolid") for i in items) else "AdvancedSweptSolid", items)
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=representation)


def element(model, ifc_class, name, container, predefined=None, type_=None, tag=None, description=None):
    userdefined = None
    if predefined and predefined not in ("NOTDEFINED",) and not _valid_enum(model, ifc_class, predefined):
        userdefined, predefined = predefined, "USERDEFINED"
    e = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name, predefined_type=predefined)
    if userdefined:
        e.ObjectType = userdefined
    if tag:
        e.Tag = tag
    if description:
        e.Description = description
    ifcopenshell.api.spatial.assign_container(model, products=[e], relating_structure=container)
    if type_ is not None:
        ifcopenshell.api.type.assign_type(model, related_objects=[e], relating_type=type_)
    return e


def _valid_enum(model, ifc_class, value):
    import ifcopenshell.ifcopenshell_wrapper as W
    schema = W.schema_by_name(model.schema_identifier)
    try:
        enum = schema.declaration_by_name(ifc_class + "TypeEnum")
    except Exception:
        return False
    return value in enum.enumeration_items()


def element_type(model, ifc_class, name, predefined="NOTDEFINED", psets=None):
    found = [t for t in model.by_type(ifc_class) if t.Name == name]
    if found:
        return found[0]
    userdefined = None
    occurrence = ifc_class[:-4]
    if predefined != "NOTDEFINED" and not _valid_enum(model, occurrence, predefined):
        userdefined, predefined = predefined, "USERDEFINED"
    t = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name, predefined_type=predefined)
    if userdefined:
        t.ElementType = userdefined
    for pset_name, properties in (psets or {}).items():
        pset = ifcopenshell.api.pset.add_pset(model, product=t, name=pset_name)
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties=properties)
    return t


def pset(model, product, name, properties):
    p = ifcopenshell.api.pset.add_pset(model, product=product, name=name)
    ifcopenshell.api.pset.edit_pset(model, pset=p, properties=properties)
    return p


def port(model, product, point, outward, flow, system_type="NOTDEFINED", name=None):
    """A port on product at the world point, facing outward (its local Z)."""
    p = ifcopenshell.api.system.add_port(model, element=product)
    p.FlowDirection = flow
    p.PredefinedType = "PIPE"
    p.SystemType = system_type
    if name:
        p.Name = name
    place(model, p, point, outward)
    return p


def join(model, source, sink):
    ifcopenshell.api.system.connect_port(model, port1=source, port2=sink, direction="SOURCE")


def material(model, name, category):
    found = [m for m in model.by_type("IfcMaterial") if m.Name == name]
    return found[0] if found else ifcopenshell.api.material.add_material(model, name=name, category=category)


def assign_material(model, products, mat):
    ifcopenshell.api.material.assign_material(model, products=products, material=mat)
