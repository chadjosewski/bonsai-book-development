"""Circulation at the Quarter. Dimensions in metres, all geometry in the IFC.

The hall's stringers, treads, rails and glazed lift share the retained gallery edge. Building A uses one lift per core, with landing equipment at every stop.
Licence: GPL-3.0-or-later.
"""
import math

import ifcopenshell.api.geometry as geometry
import ifcopenshell.api.material as material
import ifcopenshell.api.pset as pset
import ifcopenshell.api.root as root
import ifcopenshell.api.spatial as spatial
import ifcopenshell.api.style as style
from ifcopenshell.util.shape_builder import ShapeBuilder

from arched_windows import _surface
import kit


class Assembly:
    """One product with individually styled swept solids, in its local coordinates."""
    def __init__(self, model, product):
        self.model, self.product = model, product
        self.builder = ShapeBuilder(model)
        self.solids = []
        self.finishes = {}

    def add(self, solid, finish="Steel"):
        if finish not in self.finishes:
            colour, transparency = {"Aluminium": ((.51, .55, .58), 0.), "Glass": ((.38, .62, .71), .75),
                                    "Steel": ((.08, .105, .12), 0.)}[finish]
            name = f"Circulation {finish}"
            surface = next((s for s in self.model.by_type("IfcSurfaceStyle") if s.Name == name), None)
            self.finishes[finish] = surface or _surface(self.model, name, colour, transparency)
        style.assign_item_style(self.model, item=solid, style=self.finishes[finish])
        self.solids.append(solid)

    def box(self, x, y, z, width, depth, height, finish="Steel"):
        rect = self.builder.rectangle((width, depth), (x, y))
        self.add(self.builder.extrude(rect, height, position=(0., 0., z)), finish)

    def rail(self, a, b, size=.05, depth=.05):
        dx, dy, dz = (end - start for start, end in zip(a, b))
        length = math.hypot(dx, dy, dz)
        section = self.builder.rectangle((size, depth), (-size / 2, -depth / 2))
        self.add(self.builder.extrude(section, length, position=a,
                                      position_z_axis=(dx / length, dy / length, dz / length),
                                      position_x_axis=(0., 1., 0.) if dx else (1., 0., 0.)))

    def finish(self):
        m = self.model
        body = self.builder.get_representation(kit.context(m, "Body", "MODEL_VIEW"), self.solids)
        geometry.assign_representation(m, product=self.product, representation=body)
        materials = {mat.Name: mat for mat in m.by_type("IfcMaterial")}
        if len(self.finishes) == 1:
            material.assign_material(m, products=[self.product], material=materials[next(iter(self.finishes))])
        else:
            parts = m.createIfcMaterialConstituentSet()
            for name in self.finishes:
                material.add_constituent(m, constituent_set=parts, name=name, material=materials[name])
            material.assign_material(m, products=[self.product], type="IfcMaterialConstituentSet", material=parts)
        return self.product


def _lift_properties(model, obj, *, people, kg, clear, landing):
    """The rated load is in kilograms. Width, depth and height are clear dimensions in metres."""
    width, depth, height = clear
    for name, values in (
        ("Pset_TransportElementCommon", {"CapacityPeople": people, "CapacityWeight": float(kg)}),
        ("Pset_TransportElementElevator", {"ClearWidth": width, "ClearDepth": depth, "ClearHeight": height}),
        ("KMU_Lift", {**landing, "DesignStage": "Supplier review required"}),
    ):
        props = pset.add_pset(model, product=obj, name=name)
        pset.edit_pset(model, pset=props, properties=values)
        if name == "Pset_TransportElementCommon":
            # This project defaults only the length, area and volume units.
            mass = next(prop for prop in props.HasProperties if prop.Name == "CapacityWeight")
            mass.Unit = model.createIfcSIUnit(None, "MASSUNIT", "KILO", "GRAM")


