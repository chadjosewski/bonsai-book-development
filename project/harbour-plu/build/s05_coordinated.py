"""PLU, step 5: the plumbing model coordinated with the construction issues of the other
disciplines (V2-PLAN phase 6). The clash run of the five construction models found PLU-04's part
of the 181 clashes; this issue answers them:

- The apartments' stacks and risers stood in the bathrooms' north-west corners, which on the office
  floors below put two of them in the corridor bay's supply main, and others in ceiling panels and
  light fittings. Each stack now takes the place in its bathroom nearest the north-west corner that is clear, all the way
  down, of the ducts, pipes, trays, equipment and structure in the mechanical, electrical and
  structural models (MEC-04, ELE-03, STR-02); the light fittings, panels and loops round it move
  in their own models' coordinated issues, not this one.
- The sewer connection left the basement along grid 4, through columns 4/A and 4/B: it runs 2 m
  west of the grid.
- The car park's first sprinkler main ran through both cores at basement level, with heads in
  their stairs: it stops at the cores' walls, and the heads and branches inside them go.
- The shops' sprinkler mains crossed transfer beam B and the branches ran into the shop ducts:
  the branches are at 3.90 m, above the ducts (whose coordinated issue sets them at 3.00 to
  3.30 m), the heads at 3.45 m below them, and the mains at 3.20 m, under the beam and beside
  the ducts.
- Building A's four downpipes stood on the lines of the shop ducts at x 4 and x 44: they move
  0.6 m towards the gable they drain to, with their outlets, their pipes in the ground and the
  collector those reach.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
from shapely.geometry import Point, box

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.util.element as U

import consult as C
import coordinate
import definitions as D
import s03_systems as S
import s04_complete as P

CHECKPOINT = "PLU-05-coordinated"
PROJECT = HERE.parent.parent
SEWER_X = 22.0
HARD = ("IfcDuctSegment", "IfcDuctFitting", "IfcPipeSegment", "IfcUnitaryEquipment", "IfcCableCarrierSegment",
        "IfcColumn", "IfcBeam", "IfcElectricDistributionBoard", "IfcAirTerminal")


def build(model):
    types = {t.Name: t for t in model.by_type("IfcTypeProduct")}
    systems = {s.Name: s for s in model.by_type("IfcDistributionSystem")}

    def assign(elements, name):
        ifcopenshell.api.system.assign_system(model, products=list(elements), system=systems[name])

    def storey(name, building="Building A"):
        b = next(x for x in model.by_type("IfcBuilding") if x.Name == building)
        return next(s for rel in b.IsDecomposedBy for s in rel.RelatedObjects if s.Name == name)

    def remove(predicate):
        for element in [e for e in model.by_type("IfcDistributionElement") if e.Name and predicate(e)]:
            ifcopenshell.api.root.remove_product(model, product=element)

    hard = []
    for path in ("harbour-mec/MEC-04-complete.ifc", "harbour-ele/ELE-03-construction.ifc", "harbour-str/STR-02-analysis.ifc"):
        hard += coordinate.boxes(PROJECT / path, keep=lambda e: e.is_a() in HARD)
    spaces, kitchens = P.rooms()
    b1 = storey("B1")
    top = P.STOREYS["Level 5"].elevation + 1.0

    # 1. The apartments' stacks, risers, feeds and connections, rebuilt at clear corners.
    remove(lambda e: e.Name.startswith(("Apartment ", "Stack ")) or " kitchen cold branch" in e.Name
           or " kitchen hot branch" in e.Name)
    positions = {}
    for building, level, number, name, outline, floor, height in spaces:
        if level != "Level 4" or name != "Bathroom":
            continue
        x0, y0, x1, y1 = outline.bounds
        preferred = np.array([x0 + 0.25, y1 - 0.25])
        candidates = sorted(((x, y) for x in np.arange(x0 + 0.25, x1 - 0.45, 0.15) for y in np.arange(y0 + 0.25, y1 - 0.2, 0.15)),
                            key=lambda p: np.hypot(*(np.array(p) - preferred)))
        for x, y in candidates:
            lo, hi = np.array([x - 0.1, y - 0.1, P.COLLECTOR_Z]), np.array([x + 0.42, y + 0.1, top])   # stack and risers
            if not coordinate.overlaps(lo, hi, hard):
                positions[number[3]] = (x, y)
                break
        else:
            raise RuntimeError(f"no clear corner for the stack in {number}")
        kitchen = kitchens[number[:3] + "0" + number[3]]
        kx, ky = kitchen[:2, 3]
        spot = coordinate.clear_spot((kx, ky, P.COLLECTOR_Z), (0.2, 0.2, top - P.COLLECTOR_Z), hard, step=0.1, reach=1.2)
        positions["kitchen" + number[3]] = spot or (kx, ky)
    stacks, cold, hot, soil = [], [], [], []
    for key, (x, y) in sorted(positions.items()):
        kitchen = key.startswith("kitchen")
        label = key[-1].rjust(2, "0")
        stacks.append(C.segment(model, "IfcPipeSegment", types["WV-DN70" if kitchen else "SV-DN100"], b1, (x, y, top),
                                (x, y, P.COLLECTOR_Z), (0.075,) if kitchen else (0.11,),
                                f"Apartment {'kitchen waste' if kitchen else 'soil'} stack {label}"))
        if not kitchen:
            for kind, dx, t, size in (("cold", 0.25, "CW-DN32", (0.04,)), ("hot", 0.31, "HW-DN25", (0.032,))):
                group = cold if kind == "cold" else hot
                group.append(C.segment(model, "IfcPipeSegment", types[t], b1, (x + dx, y, P.COLLECTOR_Z + 0.2),
                                       (x + dx, y, top), size, f"Apartment {kind} riser {label}"))
                group.append(C.segment(model, "IfcPipeSegment", types[t], b1, (x + dx, y, P.COLLECTOR_Z + 0.2),
                                       (x + dx, 9.6 if kind == "cold" else 9.8, P.COLLECTOR_Z + 0.2), size,
                                       f"Apartment {kind} feed {label}"))
                for level in ("Level 4", "Level 5"):
                    kx, ky = positions["kitchen" + key]
                    floor = P.STOREYS[level].elevation
                    group.append(C.segment(model, "IfcPipeSegment", types[t], storey(level), (x + dx, y, floor + 0.3),
                                           (kx, y, floor + 0.3), size, f"{level[-1]}{key} kitchen {kind} branch"))
        soil.append(C.segment(model, "IfcPipeSegment", types["SV-DN150"], b1, (x, y, P.COLLECTOR_Z),
                              (x, 9.0, P.COLLECTOR_Z - S.FALL * abs(9.0 - y)), (0.16,),
                              f"Stack {label}{' kitchen' if kitchen else ''} connection"))
    soil += stacks
    # 2. The collector and the sewer leg, 2 m west of grid 4.
    remove(lambda e: e.Name.startswith("Basement collector") or e.Name == "Sewer connection")
    for x_end in (1.5, 46.5):
        fall = S.FALL * abs(x_end - SEWER_X)
        soil.append(C.segment(model, "IfcPipeSegment", types["SV-DN150"], b1, (x_end, 9.0, P.COLLECTOR_Z - 0.2),
                              (SEWER_X, 9.0, P.COLLECTOR_Z - 0.2 - fall), (0.16,),
                              f"Basement collector {'west' if x_end < SEWER_X else 'east'}"))
    low = P.COLLECTOR_Z - 0.2 - S.FALL * (46.5 - SEWER_X)
    soil.append(C.segment(model, "IfcPipeSegment", types["SV-DN150"], b1, (SEWER_X, 9.0, low),
                          (SEWER_X, P.SEWER[1], low - S.FALL * (9.0 - P.SEWER[1])), (0.16,), "Sewer connection"))
    assign(soil, "Soil and waste")
    assign(cold, "Domestic cold water")
    assign(hot, "Domestic hot water")

    # 3. The car park's first main stops at the cores.
    cores = [box(D.GRID_X[a], D.GRID_Y["C"], D.GRID_X[b], D.GRID_Y["D"]) for a, b in D.CORE_BAYS.values()]
    main = next(e for e in model.by_type("IfcPipeSegment") if e.Name == "Sprinkler main 1")
    z = coordinate.ifcopenshell.util.placement.get_local_placement(main.ObjectPlacement)[2, 3]
    for element in [e for e in model.by_type("IfcDistributionElement") if (e.Name or "").startswith("Sprinkler")]:
        x, y = coordinate.ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:2, 3]
        if any(core.buffer(0.3).contains(Point(x, y)) for core in cores):
            ifcopenshell.api.root.remove_product(model, product=element)
    ifcopenshell.api.root.remove_product(model, product=main)
    parts = [C.segment(model, "IfcPipeSegment", types["SPR-DN100"], b1, (a, 12.0, z), (b, 12.0, z), (0.114,),
                       f"Sprinkler main 1{suffix}")
             for a, b, suffix in ((1.0, 7.7, "a"), (16.3, 31.7, "b"), (40.3, 47.0, "c"))]
    assign(parts, "Car park sprinklers")

    # 4. The shops' sprinklers, rebuilt at their coordinated heights.
    remove(lambda e: e.Name.startswith(("West shop sprinkler", "Double shop sprinkler", "East shop sprinkler")))
    ground = storey("Ground floor")
    shop = []
    for building, level, number, name, outline, floor, height in spaces:
        if level != "Ground floor" or name not in ("West shop", "Double shop", "East shop"):
            continue
        inner = outline.buffer(-0.9)
        x0, y0, x1, y1 = inner.bounds
        main_x = (x0 + x1) / 2 + 1.8
        shop.append(C.segment(model, "IfcPipeSegment", types["SPR-DN100"], ground, (main_x, y0, floor + 3.20),
                              (main_x, y1, floor + 3.20), (0.114,), f"{name} sprinkler main"))
        for gy in np.arange(y0 + 0.9, y1, 3.6):
            xs = [gx for gx in np.arange(x0 + 0.9, x1, 3.6) if inner.contains(Point(gx, gy))]
            if not xs:
                continue
            shop.append(C.segment(model, "IfcPipeSegment", types["SPR-DN32"], ground, (min(xs), gy, floor + 3.90),
                                  (max(xs) + 0.01, gy, floor + 3.90), (0.042,), f"{name} sprinkler branch {gy:.1f}"))
            for gx in xs:
                shop.append(C.box(model, "IfcFireSuppressionTerminal", types["SPR-HEAD-K80"], ground,
                                  (gx, gy, floor + 3.45), (0.05, 0.05, 0.1), f"{name} sprinkler head {gx:.1f} {gy:.1f}"))
    assign(shop, "Shop sprinklers")

    # 5. Building A's downpipes, off the shop ducts' lines.
    remove(lambda e: e.Name.startswith(("Roof outlet ", "Downpipe ", "Rainwater pipe ", "Rainwater collector")))
    roof, top = storey("Roof"), P.STOREYS["Roof"].elevation
    rain = []
    for i, (x, y) in enumerate(((3.4, 4.0), (44.6, 4.0), (3.4, 12.8), (44.6, 12.8)), start=1):
        rain.append(C.box(model, "IfcWasteTerminal", types["RW-OUTLET"], roof, (x, y, top + 0.05), (0.3, 0.3, 0.1),
                          f"Roof outlet {i}"))
        rain.append(C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (x, y, top), (x, y, P.COLLECTOR_Z + 0.1),
                              (0.11,), f"Downpipe {i}"))
        rain.append(C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (x, y, P.COLLECTOR_Z + 0.1),
                              (x, 31.5, P.COLLECTOR_Z + 0.1 - S.FALL * (31.5 - y)), (0.11,), f"Rainwater pipe {i}"))
    rain.append(C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (3.4, 31.5, -2.0), (44.6, 31.5, -2.0),
                          (0.16,), "Rainwater collector"))
    assign(rain, "Rainwater")
    return model
