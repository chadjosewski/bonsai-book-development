"""Original loading doors and their glazed replacements, modelled in metres (Chapters 18, 45, 46).

Both street and yard use the same type. Local x runs along the host, y into the hall
and z up. The elevation drives the masonry subtraction, including the segmental head.
Licence: GPL-3.0-or-later.
"""
import json
import math

import ifcopenshell.api.feature as feature
import ifcopenshell.api.geometry as geometry
import ifcopenshell.api.material as material
import ifcopenshell.api.pset as pset
import ifcopenshell.api.style as style
import ifcopenshell.util.element as element
from ifcopenshell.util.placement import get_local_placement
from ifcopenshell.util.shape_builder import ShapeBuilder

import arched_windows
import definitions as D
import kit
import s06_openings as openings

OLD = "D-EX-360-315"
NEW = "D-360-315"
BAY = 7
CENTRE = D.ORIGIN_B[0] + (BAY - .5) * D.WAREHOUSE_BAY
SPRING = 2.62
TRANSOM = 2.35
PAIR = 2.0
FRAME = .065
SETBACK = .17


def make_type(model, existing):
    """Build a mapped body, a true-arc void profile and two plan swing arcs."""
    name = OLD if existing else NEW
    kind = kit.element_type(model, name)
    kind.PredefinedType = "DOOR"
    kind.OperationType = "DOUBLE_DOOR_SINGLE_SWING"
    width, height = D.TYPES_BY_NAME[name].size
    mid, rise = width / 2, height - SPRING
    radius = (mid**2 + rise**2) / (2 * rise)
    zc = height - radius
    b = ShapeBuilder(model)

    def head(x, offset=0.):
        return zc + math.sqrt((radius - offset)**2 - (x - mid)**2)

    def outline(inset, bottom, elevation=False):
        pts = [(inset, bottom), (width - inset, bottom), (width - inset, head(inset, inset)),
               (mid, height - inset), (inset, head(inset, inset))]
        if elevation:
            pts = [(x, 0., z) for x, z in pts]
        return b.polyline(pts, closed=True, arc_points=(3,))

    def sweep(profile, y, depth):
        return b.extrude(profile, depth, position=(0., y, 0.), **b.extrude_kwargs("Y"))

    def box(x, z, w, h, y=SETBACK, depth=.09):
        return sweep(b.rectangle((w, h), (x, z)), y, depth)

    # A continuous U-shaped jamb and arch lining. There is no strip across the threshold.
    spring_in = head(FRAME, FRAME)
    lining = b.polyline([(0., 0.), (0., SPRING), (mid, height), (width, SPRING), (width, 0.),
                         (width - FRAME, 0.), (width - FRAME, spring_in), (mid, height - FRAME),
                         (FRAME, spring_in), (FRAME, 0.)], closed=True, arc_points=(2, 7))
    steel = [sweep(lining, SETBACK, .09), box(FRAME, TRANSOM, width - 2 * FRAME, .10)]
    plan = []
    if existing:
        # Paired boarded loading leaves and a fixed boarded head below the original brick arch.
        timber = [sweep(outline(FRAME, TRANSOM + .10), SETBACK + .01, .07)]
        board = (width - 2 * FRAME) / 20
        for i in range(20):
            timber.append(box(FRAME + i * board + .002, .006, board - .004, TRANSOM - .01,
                              SETBACK + .01, .07))
        for side in (-1, 1):
            for z in (.3, 1.93):
                steel.append(box(mid + side * (mid - FRAME - .36) - .36, z, .72, .065, SETBACK, .01))
        parts = {"Framing": (steel, "Steel"), "Boarding": (timber, "Timber")}
        span = width - 2 * FRAME
    else:
        # Four lower lights. Only the two centre leaves swing. Two narrow fixed lights
        # remain on the jambs. The curved transom glass is independent of all four.
        span = PAIR
        left, right = mid - span / 2, mid + span / 2
        glass = [sweep(outline(FRAME, TRANSOM + .10), .211, .008)]
        for x in (left - FRAME, right):
            steel.append(box(x, 0., FRAME, TRANSOM))
        for x0, x1, moving in ((FRAME, left - FRAME, False), (left, mid, True),
                               (mid, right, True), (right + FRAME, width - FRAME, False)):
            edge, bottom = (.052, .105) if moving else (.021, .065)
            start, end = x0 + .003, x1 - .003
            steel.extend([box(start, .005, edge, TRANSOM - .01),
                          box(end - edge, .005, edge, TRANSOM - .01),
                          box(start + edge, .005, end - start - 2 * edge, bottom - .005),
                          box(start + edge, TRANSOM - .055, end - start - 2 * edge, .05)])
            glass.append(box(start + edge, bottom, end - start - 2 * edge, TRANSOM - .055 - bottom, .211, .008))
        # Vertical divisions continue to the inner arc, with heavier bars over the meeting stiles.
        for x in (.40, left, (left + mid) / 2, mid, (right + mid) / 2, right, width - .40):
            gauge = .046 if x in (left, mid, right) else .023
            z = min(head(x - gauge / 2, FRAME), head(x + gauge / 2, FRAME))
            for y in (.185, .219):
                steel.append(box(x - gauge / 2, TRANSOM + .10, gauge, z - TRANSOM - .10, y, .026))
        # Pull bars on both faces, with two short returns to the stiles.
        for side in (-1, 1):
            x = mid + side * .036
            for y, base in ((.100, .126), (.304, .260)):
                steel.append(box(x - .013, .83, .026, .52, y, .026))
                for z in (.875, 1.28):
                    steel.append(box(x - .010, z, .020, .020, base, .044))
        parts = {"Framing": (steel, "Market hall window steel"),
                 "Glazing": (glass, "Market hall window glass")}
        for x in (0., right):
            plan.append(b.rectangle((left, .09), (x, SETBACK)))
            plan.append(b.polyline([(x, .215), (x + left, .215)]))

    # Both walls run anticlockwise. Negative local y faces the exterior on each.
    leaf = span / 2
    for side in (-1, 1):
        hinge = mid + side * leaf
        plan.append(b.polyline([(hinge, SETBACK), (hinge, SETBACK - leaf)]))
        plan.append(b.polyline([(mid, SETBACK), (hinge - side * leaf / math.sqrt(2), SETBACK - leaf / math.sqrt(2)),
                                (hinge, SETBACK - leaf)], arc_points=(1,)))
    profile_ctx, body_ctx, plan_ctx = openings._contexts(model)
    body = b.get_representation(body_ctx, [item for items, _ in parts.values() for item in items])
    for rep in (b.get_representation(profile_ctx, [outline(0., 0., True)]), body,
                b.get_representation(plan_ctx, plan)):
        geometry.assign_representation(model, product=kind, representation=rep)
    mapping = next(m for m in kind.RepresentationMaps if m.MappedRepresentation == body)
    mats = {m.Name: m for m in model.by_type("IfcMaterial")}
    constituents = model.createIfcMaterialConstituentSet()
    for label, (items, mat_name) in parts.items():
        aspect = geometry.add_shape_aspect(model, name=label, items=items, representation=body,
                                           part_of_product=mapping)
        aspect.ProductDefinitional = False
        material.add_constituent(model, constituent_set=constituents, name=label, material=mats[mat_name])
        rgb = {"Framing": (.037, .048, .055), "Glazing": (.38, .66, .73), "Boarding": (.36, .19, .09)}[label]
        finish = arched_windows._surface(model, name + " " + label, rgb, .76 if label == "Glazing" else 0.)
        for item in items:
            style.assign_item_style(model, item=item, style=finish)
    material.assign_material(model, products=[kind], type="IfcMaterialConstituentSet", material=constituents)
    parameters = dict(width=width, height=height, spring=SPRING, radius=radius, transom=TRANSOM,
                      leaves=2, pair=span, sidelights=0 if existing else 2, head_lights=0 if existing else 8)
    pset.edit_pset(model, pset=pset.add_pset(model, product=kind, name="KMU_CustomPart"),
                   properties={"Generator": "hall_entrances.py", "Parameters": json.dumps(parameters, sort_keys=True)})
    openings._common(model, kind, "Pset_DoorCommon", True)
    return kind


def add_loading_doors(model, hall, walls):
    kind, maps = make_type(model, True), {}
    return [openings._fill(model, hall, walls[side, "ground"], kind, maps, (CENTRE, y),
                           "Warehouse loading door " + side)
            for side, y in (("south", D.ORIGIN_B[1]), ("north", D.ORIGIN_B[1] + D.FOOTPRINT_B[1]))]


def glaze(model, hall, old):
    """Detach the loading leaves without deleting or moving either surveyed opening."""
    kind = make_type(model, False)
    replacements = []
    if len(old) != 2:
        raise ValueError("Expected the street and yard loading doors from the survey")
    for door in old:
        opening = door.FillsVoids[0].RelatingOpeningElement
        placement = get_local_placement(door.ObjectPlacement)
        feature.remove_filling(model, element=door)
        geometry.edit_object_placement(model, product=door, matrix=placement)
        side = door.Name.split()[-1]
        entry = openings._filling(model, hall, kind, "Market hall entrance " + side)
        entry.ObjectPlacement = model.createIfcLocalPlacement(opening.ObjectPlacement, openings._axis(model, (0., 0., 0.)))
        feature.add_filling(model, opening=opening, element=entry)
        replacements.append(entry)
    return replacements
