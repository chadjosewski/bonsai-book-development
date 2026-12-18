"""Shared helpers for the consultants' models (BRIEF.md § 7): each is its own IFC file, with the
project's georeferencing, buildings and storeys, built by its own step in project/harbour-<code>/.

Licence: GPL-3.0-or-later.
"""
import math
import pathlib

import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.owner
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.api.unit

import definitions as D
import kit
import s01_setup

HARBOUR = pathlib.Path(__file__).resolve().parent.parent


def new_model(long_name, phase="Design"):
    """An empty model with the project's units, contexts, georeferencing, site, buildings and storeys."""
    model = ifcopenshell.api.project.create_file(version=D.SCHEMA)
    model.header.file_description.description = (f"ViewDefinition [{D.MVD}]",)
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name=D.PROJECT)
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={"LongName": long_name, "Phase": phase})
    ifcopenshell.api.unit.assign_unit(model, units=[
        ifcopenshell.api.unit.add_si_unit(model, unit_type=t) for t in ("LENGTHUNIT", "AREAUNIT", "VOLUMEUNIT")])
    kit.contexts(model)
    s01_setup._georeference(model)
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Rheinhafen Quarter")
    site.RefElevation = D.ORIGIN[2]
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    kit.place(model, site)
    for name, origin, storeys in (("Building A", (0.0, 0.0), D.STOREYS_A), ("Building B", D.ORIGIN_B, D.STOREYS_B)):
        building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name=name)
        ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
        kit.place(model, building, *origin)
        for spec in storeys:
            storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name=spec.name)
            storey.Elevation = spec.elevation
            ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)
            kit.place(model, storey, origin[0], origin[1], spec.elevation)
    return model


def storey(model, name):
    return next(s for s in model.by_type("IfcBuildingStorey") if s.Name == name)


def element_type(model, ifc_class, name, predefined_type="NOTDEFINED"):
    found = [t for t in model.by_type(ifc_class) if t.Name == name]
    if found:
        return found[0]
    return ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name, predefined_type=predefined_type)


def _profile(size):
    """A rectangle (w, h) or a circle (d,), centred, as a closed outline."""
    if len(size) == 1:
        r = size[0] / 2
        return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
    w, h = size
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def segment(model, ifc_class, type_, container, start, end, size, name, predefined_type=None):
    """A straight run (duct, pipe, cable tray) from start to end, with a rectangular (w, h) or
    round (d,) section, extruded along the run."""
    start, end = np.array(start, float), np.array(end, float)
    axis = end - start
    length = float(np.linalg.norm(axis))
    z = axis / length
    up = np.array([0.0, 0.0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name,
                                                  predefined_type=predefined_type)
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
    matrix = np.eye(4)
    matrix[:3, 0], matrix[:3, 1], matrix[:3, 2], matrix[:3, 3] = x, y, z, start
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)
    ifcopenshell.api.geometry.assign_representation(model, product=element,
                                                    representation=kit.extrusion(model, _profile(size), length))
    if type_ is not None:
        ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=type_)
    return element


def box(model, ifc_class, type_, container, centre, size, name, predefined_type=None):
    """A box (w, d, h) standing on centre's z, centred in plan."""
    x, y, z = centre
    w, d, h = size
    element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name, predefined_type=predefined_type)
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
    kit.place(model, element, x, y, z)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=kit.extrusion(
        model, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], h))
    if type_ is not None:
        ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=type_)
    return element
