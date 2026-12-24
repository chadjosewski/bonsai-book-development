"""ELE, step 4: Elektroplan KA's construction-stage model (BRIEF.md § 6).

Everything the electrical design needs for construction, set out from the architects' rooms in
ARC-31 (read from that file, as a consultant works from the architect's issue):

- Two of the first issue's office fittings on each floor were in the east core: they go.
- The corridor's cable trays on the apartment floors stop at the corridor; the first issue ran
  them on through the east apartments.
- The boards. The floor boards on levels 4 and 5 that the first issue copied from the office floors
  stood where the west core is below, which ends at level 3: on the apartment floors they were in
  apartment 05's bathroom. They're removed; the apartment floors are fed from the east core's
  boards. Each apartment gets a consumer unit in its hall; the car park a board in the electrical
  room; Building B a board in the hall under the gallery.
- Power: a sub-main circuit from the main switchboard to every board, on cable ladders in the
  basement, up the two cores' risers, and in a duct under the yard to Building B.
- Lighting everywhere the brief asks for it, by room: per room in the apartments, on a 4 m grid in
  the offices (filling the west offices' gap that Chapter 77 found, and the east offices' middle bay),
  the circulation, the plant
  and the car park, pendants in the market hall. The shops are let as shells; their tenants light them.
- Emergency luminaires on an 8 m grid in the circulation, the car park and the market hall.
- Small power: sockets by room in the apartments, floor boxes on a 3.6 m grid in the offices,
  sockets in the plant rooms and the market hall.
- Fire detection: smoke detectors on a 7 m grid and a manual call point at every core door, on a
  loop per building to the fire alarm panel in the office lobby; and in the apartments, the
  smoke alarms German building codes ask for in every bedroom and hall, standalone, on no loop.

The apartment floors' old light fittings and their circuits are replaced. Ratings are teaching
figures, not the engineer's design.

Licence: GPL-3.0-or-later.
"""
import math
import pathlib
import sys

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.util.element as U
import ifcopenshell.util.placement

import consult as C
import definitions as D
import kit

CHECKPOINT = "ELE-03-construction"
ARC = HERE.parent.parent / "harbour" / "ARC-31-basement-and-hall.ifc"

