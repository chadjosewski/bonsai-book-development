"""MEC, step 4: Haustechnik Süd's mechanical model, complete (BRIEF.md § 6).

What the first three issues left out, set out from the architects' rooms in ARC-31:

- The offices' supply and extract on every floor: levels 2 and 3 connected as level 1 is, and the
  west offices, which had no supply at all west of the riser, fed by a second main from a junction
  where level 1 had a bend. Extract grilles along the extract main, balanced to the supply.
- Ceiling heating and cooling panels in the offices, two in each 4 m bay between the supply branches, on chilled and heating water mains along the
  corridor bay, from a chiller on the roof and the district heating substation.
- The district heating substation in the basement's plant room, with its pumps, and heating
  water risers in both cores.
- In each apartment, its MVHR unit above the bathroom's dropped ceiling, supply valves in the
  living room and bedrooms, extract valves in the bathroom and over the kitchen, and intake and
  exhaust ducts to the nearest façade; an underfloor heating manifold in the hall and a loop in
  every room. The first issue's MVHR units, placed before the apartments had rooms, go.
- Building B: an air handling unit on the gallery, supply nozzles and extract along the hall at
  high level, underfloor heating in the hall, and heating water through the yard duct.
- The double shop's supply duct, which ran through transfer beam B (Chapter 68's clash), drops
  under the beam: the shop's ceiling has a 300 mm bulkhead there.

Airflows and outputs are teaching figures, not the engineer's design.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
from shapely.geometry import Point, Polygon

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.classification
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.type
import ifcopenshell.util.element as U
import ifcopenshell.util.placement

import consult as C
import definitions as D
import kit
import s02_systems as S

CHECKPOINT = "MEC-04-complete"
ARC = HERE.parent.parent / "harbour" / "ARC-31-basement-and-hall.ifc"
STOREYS = {s.name: s for s in D.STOREYS_A}
OFFICES = ("Level 1", "Level 2", "Level 3")
RISER = (14.4, 15.4)
J = S.JUNCTION
SUPPLY = {"Living and kitchen": 45, "Bedroom": 30}          # m³/h per valve
EXTRACT = {"Bathroom": 40, "Kitchen": 45}

TYPES = {  # name: (class, predefined, Uniclass code, title)
    "SD-RECT-500x300": ("IfcDuctSegmentType", "RIGIDSEGMENT", "Pr_65_65_25_72", "Rectangular sheet metal ductwork and fittings"),
    "SD-RECT-300x200": ("IfcDuctSegmentType", "RIGIDSEGMENT", "Pr_65_65_25_72", "Rectangular sheet metal ductwork and fittings"),
    "SD-RECT-800x500": ("IfcDuctSegmentType", "RIGIDSEGMENT", "Pr_65_65_25_72", "Rectangular sheet metal ductwork and fittings"),
    "SD-RD-125": ("IfcDuctSegmentType", "RIGIDSEGMENT", "Pr_65_65_25_14", "Circular sheet metal ductwork and fittings"),
    "SD-RD-160": ("IfcDuctSegmentType", "RIGIDSEGMENT", "Pr_65_65_25_14", "Circular sheet metal ductwork and fittings"),
    "DF-JUNCTION-500": ("IfcDuctFittingType", "JUNCTION", "Pr_65_65_25_72", "Rectangular sheet metal ductwork and fittings"),
    "DF-BEND-500": ("IfcDuctFittingType", "BEND", "Pr_65_65_25_72", "Rectangular sheet metal ductwork and fittings"),
    "AT-DIFF-600": ("IfcAirTerminalType", "DIFFUSER", "Pr_70_65_04_02", "Air diffusers"),
    "AT-GRILLE-400": ("IfcAirTerminalType", "GRILLE", "Pr_70_65_04_03", "Air grilles"),
    "AT-VALVE-125": ("IfcAirTerminalType", "DIFFUSER", "Pr_70_65_04_20", "Disc valve air terminals"),
    "AT-LOUVRE-160": ("IfcAirTerminalType", "LOUVRE", "Pr_70_65_04_28", "External wall grilles"),
    "AT-NOZZLE-250": ("IfcAirTerminalType", "DIFFUSER", "Pr_70_65_04_44", "Jet diffusers"),
    "AHU-01 12000 m³/h": ("IfcUnitaryEquipmentType", "AIRHANDLER", "Pr_60_65_03_87", "Supply and return air-handling units"),
    "AHU-02 6000 m³/h": ("IfcUnitaryEquipmentType", "AIRHANDLER", "Pr_60_65_03_87", "Supply and return air-handling units"),
    "MVHR-250": ("IfcUnitaryEquipmentType", "AIRHANDLER", "Pr_65_67_29_96", "Whole dwelling fan units"),
    "JF-CARPARK": ("IfcFanType", "AXIAL", "Pr_65_67_29_44", "Jet fans"),
    "CP-1200x2400": ("IfcSpaceHeaterType", "USERDEFINED", "Pr_70_60_14_14", "Climatic ceiling panels"),
    "UFH-LOOP": ("IfcSpaceHeaterType", "USERDEFINED", "Pr_70_60_36_49", "Low-temperature hot water underfloor heating"),
    "UFH-MANIFOLD": ("IfcValveType", "MIXING", "Pr_65_54_95_92", "Underfloor heating and cooling manifolds"),
    "DH-SUB 350 kW": ("IfcHeatExchangerType", "PLATE", "Pr_60_60_38_62", "Plate heat exchangers"),
    "PU-LTHW": ("IfcPumpType", "CIRCULATOR", "Pr_65_53_86_11", "Canned rotor pumps"),
    "CH-01 180 kW": ("IfcChillerType", "AIRCOOLED", "Pr_60_60_13_04", "Air-cooled liquid chillers"),
    "PS-DN50": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_82", "Steel pipes"),
    "PS-DN80": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_82", "Steel pipes"),
}


def rooms():
    """The architects' spaces: (building, storey, number, name, outline, floor level, height)."""
    arc = ifcopenshell.open(str(ARC))
    out = []
    for space in arc.by_type("IfcSpace"):
        if space.PredefinedType == "PARKING":
            continue
        storey = U.get_aggregate(space)
        item = space.Representation.Representations[0].Items[0]
        outline = Polygon([tuple(p[:2]) for p in item.SweptArea.OuterCurve.Points.CoordList])
        z = ifcopenshell.util.placement.get_local_placement(space.ObjectPlacement)[2, 3]
        out.append((U.get_aggregate(storey).Name, storey.Name, space.Name, space.LongName, outline, z, item.Depth))
    return out


