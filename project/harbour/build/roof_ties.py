"""The market hall's roof ties (BRIEF.md § 3 and § 4).

One tie per pair of HEA 200 rafters takes the roof's outward push, so the brick walls carry only its
weight. Two 40 mm bars run from gusset plates under the rafters to a turnbuckle in the middle, with
a rod up to the ridge beam that stops the tie sagging. Approved by the structural designer on
2026-12-24; the structural engineer's check of the sizes and connections is still to come.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.geometry

import definitions as D
import kit


def ties(model, gallery, x0, y0, slope, underside, ridge_underside):
    """`underside` is the rafter's lower face at the wall's outer face; it rises by `slope`."""
    body = kit.context(model, "Body", "MODEL_VIEW")
    level, end, foot = D.TIE_LEVEL, D.TIE_END, D.TIE_GUSSET_FOOT
    span, middle = D.FOOTPRINT_B[1], y0 + D.FOOTPRINT_B[1] / 2
    outer, length = D.TYPES_BY_NAME["TN-72"].size[0], D.TIE_TURNBUCKLE
    made = []
    for k in range(1, int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY)):
        x = x0 + k * D.WAREHOUSE_BAY
        bar = span / 2 - end - length / 2
        for side, start in (("south", y0 + end), ("north", middle + length / 2)):
            made.append(kit.member(model, "TR-40", gallery, (x, start, level), (-90, 0, 0), bar,
                                   name=f"Warehouse roof tie {k} {side}", predefined_type="MEMBER"))
        made.append(kit.member(model, "TN-72", gallery, (x, middle - length / 2, level), (-90, 0, 0), length,
                               name=f"Warehouse roof tie {k} turnbuckle", predefined_type="MEMBER"))
        foot_of_rod = level + outer / 2
        made.append(kit.member(model, "TR-24", gallery, (x, middle, foot_of_rod), (0, 0, 0), ridge_underside - foot_of_rod,
                               name=f"Warehouse roof tie {k} hanger", predefined_type="MEMBER"))
        for side, sign, wall in (("south", 1, y0), ("north", -1, y0 + span)):
            plate = kit._occurrence(model, "IfcPlate", "GP-20", gallery, f"Warehouse roof tie {k} gusset {side}",
                                    predefined_type="SHEET")
            t = D.thickness("GP-20")
            # Local x runs up the slope from the plate's outer edge, local y stands up, z is its thickness.
            kit.place(model, plate, x - sign * t / 2, wall + sign * foot, level - 0.06, direction=(0.0, sign))
            width, base = end - foot, level - 0.06
            outline = [(0.0, 0.0), (width, 0.0), (width, underside + slope * end - base), (0.0, underside + slope * foot - base)]
            points = model.createIfcCartesianPointList2D(outline + outline[:1])
            profile = model.createIfcArbitraryClosedProfileDef("AREA", "GP-20", model.createIfcIndexedPolyCurve(points))
            upright = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)),
                                                      model.createIfcDirection((0.0, -1.0, 0.0)), model.createIfcDirection((1.0, 0.0, 0.0)))
            solid = model.createIfcExtrudedAreaSolid(profile, upright, model.createIfcDirection((0.0, 0.0, 1.0)), t)
            ifcopenshell.api.geometry.assign_representation(
                model, product=plate, representation=model.createIfcShapeRepresentation(body, "Body", "SweptSolid", [solid]))
            made.append(plate)
    return made