# Type name: (IFC class, predefined type, size w, d, h, description)
TYPES = {
    "DL-12": ("IfcLightFixtureType", "DIRECTIONSOURCE", (0.15, 0.15, 0.08), "LED downlight, 12 W"),
    "BAT-1500": ("IfcLightFixtureType", "DIRECTIONSOURCE", (1.5, 0.1, 0.08), "LED batten, 1.5 m, 40 W"),
    "PEN-MH": ("IfcLightFixtureType", "DIRECTIONSOURCE", (0.5, 0.5, 0.4), "LED pendant, 60 W, market hall"),
    "EM-3": ("IfcLightFixtureType", "SECURITYLIGHTING", (0.3, 0.1, 0.05), "Emergency luminaire, 3 h, 3 W"),
    "SO-2G": ("IfcOutletType", "POWEROUTLET", (0.15, 0.05, 0.08), "Double socket outlet"),
    "FB-4G": ("IfcOutletType", "POWEROUTLET", (0.3, 0.3, 0.02), "Floor box, four sockets and two data"),
    "SD-OPT": ("IfcSensorType", "SMOKESENSOR", (0.1, 0.1, 0.05), "Optical smoke detector, addressable"),
    "SA-10Y": ("IfcSensorType", "SMOKESENSOR", (0.1, 0.1, 0.05), "Smoke alarm, standalone, 10-year battery"),
    "MCP": ("IfcAlarmType", "MANUALPULLBOX", (0.1, 0.05, 0.1), "Manual call point"),
    "FAP": ("IfcUnitaryControlElementType", "ALARMPANEL", (0.6, 0.15, 0.6), "Fire alarm panel, two loops"),
    "CU-APT": ("IfcElectricDistributionBoardType", "CONSUMERUNIT", (0.45, 0.12, 0.6), "Apartment consumer unit"),
    "LAD-300": ("IfcCableCarrierSegmentType", "CABLELADDERSEGMENT", None, "Cable ladder, 300 mm"),
    "DUCT-110": ("IfcCableCarrierSegmentType", "CONDUITSEGMENT", None, "Cable duct in the ground, DN110"),
}
# Uniclass 2015 (July 2023) Products codes, by type: the classification the services IDS asks for (Chapter 98).
UNICLASS = {
    "LED panel 600": ("Pr_70_70_48_45", "LED light panels"), "DL-12": ("Pr_70_70_48_70", "Recessed downlights"),
    "BAT-1500": ("Pr_70_70_48", "Luminaires, lighting track and lighting accessories"),
    "PEN-MH": ("Pr_70_70_48_62", "Pendant luminaires"), "EM-3": ("Pr_70_70_48_25", "Emergency luminaires"),
    "SO-2G": ("Pr_65_72_97_84", "Standard socket outlets"), "FB-4G": ("Pr_65_70_11_75", "Service outlet boxes"),
    "SD-OPT": ("Pr_75_80_30_65", "Point smoke detectors"), "SA-10Y": ("Pr_75_80_30_80", "Smoke alarms"),
    "MCP": ("Pr_75_80_30_50", "Manual call points"), "FAP": ("Pr_75_80_30_29", "Fire alarm panels"),
    "CU-APT": ("Pr_60_70_22_22", "Distribution boards"), "DB-FLOOR": ("Pr_60_70_22_22", "Distribution boards"),
    "MSB": ("Pr_60_70_22_19", "Cubicle switchboards"), "LAD-300": ("Pr_65_70_11_14", "Cable ladders"),
    "CT-300x60": ("Pr_65_70_11_17", "Cable trays"), "DUCT-110": ("Pr_65_70_11_09", "Buried conduit"),
    "MCB-B10": ("Pr_65_72_27_52", "Miniature circuit breakers"), "MCB-B16": ("Pr_65_72_27_52", "Miniature circuit breakers"),
    "MCB-B32": ("Pr_65_72_27_52", "Miniature circuit breakers"), "MCB-B63": ("Pr_65_72_27_52", "Miniature circuit breakers"),
    "PV-400": ("Pr_60_70_65_63", "Photovoltaic modules"),
    "INV-12kW": ("Pr_60_70_64_86", "Static inverter power supply units"),
}
WATTS = {"DL-12": 12.0, "BAT-1500": 40.0, "PEN-MH": 60.0, "EM-3": 3.0}
SHELLS = ("West shop", "Double shop", "East shop")                 # let as shells: the tenants light them
CIRCULATION = ("Corridor", "Office lobby", "Apartment lobby", "West core", "East core", "Car park",
               "Market hall", "Hall under the gallery", "Gallery café")
APARTMENT_SOCKETS = {"Living and kitchen": 6, "Bedroom": 3, "Bathroom": 1, "Hall": 1}


def rooms():
    """The architects' spaces: (building, storey, number, name, outline, floor level, height)."""
    arc = ifcopenshell.open(str(ARC))
    out = []
    for space in arc.by_type("IfcSpace"):
        if space.PredefinedType == "PARKING" and space.LongName != "Car park":
            continue
        storey = U.get_aggregate(space)
        item = space.Representation.Representations[0].Items[0]
        points = [tuple(p[:2]) for p in item.SweptArea.OuterCurve.Points.CoordList]
        z = ifcopenshell.util.placement.get_local_placement(space.ObjectPlacement)[2, 3]
        out.append((U.get_aggregate(storey).Name, storey.Name, space.Name, space.LongName, Polygon(points), z,
                    item.Depth))
    return out


def grid(polygon, spacing, inset=0.6):
    """Points on a square grid inside a polygon, the grid centred on the polygon's bounds."""
    inner = polygon.buffer(-inset)
    if inner.is_empty:
        return [polygon.representative_point().coords[0]]
    x0, y0, x1, y1 = inner.bounds
    nx, ny = max(1, round((x1 - x0) / spacing)), max(1, round((y1 - y0) / spacing))
    xs = [x0 + (x1 - x0) * (i + 0.5) / nx for i in range(nx)]
    ys = [y0 + (y1 - y0) * (j + 0.5) / ny for j in range(ny)]
    points = [(x, y) for x in xs for y in ys if inner.contains(Point(x, y))]
    return points or [inner.representative_point().coords[0]]


