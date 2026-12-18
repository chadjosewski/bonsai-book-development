"""ARC, step 20: annotation across the set (BRIEF.md § 9).

On every plan: a tag on each marked door and window of its storey, reading the element's mark
({{Tag}}) inside the door or window symbol, and a tag on each space with its number, use and area.
On the Level 4 plan, a callout to Detail 1. On the site plan: spot levels at the two entrances
with their height above sea level, and a revision cloud round the cycle stands, which this step
increases from 8 to 12 for revision P02 (the client's comment C-07). Chapter 60 does this with Bulk
Tag, Copy To Drawing and the Annotation tool.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.shape
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402
import kit  # noqa: E402

CHECKPOINT = "ARC-20-annotation"
OFFSET = 0.052                       # annotations sit just in front of the camera's cut plane
TAG = {"Newline_At": 0}
NEW_STANDS = [(57.0 + 3.0 + 1.2 * i, -1.6) for i in range(8, 12)]
DATUM = 107.5                        # ±0.00 above sea level, DHHN2016 (Chapter 44)


def _at(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def _centre(settings, element):
    verts = ifcopenshell.util.shape.get_vertices(ifcopenshell.geom.create_shape(settings, element).geometry)
    return verts.mean(axis=0)


def build(model):
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    plan_context = drawings.context(model, "Plan", "PLAN_VIEW")
    storeys = {s.Name: s for s in model.by_type("IfcBuildingStorey")}

    for camera in model.by_type("IfcAnnotation"):
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing") or {}
        if camera.ObjectType != "DRAWING" or pset.get("TargetView") != "PLAN_VIEW" or camera.Name == "SITE PLAN":
            continue
        z = float(drawings._matrix(camera)[2][3]) - OFFSET
        storey = next(s for s in storeys.values() if f" {s.Name.upper()} PLAN" in camera.Name)
        # Contained elements and their parts: the entrance doors are parts of the curtain walls.
        contained = ifcopenshell.util.element.get_decomposition(storey)
        for element in contained:
            if element.is_a() not in ("IfcDoor", "IfcWindow") or not element.Tag:
                continue
            x, y, _ = _centre(settings, element)
            symbol = "door-tag" if element.is_a("IfcDoor") else "window-tag"
            drawings.add_annotation(model, camera, "TEXT", _at(x, y, z), plan_context,
                                    [drawings.text_literal(model, "{{Tag}}")], product=element,
                                    properties={**TAG, "Symbol": symbol})
        for space in (o for rel in storey.IsDecomposedBy for o in rel.RelatedObjects if o.is_a("IfcSpace")):
            x, y, _ = _centre(settings, space)
            drawings.add_annotation(model, camera, "TEXT", _at(x, y, z), plan_context, [
                drawings.text_literal(model, "{{Name}} {{LongName}}"),
                drawings.text_literal(model, '``concat(round({{Qto_SpaceBaseQuantities.NetFloorArea}}, 0.1), " m²")``'),
            ], product=space, properties={**TAG, "Classes": "large"})

    level4 = drawings.camera(model, "A LEVEL 4 PLAN")
    z4 = float(drawings._matrix(level4)[2][3]) - OFFSET
    callout = drawings.add_annotation(model, level4, "TEXT", _at(20.0, -2.6, z4), plan_context,
                                      [drawings.text_literal(model, "1"), drawings.text_literal(model, "A-501")],
                                      properties={**TAG, "Symbol": "circle-tag"})
    callout.Description = "Detail 1, balcony edge"

    # Revision P02: four more cycle stands, from the manufacturer's type already in the model.
    site = model.by_type("IfcSite")[0]
    stand_type = next(t for t in model.by_type("IfcFurnitureType") if t.Name == "Velo 2")
    for n, (x, y) in enumerate(NEW_STANDS, start=9):
        stand = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurniture", name=f"Cycle stand {n}",
                                                    predefined_type="USERDEFINED")
        stand.ObjectType = "BICYCLE_STAND"
        ifcopenshell.api.spatial.assign_container(model, products=[stand], relating_structure=site)
        kit.place(model, stand, x, y, 0.0, (0.0, 1.0))
        ifcopenshell.api.type.assign_type(model, related_objects=[stand], relating_type=stand_type)
        kit.status(model, [stand], "NEW")

    site_plan = drawings.camera(model, "SITE PLAN")
    zs = float(drawings._matrix(site_plan)[2][3]) - OFFSET
    cloud = drawings.add_annotation(model, site_plan, "REVISION_CLOUD", _at(0.0, 0.0, zs), plan_context, [
        drawings.curve_set(model, [(59.0, -3.2), (74.0, -3.2), (74.0, -0.2), (59.0, -0.2), (59.0, -3.2)])])
    cloud.Description = "P02"
    for x, y, name in ((10.6, -0.4, "Entrance, office lobby"), (36.6, -0.4, "Entrance, apartment lobby")):
        level = drawings.add_annotation(model, site_plan, "PLAN_LEVEL", _at(x, y, 0.0), plan_context,
                                        [drawings.curve_set(model, [(0.0, 0.0), (1.5, -1.5)])])
        level.Description = f"{DATUM:.2f} NHN"
        level.Name = name
    return model