def core_lift(model, short, storeys, shaft_walls, cx, sy, shaft_size):
    """The south shaft wall faces the core lobby. Keep the car in B1 and open every stop."""
    lift = root.create_entity(model, ifc_class="IfcTransportElement", name=f"{short} core lift",
                              predefined_type="ELEVATOR")
    base = storeys[0].elevation
    spatial.assign_container(model, products=[lift], relating_structure=kit.storey(model, "B1"))
    kit.place(model, lift, cx, sy + 1.25, base + 1.15)
    car = Assembly(model, lift)
    # A 2.10 × 1.60 × 2.30 car, with a centre-opening front and guide rails.
    for z in (-1.15, 1.10):
        car.box(-1.05, -.80, z, 2.10, 1.60, .05, "Aluminium")
    car.box(-1.05, .76, -1.10, 2.10, .04, 2.20, "Aluminium")
    for x in (-1.05, 1.01):
        car.box(x, -.80, -1.10, .04, 1.56, 2.20, "Aluminium")
    for x in (-1.01, .51):
        car.box(x, -.80, -1.10, .50, .04, 2.20, "Aluminium")
    for x in (-1.16, 1.10):
        car.box(x, -.03, -1.15, .06, .06, storeys[-1].elevation - base + 2.65, "Aluminium")
    for spec, wall in zip(storeys, shaft_walls, strict=True):
        if spec != storeys[0]:
            spatial.reference_structure(model, products=[lift], relating_structure=kit.storey(model, spec.name))
        kit.void(model, wall, [(cx - .60, sy - .30), (cx + .60, sy - .30),
                               (cx + .60, sy + .05), (cx - .60, sy + .05)],
                 spec.elevation, spec.elevation + 2.20, name=f"{short} lift landing {spec.name}")
        z = spec.elevation - base - 1.15
        for x in (-.60, .50):
            car.box(x, -1.51, z, .10, .26, 2.10, "Aluminium")
        car.box(-.60, -1.51, z + 2.10, 1.20, .26, .10, "Aluminium")
        for x in (-.5, .003):
            car.box(x, -1.41, z, .497, .05, 2.10, "Aluminium")
        car.box(.70, -1.525, z + .95, .10, .025, .23, "Aluminium")
        car.box(-.50, -1.36, z - .025, 1., .55, .025, "Aluminium")
    # Design rating for each Building A car. Measure between the 40 mm panels and 50 mm plates.
    _lift_properties(model, lift, people=18, kg=1350, clear=(2.02, 1.52, 2.20),
                     landing={"Stops": ", ".join(s.name for s in storeys), "LandingWidth": 1.0,
                              "LandingHeight": 2.10, "ShaftWidth": shaft_size, "ShaftDepth": shaft_size})
    return car.finish()


# Plan allowances for a centre-opening, single-entry 630 kg car. Doors face west,
# so car depth runs along X and clear width along Y. See the Chapter 46 planning table.
CAR_WIDTH, CAR_DEPTH, CAR_HEIGHT = 1.10, 1.40, 2.20
DOOR_WIDTH, DOOR_HEIGHT = .90, 2.10
WELL_WIDTH, WELL_DEPTH = 1.94, 1.69
POST, PIT, HEAD = .08, 1.05, 3.90
FRAME_WIDTH, FRAME_DEPTH = WELL_WIDTH + 2 * POST, WELL_DEPTH + 2 * POST
BEAM_OFFSET = .10    # the 150 mm edge beam projects 75 mm beyond the gallery