def along_walls(polygon, count, inset=0.3):
    """`count` points spread along a polygon's walls, just inside them."""
    ring = polygon.buffer(-inset).exterior
    return [ring.interpolate(ring.length * (i + 0.5) / count).coords[0] for i in range(count)]


def system(model, ifc_class, name, predefined_type, parent=None):
    s = ifcopenshell.api.system.add_system(model, ifc_class=ifc_class)
    s.Name, s.PredefinedType = name, predefined_type
    if parent is not None:
        ifcopenshell.api.aggregate.assign_object(model, products=[s], relating_object=parent)
    return s


def build(model):
    types = {}
    for name, (ifc_class, predefined, size, description) in TYPES.items():
        t = C.element_type(model, ifc_class, name, predefined)
        t.Description = description
        types[name] = t
    for name, watts in WATTS.items():
        pset = ifcopenshell.api.pset.add_pset(model, product=types[name], name="Pset_LightFixtureTypeCommon")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"NumberOfSources": 1, "TotalWattage": watts})

    def storey(building, name):
        b = next(x for x in model.by_type("IfcBuilding") if x.Name == building)
        return next(s for rel in b.IsDecomposedBy for s in rel.RelatedObjects if s.Name == name)

    def device(type_name, building, storey_name, x, y, z, name):
        size = TYPES[type_name][2]
        return C.box(model, TYPES[type_name][0][:-4], types[type_name], storey(building, storey_name), (x, y, z),
                     size, name)

    # 1. The apartment floors' boards and lighting from the first issue go.
    for board in [b for b in model.by_type("IfcElectricDistributionBoard") if b.Name in ("Level 4 DB west", "Level 5 DB west")]:
        for rel in board.IsDecomposedBy:
            for part in rel.RelatedObjects:
                ifcopenshell.api.root.remove_product(model, product=part)
        ifcopenshell.api.root.remove_product(model, product=board)
    for circuit in [c for c in model.by_type("IfcDistributionCircuit") if c.Name.startswith(("Lighting L4", "Lighting L5"))]:
        for rel in circuit.IsGroupedBy:
            for member in list(rel.RelatedObjects):
                if member.is_a("IfcProtectiveDevice") or member.is_a("IfcLightFixture"):
                    ifcopenshell.api.root.remove_product(model, product=member)
        ifcopenshell.api.root.remove_product(model, product=circuit)
    for fitting in [f for f in model.by_type("IfcLightFixture") if f.Name.startswith(("Level 4", "Level 5"))]:
        ifcopenshell.api.root.remove_product(model, product=fitting)

    # The corridor's cable trays on the apartment floors ran on into the east apartments: stop them at the corridor.
    tray_type = next(t for t in model.by_type("IfcCableCarrierSegmentType") if t.Name == "CT-300x60")
    for tray in [t for t in model.by_type("IfcCableCarrierSegment") if t.Name in ("Level 4 cable tray", "Level 5 cable tray")]:
        container, name = U.get_container(tray), tray.Name
        start = location(tray)
        ifcopenshell.api.root.remove_product(model, product=tray)
        C.segment(model, "IfcCableCarrierSegment", tray_type, container, tuple(start), (39.6, start[1], start[2]),
                  (0.3, 0.06), name)

    # The first issue's office fittings on grids 3-6 put two in each office floor's east core: they go.
    arc_cores = [Polygon([tuple(p[:2]) for p in r.Representation.Representations[0].Items[0].SweptArea.OuterCurve.Points.CoordList])
                 for r in ifcopenshell.open(str(ARC)).by_type("IfcSpace") if r.LongName in ("West core", "East core")]
    for fitting in [f for f in model.by_type("IfcLightFixture")]:
        if any(core.contains(Point(*location(fitting)[:2])) for core in arc_cores):
            for rel in fitting.HasAssignments:
                if rel.is_a("IfcRelAssignsToGroup"):
                    rel.RelatedObjects = [o for o in rel.RelatedObjects if o != fitting]
            ifcopenshell.api.root.remove_product(model, product=fitting)

    # 2. Boards: the floor boards there are, a consumer unit per apartment, the car park's and Building B's.
    boards = {}                                      # (building, storey) -> [board]
    for board in model.by_type("IfcElectricDistributionBoard"):
        if board.Name.startswith("MSB"):
            msb = board
            continue
        boards.setdefault(("Building A", U.get_container(board).Name), []).append(board)
    floor_type = next(t for t in model.by_type("IfcElectricDistributionBoardType") if t.Name == "DB-FLOOR")
    car_park_board = C.box(model, "IfcElectricDistributionBoard", floor_type, storey("Building A", "B1"),
                           (14.6, 31.4, -3.4), (0.8, 0.25, 1.2), "B1 DB car park")
    hall_board = C.box(model, "IfcElectricDistributionBoard", floor_type, storey("Building B", "Market hall"),
                       (58.0, 12.9, 0.0), (0.8, 0.25, 1.2), "Building B DB")
    boards[("Building A", "B1")] = [car_park_board]
    boards[("Building B", "Market hall")] = boards[("Building B", "Gallery")] = [hall_board]

    def nearest_board(building, storey_name, x, y):
        candidates = boards.get((building, storey_name)) or boards[("Building A", "Ground floor")]
        return min(candidates, key=lambda b: np.hypot(*(location(b)[:2] - (x, y))))

    power = system(model, "IfcDistributionSystem", "Power", "ELECTRICAL")
    lighting = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Lighting")
    emergency = system(model, "IfcDistributionSystem", "Emergency lighting", "SECURITY")
    fire = system(model, "IfcDistributionSystem", "Fire alarm", "FIREPROTECTION")
    breaker_types = {rating: C.element_type(model, "IfcProtectiveDeviceType", f"MCB-B{rating}", "CIRCUITBREAKER")
                     for rating in (10, 16, 32, 63)}

    def circuit(name, parent, board, members, rating, cable, predefined="ELECTRICAL"):
        c = system(model, "IfcDistributionCircuit", name, predefined, parent)
        ifcopenshell.api.system.assign_system(model, products=members + [board], system=c)
        own = ifcopenshell.api.pset.add_pset(model, product=c, name="KMU_Circuit")
        ifcopenshell.api.pset.edit_pset(model, pset=own, properties={
            "Board": board.Name, "Breaker": f"B{rating}", "RatedCurrent": float(rating), "CableCrossSection": cable})
        breaker = C.box(model, "IfcProtectiveDevice", breaker_types[rating], U.get_container(board),
                        tuple(location(board) + (0, 0, 1.0)), (0.02, 0.07, 0.09), f"{name} B{rating}")
        ifcopenshell.api.aggregate.assign_object(model, products=[breaker], relating_object=board)
        ifcopenshell.api.system.assign_system(model, products=[breaker], system=c)
        return c

    by_circuit = {}                                   # (system, board, label) -> [devices]

    def add(key, element):
        by_circuit.setdefault(key, []).append(element)

    units = {}
    spaces = rooms()
    for building, storey_name, number, name, outline, z, height in spaces:
        if name not in ("Hall",) or "." not in number:
            continue
        apartment = number[:3] + "0" + number[3]                 # hall 04.24 is in apartment 04.02
        x, y = outline.representative_point().coords[0]
        unit = C.box(model, "IfcElectricDistributionBoard", types["CU-APT"], storey(building, storey_name),
                     (x, y, z + 1.4), TYPES["CU-APT"][2], f"{apartment} consumer unit")
        units[apartment] = unit

    # 3. Devices, room by room.
    counts = {}
    for building, storey_name, number, name, outline, z, height in spaces:
        ceiling = z + height - 0.08
        apartment = None
        if storey_name in ("Level 4", "Level 5") and number[3] != "0":
            apartment = number[:3] + "0" + number[3]
        kind = name.rstrip(" 0123456789")

        def put(type_name, points, at, label, key):
            for i, (x, y) in enumerate(points, start=1):
                counts[type_name] = counts.get(type_name, 0) + 1
                level = at
                if name == "Bridge":
                    # Follow the deck rather than the skew space's axis-aligned bounds.
                    xa, ya, za = D.BRIDGE_START
                    if label == "socket":
                        x = xa + .30
                    y = ya + (x - xa) * D.BRIDGE_SHIFT / D.BRIDGE_LENGTH
                    if label == "socket":
                        y += D.BRIDGE_WIDTH / 2 - .35
                    level = za - (x - xa) * D.bridge_slope() + (at - z)
                element = device(type_name, building, storey_name, x, y, level, f"{number} {label} {i}")
                if name == "Bridge":
                    kit.place(model, element, x, y, level,
                              (D.BRIDGE_LENGTH / D.BRIDGE_RUN, D.BRIDGE_SHIFT / D.BRIDGE_RUN))
                if key is not None:
                    add(key, element)

        if apartment:                                  # the apartments: by room, on the consumer unit
            unit = units[apartment]
            lights = 2 if kind == "Living and kitchen" else 1
            put("DL-12", grid(outline, math.sqrt(outline.area / lights)), ceiling, "downlight", (lighting, unit, "lighting"))
            put("SO-2G", along_walls(outline, APARTMENT_SOCKETS[kind]), z + 0.3, "socket", (power, unit, "sockets"))
            if kind in ("Bedroom", "Hall"):
                put("SA-10Y", [outline.representative_point().coords[0]], ceiling, "smoke alarm", None)
            continue
        if name in SHELLS:
            put("EM-3", grid(outline, 8.0), ceiling, "emergency luminaire", (emergency, nearest_board(building, storey_name, *outline.centroid.coords[0]), "emergency"))
            continue
        board = nearest_board(building, storey_name, *outline.centroid.coords[0])
        if name in ("Office west", "Office east", "Meeting room"):
            if True:                                   # fill the gaps (Chapter 77 found the west's), keep the rest
                existing = [location(f)[:2] for f in model.by_type("IfcLightFixture")
                            if U.get_container(f).Name == storey_name and outline.buffer(0.5).contains(Point(*location(f)[:2]))]
                points = [p for p in grid(outline, 4.0) if all(np.hypot(*(np.array(p) - e)) > 2.5 for e in existing)]
                put_type = next(t for t in model.by_type("IfcLightFixtureType") if t.Name == "LED panel 600")
                for i, (x, y) in enumerate(points, start=1):
                    element = C.box(model, "IfcLightFixture", put_type, storey(building, storey_name), (x, y, ceiling),
                                    (0.6, 0.6, 0.05), f"{storey_name} luminaire {name.split()[-1]} {i}")
                    add((lighting, board, f"office lighting {name.split()[-1]}"), element)
                    counts["LED panel 600"] = counts.get("LED panel 600", 0) + 1
            put("FB-4G", grid(outline, 3.6), z, "floor box", (power, board, "floor boxes"))
            put("SD-OPT", grid(outline, 7.0), ceiling, "smoke detector", (fire, None, building))
            continue
        if name in CIRCULATION:
            lamp = "PEN-MH" if building == "Building B" else ("BAT-1500" if name == "Car park" else "DL-12")
            put(lamp, grid(outline, 6.0 if lamp == "PEN-MH" else 4.0), ceiling - (2.0 if name == "Market hall" else 0),
                "light", (lighting, board, "circulation lighting"))
            put("EM-3", grid(outline, 8.0), ceiling, "emergency luminaire", (emergency, board, "emergency"))
            put("SD-OPT", grid(outline, 7.0), ceiling, "smoke detector", (fire, None, building))
            if building == "Building B":
                sockets = along_walls(outline, 6)
                if number == "B-00.02":
                    # The east edge under the gallery opens onto the lift. Keep its approach clear.
                    sockets = [(x, .51 + .025) if x > 68 and y < 2.7 else (x, y) for x, y in sockets]
                put("SO-2G", sockets, z + 0.3, "socket", (power, board, "hall sockets"))
            continue
        # Plant, stores, back of house, refuse: battens, a socket, a detector.
        put("BAT-1500", grid(outline, 4.5), ceiling, "light", (lighting, board, "plant and stores lighting"))
        put("SO-2G", along_walls(outline, 1), z + 0.3, "socket", (power, board, "plant and stores sockets"))
        put("SD-OPT", [outline.representative_point().coords[0]], ceiling, "smoke detector", (fire, None, building))

    # Manual call points beside every core door, and the panel.
    arc = ifcopenshell.open(str(ARC))
    for door in arc.by_type("IfcDoor"):
        if "core door" in (door.Name or "") or door.Name in ("Main entrance",):
            x, y, z = ifcopenshell.util.placement.get_local_placement(door.ObjectPlacement)[:3, 3]
            storey_name = U.get_container(door).Name
            element = device("MCP", "Building A", storey_name, x - 0.4, y - 0.15, z + 1.4, f"{door.Name} call point")
            add((fire, None, "Building A"), element)
    panel = device("FAP", "Building A", "Ground floor", 18.0, 6.15, 1.2, "Fire alarm panel")

    # 4. Circuits.
    for (parent, board, label), members in sorted(by_circuit.items(), key=lambda kv: (kv[0][0].Name, kv[0][1].Name if kv[0][1] else "", kv[0][2])):
        if parent is fire:
            loop = system(model, "IfcDistributionCircuit", f"Fire alarm loop {label}", "FIREPROTECTION", fire)
            ifcopenshell.api.system.assign_system(model, products=members + [panel], system=loop)
            continue
        size = 16 if parent is not power else 8
        rating, cable = (10, 1.5) if parent is not power else (16, 2.5)
        for i in range(0, len(members), size):
            chunk = members[i:i + size]
            circuit(f"{board.Name} {label} {i // size + 1}", parent, board, chunk, rating, cable,
                    "LIGHTING" if parent is lighting else ("SECURITY" if parent is emergency else "ELECTRICAL"))

    # 5. Sub-mains from the main switchboard, on ladders and in the yard duct.
    feeds = [b for b in model.by_type("IfcElectricDistributionBoard") if b is not msb and not b.Name.endswith("consumer unit")]
    for board in feeds:
        circuit(f"Sub-main {board.Name}", power, msb, [board], 63, 16.0)
    for apartment, unit in units.items():
        east = next(b for b in boards[("Building A", U.get_container(unit).Name)])
        circuit(f"Sub-main {apartment}", power, east, [unit], 32, 10.0)
    ladder, duct = types["LAD-300"], types["DUCT-110"]
    b1 = storey("Building A", "B1")
    runs = [((12.0, 27.6, -1.0), (12.0, 17.2, -1.0)), ((12.0, 17.2, -1.0), (34.0, 17.2, -1.0)),
            ((12.0, 17.2, -1.0), (9.0, 17.2, -1.0)), ((9.0, 17.2, -1.0), (9.0, 11.6, -1.0)),
            ((34.0, 17.2, -1.0), (34.0, 11.6, -1.0))]
    for i, (a, b) in enumerate(runs, start=1):
        add_segment = C.segment(model, "IfcCableCarrierSegment", ladder, b1, a, b, (0.3, 0.06), f"B1 cable ladder {i}")
        ifcopenshell.api.system.assign_system(model, products=[add_segment], system=power)
    for core, x, top in (("west", 9.0, 11.3 + 3.0), ("east", 34.0, 21.5)):
        riser = C.segment(model, "IfcCableCarrierSegment", ladder, b1, (x, 11.6, -1.0), (x, 11.6, top),
                          (0.3, 0.06), f"{core} core riser")
        ifcopenshell.api.system.assign_system(model, products=[riser], system=power)
    classify(model)
    site_duct = C.segment(model, "IfcCableCarrierSegment", duct, b1, (47.7, 22.0, -1.0), (58.0, 12.9, -0.8),
                          (0.11,), "Duct under the yard to Building B")
    ifcopenshell.api.system.assign_system(model, products=[site_duct], system=power)
    return model


def classify(model):
    import ifcopenshell.api.classification
    import s13_classification
    uniclass = ifcopenshell.api.classification.add_classification(model, classification="Uniclass")
    for attribute, value in zip(("Source", "Edition", "EditionDate", "Name", "Description", "Location",
                                 "ReferenceTokens"), s13_classification.UNICLASS):
        setattr(uniclass, attribute, value)
    for element_type in model.by_type("IfcTypeProduct"):
        if element_type.Name in UNICLASS:
            code, title = UNICLASS[element_type.Name]
            ifcopenshell.api.classification.add_reference(model, products=[element_type], identification=code, name=title,
                                                          classification=uniclass)


def location(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3]
