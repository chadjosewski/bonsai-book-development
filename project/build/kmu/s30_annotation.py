"""Chapter 30: annotation. On the ground floor plan: three dimension strings, a stair arrow, tags on
the door, two windows and the shop space, and the section line and elevation marker tidied. On the
south elevation and east section: grid and level lines shortened to the building, as you would by
dragging their ends in Edit Mode."""
import sys
import pathlib

import ifcopenshell.util.placement

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import drawings  # noqa: E402

CHECKPOINT = "30-annotation"

# Where this step deliberately differs from v1's checkpoint (build_project.py --compare accepts
# these differences here and in every later checkpoint).
V1_CORRECTIONS = [
    ('"ObjectType": "STAIR_ARROW"',
     "v1 saved the stair arrow unrotated, pointing north out of the building; its screenshots, taken "
     "before saving, show it turned to run west down the flight, which this checkpoint does"),
]

PLAN_Z = 1.548          # the plan's annotation plane: 1.6 m cut, less Bonsai's 52 mm offset
CURSOR_Z = 0.6          # dimensions are drawn at the 3D cursor's height

# Dimension strings, in the plan's 2D annotation space (origin at the drawing centre, X 9 m Y 6 m).
DIMENSIONS = [
    ((9.0, 5.7, CURSOR_Z), [(-9.0, -9.8), (9.0, -9.8)]),                              # overall length
    ((9.0, 5.8, CURSOR_Z), [(-9.0, -8.8), (-3.0, -8.8), (3.0, -8.8), (9.0, -8.8)]),     # grid bays
    ((9.0, 6.0, CURSOR_Z), [(-11.8, -6.0), (-11.8, 0.0), (-11.8, 6.0)]),               # grid A–C
]
TAG = {"Newline_At": 0}
TAGS = [  # (product class, product origin, annotation location, symbol)
    ("IfcDoor", (8.1, 0.0, 0.0), (9.0, -1.3, PLAN_Z), "door-tag"),
    ("IfcWindow", (2.0, 0.0, 0.5), (3.2, -1.3, PLAN_Z), "window-tag"),
    ("IfcWindow", (13.6, 0.0, 0.5), (14.8, -1.3, PLAN_Z), "window-tag"),
]
ELEVATION_TRIM = (-6.4, 7.4)    # grid and section lines: from below ground to above the parapet
SECTION_LEVEL_X = 8.5           # level lines in the east section: ±8.5 m
ELEVATION_LEVEL_X = (11.5, -10.5)


def build(model):
    plan = drawings.camera(model, "GROUND FLOOR PLAN")
    elevation = drawings.camera(model, "SOUTH ELEVATION")
    section = drawings.camera(model, "EAST SECTION")
    plan_context = drawings.context(model, "Plan", "PLAN_VIEW")
    level_context = drawings.context(model, "Model", "MODEL_VIEW")

    for location, points in DIMENSIONS:
        drawings.add_annotation(model, plan, "DIMENSION", _at(location), plan_context, [drawings.curve_set(model, points)])

    flight = next(f for f in model.by_type("IfcStairFlight") if f.Name == "ST01")
    arrow = _at((17.3, 11.06, PLAN_Z))
    arrow[:3, :2] = [[0.0, -1.0], [1.0, 0.0], [0.0, 0.0]]   # turned 90°: the arrow runs west, down the flight
    drawings.add_annotation(model, plan, "STAIR_ARROW", arrow, plan_context,
                            [drawings.curve_set(model, [(0.0, 0.0), (0.0, 5.5)])], product=flight)

    for ifc_class, origin, location, symbol in TAGS:
        drawings.add_annotation(model, plan, "TEXT", _at(location), plan_context,
                                [drawings.text_literal(model, "{{type.Name}}")],
                                product=_element_at(model, ifc_class, origin), properties={**TAG, "Symbol": symbol})
    shop = next(s for s in model.by_type("IfcSpace") if s.Name == "0.01")
    drawings.add_annotation(model, plan, "TEXT", _at((9.0, 3.4, PLAN_Z)), plan_context, [
        drawings.text_literal(model, "{{Name}} {{LongName}}"),
        drawings.text_literal(model, '``concat(round({{Qto_SpaceBaseQuantities.NetFloorArea}}, 0.1), " m²")``'),
    ], product=shop, properties={**TAG, "Classes": "large"})

    # Tidy the plan: shorten the section line to the building, move the elevation marker clear.
    drawings.replace_shape(model, drawings.find(plan, "SECTION"), plan_context,
                           [drawings.curve_set(model, [(7.4, 7.4), (7.4, -7.4)], line_index=True)])
    drawings.move(model, drawings.find(plan, "ELEVATION"), (20.5, -2.5, 0.0))

    # Shorten grid, section and level lines on the elevation and the section.
    for camera, view in ((elevation, "ELEVATION_VIEW"), (section, "SECTION_VIEW")):
        ctx = drawings.context(model, "Model", view)
        for element in drawings.drawing_group(camera).IsGroupedBy[0].RelatedObjects:
            if not element.is_a("IfcAnnotation") or element.ObjectType not in ("GRID", "SECTION", "SECTION_LEVEL"):
                continue
            (x0, y0, z0), (x1, y1, z1) = _points(element)
            if element.ObjectType == "SECTION_LEVEL":
                xa, xb = (SECTION_LEVEL_X, -SECTION_LEVEL_X) if camera is section else ELEVATION_LEVEL_X
                drawings.replace_shape(model, element, level_context,
                                       [drawings.curve_set(model, [(xa, y0, 0.0), (xb, y1, 0.0)])])
            else:
                lo, hi = ELEVATION_TRIM
                drawings.replace_shape(model, element, ctx,
                                       [drawings.curve_set(model, [(x0, lo, z0), (x1, hi, z1)], line_index=True)])
    return model


def _at(location):
    m = drawings.np.eye(4)
    m[:3, 3] = location
    return m


def _points(annotation):
    for representation in annotation.Representation.Representations:
        for item in representation.Items:
            curve = item.Elements[0] if item.is_a("IfcGeometricCurveSet") else item
            return curve.Points.CoordList


def _element_at(model, ifc_class, origin):
    for element in model.by_type(ifc_class):
        m = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
        if all(abs(float(m[i][3]) - origin[i]) < 1e-3 for i in range(3)):
            return element
    raise KeyError((ifc_class, origin))
