"""GEO, step 1: the site investigation's boreholes, from its AGS file, as IFC4X3 (Chapter 94).

The geotechnical consultant delivers an AGS4 file: where each borehole is (LOCA), the strata it
found (GEOL) and where it struck water (WSTK). This step reads it and writes a model of its own:
each borehole an IfcBorehole at its collar, aggregating one IfcGeotechnicalStratum per stratum,
a 200 mm cylinder from its top to its base, with the groundwater depth on the borehole. Same
georeferencing as the building models, so the boreholes stand where they were drilled.

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.unit
import ifcopenshell.util.geolocation

import definitions as D
import s01_setup

CHECKPOINT = "GEO-01-boreholes"
AGS = HERE.parent / "survey" / "RHQ-SI-boreholes.ags"
DIAMETER = 0.2


def read_ags(path):
    """An AGS4 file as {group: [row, ...]}, each row a dict by heading. AGS4 is CSV with every
    line tagged GROUP, HEADING, UNIT, TYPE or DATA."""
    groups, group, headings = {}, None, []
    with open(path, newline="", encoding="utf-8") as stream:
        for line in csv.reader(stream):
            if not line:
                continue
            tag, values = line[0], line[1:]
            if tag == "GROUP":
                group = values[0]
                groups[group] = []
            elif tag == "HEADING":
                headings = values
            elif tag == "DATA":
                groups[group].append(dict(zip(headings, values)))
    return groups


def build(model):
    ags = read_ags(AGS)
    model = ifcopenshell.api.project.create_file(version="IFC4X3_ADD2")
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name="Rheinhafen Quarter")
    ifcopenshell.api.unit.assign_unit(model, length={"is_metric": True, "raw": "METERS"})
    model3d = ifcopenshell.api.context.add_context(model, context_type="Model")
    body = ifcopenshell.api.context.add_context(model, context_type="Model", context_identifier="Body",
                                                target_view="MODEL_VIEW", parent=model3d)
    s01_setup._georeference(model)
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Rheinhafen Quarter")
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    abscissa, ordinate = D.map_x_axis()

    for hole in ags["LOCA"]:
        # Map coordinates and height above sea level, into the project's coordinates.
        x, y, z = ifcopenshell.util.geolocation.enh2xyz(
            float(hole["LOCA_NATE"]), float(hole["LOCA_NATN"]), float(hole["LOCA_GL"]),
            D.ORIGIN[0], D.ORIGIN[1], D.ORIGIN[2], abscissa, ordinate)
        borehole = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBorehole", name=hole["LOCA_ID"])
        borehole.Description = f"Cable percussion, drilled {hole['LOCA_STAR']}, to {hole['LOCA_FDEP']} m"
        ifcopenshell.api.spatial.assign_container(model, products=[borehole], relating_structure=site)
        ifcopenshell.api.geometry.edit_object_placement(model, product=borehole, matrix=_at(x, y, z))
        water = [w for w in ags.get("WSTK", []) if w["LOCA_ID"] == hole["LOCA_ID"]]
        pset = ifcopenshell.api.pset.add_pset(model, product=borehole, name="Pset_BoreholeCommon")
        if water:
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"GroundwaterDepth": float(water[0]["WSTK_DEP"])})

        strata = []
        for layer in (g for g in ags["GEOL"] if g["LOCA_ID"] == hole["LOCA_ID"]):
            top, base = float(layer["GEOL_TOP"]), float(layer["GEOL_BASE"])
            stratum = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGeotechnicalStratum",
                                                          name=f"{hole['LOCA_ID']} {layer['GEOL_GEOL'].title()}",
                                                          predefined_type="SOLID")
            stratum.Description, stratum.Tag = layer["GEOL_DESC"], layer["GEOL_LEG"]
            ifcopenshell.api.spatial.assign_container(model, products=[stratum], relating_structure=site)
            ifcopenshell.api.geometry.edit_object_placement(model, product=stratum, matrix=_at(x, y, z - base))
            solid = model.createIfcExtrudedAreaSolid(
                model.createIfcCircleProfileDef("AREA", None, None, DIAMETER / 2),
                model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0))),
                model.createIfcDirection((0.0, 0.0, 1.0)), base - top)
            ifcopenshell.api.geometry.assign_representation(model, product=stratum, representation=model.createIfcShapeRepresentation(
                body, "Body", "SweptSolid", [solid]))
            quantities = ifcopenshell.api.pset.add_qto(model, product=stratum, name="Qto_LinearStratumBaseQuantities")
            ifcopenshell.api.pset.edit_qto(model, qto=quantities, properties={"Length": base - top, "Diameter": DIAMETER})
            strata.append(stratum)
        ifcopenshell.api.aggregate.assign_object(model, products=strata, relating_object=borehole)
    return model


def _at(x, y, z):
    import numpy as np
    matrix = np.eye(4)
    matrix[:3, 3] = (x, y, z)
    return matrix