def build(model):
    types = {t.Name: t for t in model.by_type("IfcTypeProduct")}
    for name, (ifc_class, predefined, _, _) in TYPES.items():
        if name not in types:
            types[name] = C.element_type(model, ifc_class, name, predefined)
    types["CP-1200x2400"].ElementType = "RADIANTCEILINGPANEL"
    types["UFH-LOOP"].ElementType = "UNDERFLOORHEATING"
    systems = {s.Name: s for s in model.by_type("IfcDistributionSystem")}
    for name, predefined in (("Office heating", "HEATING"), ("Office cooling", "CHILLEDWATER"),
                             ("Apartment heating", "HEATING"), ("Heating water", "HEATING"),
                             ("Market hall supply air", "VENTILATION"), ("Market hall extract air", "EXHAUST"),
                             ("Market hall heating", "HEATING")):
        systems[name] = S.system(model, name, predefined)

    def assign(elements, *names):
        for name in names:
            ifcopenshell.api.system.assign_system(model, products=list(elements), system=systems[name])

    def storey(name, building="Building A"):
        b = next(x for x in model.by_type("IfcBuilding") if x.Name == building)
        return next(s for rel in b.IsDecomposedBy for s in rel.RelatedObjects if s.Name == name)

    def flow(terminal, m3h):
        pset = ifcopenshell.api.pset.add_pset(model, product=terminal, name="Pset_AirTerminalOccurrence")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"AirFlowRate": m3h / 3600})

    def plate(ifc_class, type_name, container, outline, z, thickness, name):
        element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name)
        ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
        kit.place(model, element, 0.0, 0.0, z)
        ifcopenshell.api.geometry.assign_representation(model, product=element, representation=kit.extrusion(
            model, list(outline.exterior.coords)[:-1], thickness))
        ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=types[type_name])
        return element

    spaces = rooms()

    # 1. The shop duct under transfer beam B.
    duct = next(d for d in model.by_type("IfcDuctSegment") if d.Name == "Shop supply duct x 24")
    container = U.get_container(duct)
    ifcopenshell.api.root.remove_product(model, product=duct)
    shop_duct = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (24.0, 1.5, 3.0),
                          (24.0, 10.5, 3.0), (0.6, 0.3), "Shop supply duct x 24")
    assign([shop_duct], "Shop supply air")

    # 2. The offices' supply: levels 2 and 3 as level 1; then the west main from a junction on every floor.
    junction_type, bend_type = types["DF-JUNCTION-500"], types["DF-BEND-500"]
    for level in ("Level 2", "Level 3"):
        for element in list(model.by_type("IfcDuctSegment") + model.by_type("IfcAirTerminal")):
            if element.Name.startswith((f"{level} supply", f"{level} diffuser")):
                ifcopenshell.api.root.remove_product(model, product=element)
        east_network(model, level, types, systems["Office supply air"])
    for level in OFFICES:
        z = STOREYS[level].elevation + STOREYS[level].height - 0.55
        bend = next(f for f in model.by_type("IfcDuctFitting") if f.Name == f"{level} supply bend")
        ifcopenshell.api.type.assign_type(model, related_objects=[bend], relating_type=junction_type)
        bend.Name = f"{level} supply junction 0"
        upstream = S.port(model, bend, (RISER[0] - J, 8.0, z), "SOURCE")
        container = storey(level)
        elements, previous = [], RISER[0]
        for i, x in enumerate((10.0, 6.0, 2.0), start=1):
            main = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (previous - J, 8.0, z),
                             (x + J, 8.0, z), (0.5, 0.3), f"{level} supply main west {i}")
            a, b = S.port(model, main, (previous - J, 8.0, z), "SINK"), S.port(model, main, (x + J, 8.0, z), "SOURCE")
            S.join(model, upstream, a)
            junction = C.box(model, "IfcDuctFitting", junction_type, container, (x, 8.0, z - 0.15), (0.6, 0.6, 0.3),
                             f"{level} supply junction west {i}")
            S.join(model, b, S.port(model, junction, (x + J, 8.0, z), "SINK"))
            elements += [main, junction]
            for side, y_end, sign in (("south", 2.5, -1), ("north", 13.5, 1)):
                if side == "north" and x > 8:
                    continue                                   # the west core
                branch = C.segment(model, "IfcDuctSegment", types["SD-RECT-300x200"], container,
                                   (x, 8.0 + sign * J, z), (x, y_end, z), (0.3, 0.2), f"{level} supply branch west {side} {i}")
                diffuser = C.box(model, "IfcAirTerminal", types["AT-DIFF-600"], container, (x, y_end, z - 0.25),
                                 (0.6, 0.6, 0.05), f"{level} diffuser west {side} {i}")
                S.join(model, S.port(model, junction, (x, 8.0 + sign * J, z), "SOURCE"),
                       S.port(model, branch, (x, 8.0 + sign * J, z), "SINK"))
                S.join(model, S.port(model, branch, (x, y_end, z), "SOURCE"), S.port(model, diffuser, (x, y_end, z), "SINK"))
                flow(diffuser, 250)
                elements += [branch, diffuser]
            if x != 2.0:
                upstream = S.port(model, junction, (x - J, 8.0, z), "SOURCE")
            previous = x
        assign(elements, "Office supply air")

        # Extract: the main on to the west, and grilles under it, balanced to the floor's supply.
        supplied = sum(1 for d in model.by_type("IfcAirTerminal")
                       if U.get_container(d) == container and "diffuser" in d.Name) * 250
        main = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (RISER[0], 8.8, z),
                         (2.0, 8.8, z), (0.5, 0.3), f"{level} extract main west")
        grilles = [C.box(model, "IfcAirTerminal", types["AT-GRILLE-400"], container, (x, 8.8, z - 0.25),
                         (0.4, 0.4, 0.05), f"{level} extract grille {i}")
                   for i, x in enumerate((3.0, 9.0, 20.0, 26.0, 32.0, 38.0, 44.0), start=1)]
        for grille in grilles:
            flow(grille, supplied / len(grilles))
        assign([main] + grilles, "Office extract air")

        # Heating and cooling: two panels in each 4 m bay, clear of the branches and the grid lines,
        # in three rows clear of the diffusers and the mains.
        panels = []
        offices = [entry for entry in spaces if entry[1] == level and entry[3] in ("Office west", "Office east", "Meeting room")]
        for branch in range(2, 48, 4):
            for gx in (branch - 1.0, branch + 1.0):
                for gy in (4.5, 11.2, 15.0):
                    where = [e for e in offices if e[4].buffer(-0.2).contains(Polygon([
                        (gx - 0.6, gy - 1.2), (gx + 0.6, gy - 1.2), (gx + 0.6, gy + 1.2), (gx - 0.6, gy + 1.2)]))]
                    if where:
                        _, _, number, _, _, floor, height = where[0]
                        panels.append(C.box(model, "IfcSpaceHeater", types["CP-1200x2400"], container,
                                            (gx, gy, floor + height - 0.05), (1.2, 2.4, 0.04),
                                            f"{number} ceiling panel {len(panels) + 1}"))
        assign(panels, "Office heating", "Office cooling")
        mains = []
        for label, y, system_name in (("heating flow", 7.2, "Office heating"), ("heating return", 7.35, "Office heating"),
                                      ("chilled flow", 7.5, "Office cooling"), ("chilled return", 7.65, "Office cooling")):
            pipe = C.segment(model, "IfcPipeSegment", types["PS-DN50"], container, (1.0, y, z + 0.1), (47.0, y, z + 0.1),
                             (0.06,), f"{level} {label} main")
            assign([pipe], system_name)

    # 3. Plant: the substation and its pumps, the chiller, the risers.
    b1, roof = storey("B1"), storey("Roof")
    substation = C.box(model, "IfcHeatExchanger", types["DH-SUB 350 kW"], b1, (44.0, 2.5, -3.4), (1.6, 0.8, 1.8),
                       "District heating substation")
    pumps = [C.box(model, "IfcPump", types["PU-LTHW"], b1, (42.0 + 1.0 * n, 4.8, -3.4), (0.5, 0.5, 0.6),
                   f"Heating pump {n + 1}") for n in range(2)]
    chiller = C.box(model, "IfcChiller", types["CH-01 180 kW"], roof, (20.0, 13.0, STOREYS["Roof"].elevation),
                    (3.0, 1.2, 1.6), "CH-01")
    risers = []
    for core, x, top in (("west", 15.0, STOREYS["Level 3"].elevation + 3.0), ("east", 39.0, STOREYS["Level 5"].elevation + 3.0)):
        for n, label in enumerate(("flow", "return")):
            risers.append(C.segment(model, "IfcPipeSegment", types["PS-DN80"], b1, (x + 0.2 * n, 15.8, -1.0),
                                    (x + 0.2 * n, 15.8, top), (0.09,), f"Heating {label} riser {core}"))
    for n, label in enumerate(("flow", "return")):
        risers.append(C.segment(model, "IfcPipeSegment", types["PS-DN80"], b1, (44.0 + 0.2 * n, 3.0, -1.0),
                                (15.0 + 0.2 * n, 15.8, -1.0), (0.09,), f"Heating {label} from the substation"))
        risers.append(C.segment(model, "IfcPipeSegment", types["PS-DN80"], b1, (47.6, 3.0 + 0.2 * n, -1.0),
                                (58.0, 4.0 + 0.2 * n, -0.8), (0.09,), f"Heating {label} to Building B"))
    chilled = [C.segment(model, "IfcPipeSegment", types["PS-DN80"], roof, (15.0 + 0.2 * n, 16.0, STOREYS["Roof"].elevation + 0.5),
                         (15.0 + 0.2 * n, 16.0, STOREYS["Level 1"].elevation + 3.0), (0.09,), f"Chilled {label} riser")
               for n, label in enumerate(("flow", "return"))]
    assign([substation] + pumps + risers, "Heating water")
    assign([chiller] + chilled, "Office cooling")

    # 4. The apartments: MVHR and underfloor heating, by room.
    for unit in [u for u in model.by_type("IfcUnitaryEquipment") if "MVHR" in u.Name]:
        ifcopenshell.api.root.remove_product(model, product=unit)
    arc = ifcopenshell.open(str(ARC))
    kitchens = {f.Name.split()[0]: tuple(ifcopenshell.util.placement.get_local_placement(f.ObjectPlacement)[:2, 3])
                for f in arc.by_type("IfcFurniture") if " kitchen run " in f.Name}       # the extract goes over the hob
    apartments = {}
    for entry in spaces:
        building, name, number, long_name, outline, floor, height = entry
        if name in ("Level 4", "Level 5") and number[3] != "0":
            apartments.setdefault(number[:3] + "0" + number[3], []).append(entry)
    vent, heat = [], []
    for apartment, members in sorted(apartments.items()):
        level = members[0][1]
        container = storey(level)
        by_name = {m[3].rstrip(" 0123456789"): m for m in members}
        bath = by_name["Bathroom"]
        floor, height = bath[5], bath[6]
        zc = floor + height - 0.30                          # in the dropped ceiling's void
        bx, by = bath[4].centroid.coords[0]
        unit = C.box(model, "IfcUnitaryEquipment", types["MVHR-250"], container, (bx, by, zc - 0.15), (0.7, 0.6, 0.3),
                     f"{apartment} MVHR")
        vent.append(unit)

        def run(target, name, size=(0.125,)):
            tx, ty = target
            corner = (tx, by, zc)
            parts = []
            if abs(tx - bx) > 0.05:
                parts.append(C.segment(model, "IfcDuctSegment", types["SD-RD-125" if size == (0.125,) else "SD-RD-160"],
                                       container, (bx, by, zc), corner, size, f"{apartment} {name} duct 1"))
            if abs(ty - by) > 0.05:
                parts.append(C.segment(model, "IfcDuctSegment", types["SD-RD-125" if size == (0.125,) else "SD-RD-160"],
                                       container, corner, (tx, ty, zc), size, f"{apartment} {name} duct 2"))
            return parts

        for kind, entry in [(m[3].rstrip(" 0123456789"), m) for m in members]:
            if kind in SUPPLY:
                x, y = entry[4].representative_point().coords[0]
                valve = C.box(model, "IfcAirTerminal", types["AT-VALVE-125"], container, (x, y, zc - 0.05),
                              (0.15, 0.15, 0.04), f"{entry[2]} supply valve")
                flow(valve, SUPPLY[kind])
                vent += [valve] + run((x, y), f"{entry[2]} supply")
        living = by_name["Living and kitchen"]
        for label, entry, m3h in (("bathroom", bath, EXTRACT["Bathroom"]), ("kitchen", living, EXTRACT["Kitchen"])):
            x, y = kitchens[apartment] if label == "kitchen" else (bx + 0.6, by)
            valve = C.box(model, "IfcAirTerminal", types["AT-VALVE-125"], container, (x, y, zc - 0.05), (0.15, 0.15, 0.04),
                          f"{apartment} {label} extract valve")
            flow(valve, m3h)
            vent += [valve] + run((x, y), f"{label} extract")
        # Intake and exhaust: to the nearer of the north and south façades.
        face = 0.385 if by < 8.4 else D.FOOTPRINT_A[1] - 0.385
        supplied = sum(SUPPLY.get(m[3].rstrip(" 0123456789"), 0) for m in members)
        for n, (label, dx, m3h) in enumerate((("intake", -0.25, supplied), ("exhaust", 0.25, sum(EXTRACT.values())))):
            louvre = C.box(model, "IfcAirTerminal", types["AT-LOUVRE-160"], container, (bx + dx, face, zc - 0.1),
                           (0.25, 0.1, 0.25), f"{apartment} {label} louvre")
            flow(louvre, m3h)
            vent += [louvre, C.segment(model, "IfcDuctSegment", types["SD-RD-160"], container, (bx + dx, by, zc),
                                       (bx + dx, face, zc), (0.16,), f"{apartment} {label} duct")]
        # Underfloor heating: a manifold in the hall, a loop in every room.
        hall = by_name["Hall"]
        hx, hy = hall[4].representative_point().coords[0]
        heat.append(C.box(model, "IfcValve", types["UFH-MANIFOLD"], container, (hx, hy, floor + 0.3), (0.6, 0.15, 0.7),
                          f"{apartment} underfloor heating manifold"))
        for m in members:
            heat.append(plate("IfcSpaceHeater", "UFH-LOOP", container, m[4].buffer(-0.15, join_style="mitre"), floor - 0.07,
                              0.03, f"{m[2]} underfloor heating loop"))
    assign(vent, "Apartment ventilation")
    assign(heat, "Apartment heating")

    # 5. Building B.
    gallery, hall_storey = storey("Gallery", "Building B"), storey("Market hall", "Building B")
    gz = next(s for s in D.STOREYS_B if s.name == "Gallery").elevation
    ahu = C.box(model, "IfcUnitaryEquipment", types["AHU-02 6000 m³/h"], gallery, (59.5, 11.5, gz), (3.0, 1.6, 1.8), "AHU-02")
    # The suspension lines at y = 4.055 and 9.945 continue above the lamp bodies.
    # Keep the terminals with their mains. The south skin clears the lift by 290 mm.
    north, south = 10.80, 3.20
    supply = [C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], hall_storey, (61.0, north, 6.8),
                        (87.0, north, 6.8), (0.5, 0.3), "Market hall supply main")]
    extract = [C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], hall_storey, (61.0, south, 6.8),
                         (87.0, south, 6.8), (0.5, 0.3), "Market hall extract main")]
    for i, x in enumerate(range(63, 88, 6), start=1):
        nozzle = C.box(model, "IfcAirTerminal", types["AT-NOZZLE-250"], hall_storey, (x, north, 6.4), (0.3, 0.3, 0.25),
                       f"Market hall nozzle {i}")
        flow(nozzle, 6000 / 5)
        grille = C.box(model, "IfcAirTerminal", types["AT-GRILLE-400"], hall_storey, (x, south, 6.5), (0.4, 0.4, 0.05),
                       f"Market hall extract grille {i}")
        flow(grille, 6000 / 5)
        supply.append(nozzle)
        extract.append(grille)
    assign([ahu] + supply, "Market hall supply air")
    assign([ahu] + extract, "Market hall extract air")
    # Keep the hall's 300 mm heating setback around the architectural lift pit as well.
    pit, = (o for o in arc.by_type("IfcOpeningElement") if o.Name == "Market hall lift pit")
    solid = pit.Representation.Representations[0].Items[0]
    placement = ifcopenshell.util.placement.get_local_placement(pit.ObjectPlacement)
    placement = placement @ ifcopenshell.util.placement.get_axis2placement(solid.Position)
    cut = Polygon([(placement @ [x, y, 0., 1.])[:2] for x, y in solid.SweptArea.OuterCurve.Points.CoordList])
    setback = cut.buffer(.30, join_style="mitre")
    loops = []
    for building, name, number, long_name, outline, floor, height in spaces:
        if name != "Market hall":
            continue
        zone = outline.buffer(-.30, join_style="mitre")
        if zone.intersects(setback):
            zone = zone.difference(setback)
            if zone.geom_type != "Polygon" or zone.interiors:
                raise ValueError(f"Check the heating outline at the lift pit in {number}")
        loops.append(plate("IfcSpaceHeater", "UFH-LOOP", hall_storey, zone, floor - .07, .03,
                           f"{number} underfloor heating loop"))
    assign(loops, "Market hall heating")

    classify(model)
    handover(model)
    return model


