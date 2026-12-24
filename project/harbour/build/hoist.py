"""Illustrative machine-room-less traction equipment in the lift's local coordinates.

All parts belong to the rated IfcTransportElement. Profile names identify individual
items on inspection without turning the rope set into extra scheduled lifts. Dimensions
describe the book's static coordination study. Supplier design and clearances are open.
Licence: GPL-3.0-or-later.
"""
import math

import ifcopenshell.api.pset as psets
import ifcopenshell.api.style as styles
from ifcopenshell.util.shape_builder import ShapeBuilder

from arched_windows import _surface


def add_hoist(model, lift, bottom, top, *, hall=False):
    """Place one machine, car hitch, suspended return weight and governor at the parked car."""
    body, = [r for r in lift.Representation.Representations if r.RepresentationIdentifier == "Body"]
    if any((s.SweptArea.ProfileName or "").startswith("MRL ") for s in body.Items):
        raise ValueError(f"Hoist already present on {lift.Name}")
    builder = ShapeBuilder(model)
    solids = []
    finishes = {}
    palette = {"Frame": (.105, .135, .155), "Machined": (.58, .63, .66),
               "Drive": (.055, .24, .29), "Brake": (.64, .215, .045)}
    existing = {style.Name: style for style in model.by_type("IfcSurfaceStyle")}

    def item(name, solid, finish):
        solid.SweptArea.ProfileName = "MRL " + name
        if finish not in finishes:
            label = "Lift " + finish
            finishes[finish] = existing.get(label) or _surface(model, label, palette[finish])
        styles.assign_item_style(model, item=solid, style=finishes[finish])
        solids.append(solid)

    def box(name, cx, cy, z, width, depth, height, finish="Frame"):
        outline = builder.rectangle((width, depth), (cx - width / 2, cy - depth / 2))
        item(name, builder.extrude(outline, height, position=(0., 0., z)), finish)

    def vertical(name, px, py, start, stop, radius, finish="Machined"):
        item(name, builder.extrude(builder.circle(radius=radius), stop - start, position=(px, py, start)), finish)

    def across(name, px, py, pz, width, profile, finish):
        solid = builder.extrude(profile, width, position=(px - width / 2, py, pz),
                                position_z_axis=(1., 0., 0.), position_x_axis=(0., 1., 0.))
        item(name, solid, finish)

    def wheel(name, px, py, pz, width, radius, finish="Machined"):
        across(name, px, py, pz, width, builder.circle(radius=radius), finish)

    def wrap(name, px, py, pz, radius, thickness, start, stop, finish="Machined"):
        # The ropes follow the sheave grooves. Local profile axes are Y and Z.
        angles = [start + n * (stop - start) / 24 for n in range(25)]
        points = [(r * math.cos(a), r * math.sin(a))
                  for r, arc in ((radius + thickness, angles), (radius - thickness, reversed(angles)))
                  for a in arc]
        across(name, px, py, pz, thickness * 2, builder.polyline(points, closed=True), finish)

    # The glazed car opens west. Return its ropes down the south side. The two
    # apartment cars open south and carry their counterweights behind the car.
    x, car, weight = (.76, 1.05, .19) if hall else (0., 0., 1.035)
    direction = -1 if hall else 1
    pitch = .15
    drive = weight - direction * pitch
    divert = car + direction * pitch
    axis = top + (3.40 if hall else 2.68)
    car_roof = bottom + (2.25 if hall else 2.30)
    rail_y = 1.05 if hall else 0.
    span_y = 1.94 if hall else 2.50
    for offset in (-.55, -.165, .14):
        box("head beam", x + offset, rail_y, axis - .282, .07, span_y, .07)
    for py, name in ((drive, "traction sheave"), (divert, "diverting sheave")):
        wheel(name, x, py, axis, .14, pitch - .007)
        for offset in (-.073, .073):
            wheel(name + " rim", x + offset, py, axis, .006, pitch + .012, "Frame")
        for offset in (-.165, .14):
            box("shaft pedestal", x + offset, py, axis - .212, .065, .098, .212)
            wheel("bearing", x + offset, py, axis, .065, .052, "Drive")
        wheel("shaft", x, py, axis, .36, .031)
    wheel("gearless motor", x - .425, drive, axis, .31, .177, "Drive")
    for offset in (-.54, -.49, -.44, -.39, -.34, -.29):
        wheel("motor cooling fin", x + offset, drive, axis, .012, .191, "Drive")
    wheel("brake disc", x - .221, drive, axis, .024, .137)
    wheel("motor coupling", x - .224, drive, axis, .094, .063, "Frame")
    for side in (-1, 1):
        box("brake caliper", x - .224, drive + side * .126, axis - .041, .063, .053, .082, "Brake")
    box("motor bed", x - .42, drive, axis - .212, .345, .26, .05)

    # Car crosshead, shoes and counterweight frame. The stops stay where they
    # were. At the lower landing the weight is high on its dedicated guides.
    if hall:
        box("car crosshead", x, car, car_roof, .16, 1.36, .095)
        for y in (.38, 1.72):
            box("car guide shoe", .90, y, car_roof, .25, .06, .08)
    else:
        box("car crosshead", x, car, car_roof, 2.16, .14, .075)
        for sx in (-1.09, 1.09):
            box("car guide shoe", sx, car, car_roof, .04, .12, .07)
    hitch = car_roof + (.095 if hall else .075)
    width = .64 if hall else .98
    foot = top + .37
    crown = foot + 1.48
    for sign in (-1, 1):
        edge = x + sign * width / 2
        box("counterweight rail", edge + sign * .05, weight, bottom, .036, .074, axis - bottom - .29)
        box("counterweight stile", edge, weight, foot, .044, .14, 1.48)
        for z in (foot + .05, crown - .15):
            box("counterweight shoe", edge + sign * .027, weight, z, .026, .115, .10, "Machined")
    for z in (foot, crown - .07):
        box("counterweight crossbar", x, weight, z, width - .044, .14, .07)
    for i in range(12):
        box("counterweight filler", x, weight, foot + .074 + i * .111, width - .044, .118, .106, "Machined")

    for strand, offset in enumerate((-.045, -.015, .015, .045), 1):
        px = x + offset
        for py, z, leg in ((car, hitch, "car"), (weight, crown, "return")):
            vertical("rope socket", px, py, z, z + .05, .013, "Brake")
            vertical(f"rope {strand} {leg}", px, py, z + .05, axis, .007)
        wrap(f"rope {strand} turn", px, divert, axis, pitch, .007, math.pi if direction > 0 else 0., math.pi / 2)
        box(f"rope {strand} crossover", px, (drive + divert) / 2, axis + pitch - .007,
            .014, abs(drive - divert), .014, "Machined")
        wrap(f"rope {strand} wrap", px, drive, axis, pitch, .007, math.pi / 2, 0. if direction > 0 else math.pi)

    # Separate overspeed governor loop with a tensioning pulley at the foot.
    gx, gy = (1.32, 1.765) if hall else (-1.14, -.47)
    lower, radius = bottom + .15, .078
    for z, name, a in ((axis, "governor", 0.), (lower, "tension pulley", math.pi)):
        wheel(name, gx, gy, z, .043, radius - .005, "Brake")
        wheel("governor axle", gx, gy, z, .11, .019)
        wrap("governor loop", gx, gy, z, radius, .005, a, a + math.pi, "Frame")
        box("governor support", gx + (.045 if hall else -.045), gy, z - .04,
            .03 if hall else .13, .08, .08)
    if hall:
        for z in (axis, lower):
            box("governor bracket", gx + .045, (gy + 2.02) / 2, z - .03, .03, 2.02 - gy, .06)
        box("safety linkage", gx, 1.625, car_roof, .066, .145, .043, "Brake")
    else:
        box("safety linkage", -1.056, gy + radius, car_roof, .18, .044, .043, "Brake")
    for py in (gy - radius, gy + radius):
        vertical("governor rope", gx, py, lower, axis, .005, "Frame")

    body.Items = tuple(body.Items) + tuple(solids)
    data, = [rel.RelatingPropertyDefinition for rel in lift.IsDefinedBy
             if rel.is_a("IfcRelDefinesByProperties") and rel.RelatingPropertyDefinition.Name == "KMU_Lift"]
    psets.edit_pset(model, pset=data, properties={
        "Drive": "Machine-room-less gearless traction", "Suspension": "1:1, four illustrated ropes",
        "CounterweightSide": "South" if hall else "North",
        "EquipmentScope": "Static coordination study. Supplier design and clearances pending.",
    })


def equip_checkpoint(model):
    """Detail a copy just before writing. Keep existing STEP references in later issues."""
    import ifcopenshell
    from ifcopenshell.util.element import get_psets
    from ifcopenshell.util.placement import get_local_placement
    import definitions

    if not model.by_type("IfcTransportElement"):
        return model
    detailed = ifcopenshell.file.from_string(model.to_string())
    for lift in detailed.by_type("IfcTransportElement"):
        hall = lift.Name == "Market hall lift"
        levels = definitions.STOREYS_B if hall else definitions.STOREYS_A
        heights = {level.name: level.elevation for level in levels}
        stops = get_psets(lift)["KMU_Lift"]["Stops"].split(", ")
        origin = get_local_placement(lift.ObjectPlacement)[2, 3]
        add_hoist(detailed, lift, round(heights[stops[0]] - origin, 6), heights[stops[-1]] - origin, hall=hall)
    return detailed