def _hall_lift(lift, floor, top, origin):
    """Two landing fronts and a walk-in car parked below. Keep the upper doors shut."""
    model, obj = lift.model, lift.product
    _lift_properties(model, obj, people=8, kg=630, clear=(CAR_WIDTH, CAR_DEPTH, CAR_HEIGHT),
                     landing={"Stops": "Market hall, Gallery", "LandingWidth": DOOR_WIDTH,
                              "LandingHeight": DOOR_HEIGHT, "ShaftWidth": WELL_WIDTH, "ShaftDepth": WELL_DEPTH,
                              "PitReservation": PIT, "Headroom": HEAD})

    # Reserve the pit through the new insulated slab. The supplier designs its lining and equipment.
    x, y = origin[0] + POST, origin[1] + POST
    kit.void(model, floor, [(x, y), (x + WELL_DEPTH, y), (x + WELL_DEPTH, y + WELL_WIDTH),
                            (x, y + WELL_WIDTH)], -PIT, .01, name="Market hall lift pit")

    box = lift.box
    centre = FRAME_WIDTH / 2
    left, right = centre - DOOR_WIDTH / 2, centre + DOOR_WIDTH / 2
    cap = top + HEAD
    for x in (0., FRAME_DEPTH - POST):
        for y in (0., FRAME_WIDTH - POST):
            box(x, y, 0., POST, POST, cap + POST)
    for z in (top - POST, cap):
        for y in (0., FRAME_WIDTH - POST):
            box(POST, y, z, WELL_DEPTH, POST, POST)
        for x in (0., FRAME_DEPTH - POST):
            box(x, POST, z, POST, WELL_WIDTH, POST)
    for y in (.30, FRAME_WIDTH - .35):
        box(.95, y, 0., .065, .05, cap, "Aluminium")

    def pair(x, z, parked):
        # Two 450 mm glazed sliding leaves. Draw open at the car and closed at the empty landing.
        for y in (left - DOOR_WIDTH / 2, right) if parked else (left, centre):
            w = DOOR_WIDTH / 2
            for edge in (y, y + w - .024):
                box(x, edge, z, .022, .024, DOOR_HEIGHT, "Aluminium")
            for rail in (z, z + DOOR_HEIGHT - .06):
                box(x, y + .024, rail, .022, w - .048, .06, "Aluminium")
            box(x + .005, y + .024, z + .06, .012, w - .048, DOOR_HEIGHT - .12, "Glass")

    for z, h in ((0., top - POST), (top, HEAD)):
        for y in (.034, FRAME_WIDTH - .046):
            box(POST, y, z, WELL_DEPTH, .012, h, "Glass")
        box(FRAME_DEPTH - .046, POST, z, .012, WELL_WIDTH, h, "Glass")
        for y in (left - .04, right):
            box(0., y, z, .028, .04, DOOR_HEIGHT)
        box(0., left - .04, z + DOOR_HEIGHT, .08, DOOR_WIDTH + .08, .08)
        for y in (POST, right + .04):
            box(.007, y, z, .012, left - POST - .04, DOOR_HEIGHT, "Glass")
        box(.034, POST, z + DOOR_HEIGHT + .08, .012, WELL_WIDTH, h - DOOR_HEIGHT - .08, "Glass")
        box(-.02, right + .08, z + .93, .025, .095, .22, "Aluminium")
        pair(.04, z, z == 0.)
        # Flush sill across the setback. At ground level leave the supporting slab intact.
        if z:
            box(-BEAM_OFFSET, 0., z - .035, BEAM_OFFSET, FRAME_WIDTH, .035)
            box(0., left, z - .035, POST, DOOR_WIDTH, .035, "Aluminium")
        box(POST, left, z - .035, .13 - POST, DOOR_WIDTH, .035, "Aluminium")

    # Inside faces define the clear rectangle. A 25 mm gap separates the car and landing sills.
    front, rear = .23, .23 + CAR_DEPTH
    near, far = centre - CAR_WIDTH / 2, centre + CAR_WIDTH / 2
    for z in (-.05, CAR_HEIGHT):
        box(.155, near - .04, z, rear + .04 - .155, CAR_WIDTH + .08, .05, "Aluminium")
    for y in (near - .04, far):
        for x in (front - .04, rear):
            box(x, y, 0., .04, .04, CAR_HEIGHT, "Aluminium")
        for z in (0., CAR_HEIGHT - .09):
            box(front, y, z, CAR_DEPTH, .04, .09, "Aluminium")
        box(front, y, .09, CAR_DEPTH, .04, CAR_HEIGHT - .18, "Glass")
    box(rear, near, 0., .04, CAR_WIDTH, CAR_HEIGHT, "Glass")
    for y in (near, right):
        box(front - .04, y, 0., .04, left - near, DOOR_HEIGHT, "Aluminium")
    box(front - .04, near, DOOR_HEIGHT, .04, CAR_WIDTH, CAR_HEIGHT - DOOR_HEIGHT, "Aluminium")
    pair(.161, 0., True)