MAKERS = {   # the new equipment's handover records, as step 3 gives the first issue's (fictitious makers)
    "AHU-02 6000 m³/h": ("Lufttechnik Rhein GmbH", "LR-AHU 6", "AHU-06-K"),
    "CH-01 180 kW": ("Kältetechnik Baden GmbH", "KB-AC 180", "KBAC180"),
    "DH-SUB 350 kW": ("Fernwärme Systeme AG", "FWS-UST 350", "UST350"),
    "PU-LTHW": ("Pumpenwerk Süd GmbH", "PS-Circ 40", "PSC40"),
}


def handover(model):
    import s03_handover
    for t in model.by_type("IfcTypeProduct"):
        if t.Name in MAKERS:
            maker, label, article = MAKERS[t.Name]
            pset = ifcopenshell.api.pset.add_pset(model, product=t, name="Pset_ManufacturerTypeInformation")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
                "Manufacturer": maker, "ModelLabel": label, "ArticleNumber": article})
    numbered = {e for e in model.by_type("IfcDistributionElement") if U.get_pset(e, "Pset_ManufacturerOccurrence")}
    equipment = sorted((e for cls in s03_handover.EQUIPMENT + ("IfcChiller", "IfcHeatExchanger", "IfcPump")
                        for e in model.by_type(cls) if e not in numbered), key=lambda e: e.Name)
    start = len(numbered)
    for n, element in enumerate(equipment, start=start + 1):
        pset = ifcopenshell.api.pset.add_pset(model, product=element, name="Pset_ManufacturerOccurrence")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "SerialNumber": f"SN-2027-{n:04d}", "BarCode": f"RHQ-M-{n:04d}", "AssemblyPlace": "FACTORY"})


def east_network(model, level, types, supply_system):
    """Level 1's connected supply network (step 2), for another office floor."""
    z = STOREYS[level].elevation + STOREYS[level].height - 0.55
    container = C.storey(model, level)
    riser = next(e for e in model.by_type("IfcDuctSegment") if e.Name == "Supply riser")
    rx, ry = RISER
    takeoff = C.box(model, "IfcDuctFitting", types["DF-JUNCTION-500"], container, (rx, ry - 0.55, z - 0.15), (0.6, 0.6, 0.3),
                    f"{level} supply takeoff")
    S.join(model, S.port(model, riser, (rx, ry - 0.25, z), "SOURCE"), S.port(model, takeoff, (rx, ry - 0.25, z), "SINK"))
    out = S.port(model, takeoff, (rx, ry - 0.85, z), "SOURCE")
    connector = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (rx, ry - 0.85, z),
                          (rx, 8.0 + J, z), (0.5, 0.3), f"{level} supply connector")
    bend = C.box(model, "IfcDuctFitting", types["DF-BEND-500"], container, (rx, 8.0, z - 0.15), (0.6, 0.6, 0.3),
                 f"{level} supply bend")
    S.join(model, out, S.port(model, connector, (rx, ry - 0.85, z), "SINK"))
    S.join(model, S.port(model, connector, (rx, 8.0 + J, z), "SOURCE"), S.port(model, bend, (rx, 8.0 + J, z), "SINK"))
    upstream = S.port(model, bend, (rx + J, 8.0, z), "SOURCE")
    elements, previous = [takeoff, connector, bend], rx
    xs = list(range(18, 46, 4))
    for i, x in enumerate(xs, start=1):
        main = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (previous + J, 8.0, z),
                         (x - J, 8.0, z), (0.5, 0.3), f"{level} supply main {i}")
        S.join(model, upstream, S.port(model, main, (previous + J, 8.0, z), "SINK"))
        junction = C.box(model, "IfcDuctFitting", types["DF-JUNCTION-500"], container, (x, 8.0, z - 0.15), (0.6, 0.6, 0.3),
                         f"{level} supply junction {i}")
        S.join(model, S.port(model, main, (x - J, 8.0, z), "SOURCE"), S.port(model, junction, (x - J, 8.0, z), "SINK"))
        elements += [main, junction]
        for side, y_end, sign in (("south", 2.5, -1), ("north", 13.5, 1)):
            branch = C.segment(model, "IfcDuctSegment", types["SD-RECT-300x200"], container, (x, 8.0 + sign * J, z),
                               (x, y_end, z), (0.3, 0.2), f"{level} supply branch {side} {i}")
            diffuser = C.box(model, "IfcAirTerminal", types["AT-DIFF-600"], container, (x, y_end, z - 0.25),
                             (0.6, 0.6, 0.05), f"{level} diffuser {side} {i}")
            S.join(model, S.port(model, junction, (x, 8.0 + sign * J, z), "SOURCE"),
                   S.port(model, branch, (x, 8.0 + sign * J, z), "SINK"))
            S.join(model, S.port(model, branch, (x, y_end, z), "SOURCE"), S.port(model, diffuser, (x, y_end, z), "SINK"))
            pset = ifcopenshell.api.pset.add_pset(model, product=diffuser, name="Pset_AirTerminalOccurrence")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"AirFlowRate": S.DIFFUSER_FLOW})
            elements += [branch, diffuser]
        if x != xs[-1]:
            upstream = S.port(model, junction, (x + J, 8.0, z), "SOURCE")
        previous = x
    ifcopenshell.api.system.assign_system(model, products=elements, system=supply_system)


def classify(model):
    import s13_classification
    uniclass = next((c for c in model.by_type("IfcClassification") if c.Name == "Uniclass"), None)
    if uniclass is None:
        uniclass = ifcopenshell.api.classification.add_classification(model, classification="Uniclass")
        for attribute, value in zip(("Source", "Edition", "EditionDate", "Name", "Description", "Location",
                                     "ReferenceTokens"), s13_classification.UNICLASS):
            setattr(uniclass, attribute, value)
    for element_type in model.by_type("IfcTypeProduct"):
        if element_type.Name in TYPES:
            _, _, code, title = TYPES[element_type.Name]
            ifcopenshell.api.classification.add_reference(model, products=[element_type], identification=code, name=title,
                                                          classification=uniclass)