def hall(model, hall, gallery, edge, south, north, stair, floor):
    """Open steel flight on the north wall. Clear the two access points in the gallery guard."""
    count, riser, going, width = stair
    top, length = count * riser, count * going
    foot = edge + length

    def product(cls, name, kind, level=hall, x=0., y=0., direction=(1., 0.)):
        obj = root.create_entity(model, ifc_class=cls, name=name, predefined_type=kind)
        spatial.assign_container(model, products=[obj], relating_structure=level)
        kit.place(model, obj, x, y, level.Elevation, direction)
        return Assembly(model, obj)

    flight = product("IfcStairFlight", "Market hall stair", "STRAIGHT", hall, foot, north, (-1., 0.))
    flight.product.NumberOfRisers = flight.product.NumberOfTreads = count
    flight.product.RiserHeight, flight.product.TreadLength = riser, going
    pitch = riser / going
    drop = .30 * math.hypot(1., pitch) - (riser + .05)
    for y in (0., width - .015):
        side = flight.builder.polyline([(0., 0.), (drop/pitch, 0.), (length, top-drop), (length, top),
                                        (length-(riser+.05)/pitch, top), (0., riser+.05)], closed=True)
        flight.add(flight.builder.extrude(side, .015, position=(0., y, 0.), **flight.builder.extrude_kwargs("Y")))
    for k in range(count):
        flight.box(k * going, .015, (k + 1) * riser - .04, going, width - .03, .04)

    hand = product("IfcRailing", "Market hall stair handrail", "HANDRAIL")
    points = [(foot + .30, north - .06, .90), (foot, north - .06, .90 + riser),
              (edge + going, north - .06, top + .90), (edge, north - .06, top + .90)]
    for a, b in zip(points, points[1:]):
        hand.rail(a, b)
        n = math.ceil(math.dist(a, b) / 1.6)
        for i in range(n):
            x, y, z = [lo + (hi - lo) * i/n for lo, hi in zip(a, b)]
            hand.box(x - .015, y - .015, z - .05, .03, .09, .04)

    def guard(assembly, a, b):
        for h, depth in ((1.10, .05), (.10, .015)):
            assembly.rail((*a[:2], a[2]+h), (*b[:2], b[2]+h), depth=depth)
        run = math.dist(a[:2], b[:2])
        bays = math.ceil(run/1.2)
        divisions = math.ceil(run / (bays * .115))
        for k in range(bays * divisions + 1):
            x, y, z = [lo + (hi-lo)*k/(bays*divisions) for lo, hi in zip(a, b)]
            post = k % divisions == 0
            t = .05 if post else .015
            assembly.box(x - t/2, y - t/2, z if post else z+.1, t, t, 1.075 if post else .975)

    outside = product("IfcRailing", "Market hall stair balustrade", "BALUSTRADE")
    y = north - width + .03
    guard(outside, (foot, y, riser), (edge + going, y, top))
    guard(outside, (edge + going, y, top), (edge, y, top))
    rail = product("IfcRailing", "Gallery guard rail", "GUARDRAIL", gallery)
    origin = (edge + BEAM_OFFSET, south + .05)
    rail_start = origin[1] + FRAME_WIDTH + .025
    guard(rail, (edge - .05, rail_start, 0.), (edge - .05, north - width, 0.))
    # Close the short return between the gallery edge and the front corner of the shaft.
    rail.box(edge - .025, rail_start - .05, 1.075, BEAM_OFFSET + .025, .05, .05)
    rail.box(edge + BEAM_OFFSET - .05, rail_start - .05, 0., .05, .05, 1.075)
    lift = product("IfcTransportElement", "Market hall lift", "ELEVATOR", hall, *origin)
    spatial.reference_structure(model, products=[lift.product], relating_structure=gallery)
    _hall_lift(lift, floor, top, origin)
    return [part.finish() for part in (flight, hand, outside, rail, lift)]
