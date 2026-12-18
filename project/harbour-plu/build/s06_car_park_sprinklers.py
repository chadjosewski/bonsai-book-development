"""PLU, step 6: the car park's sprinklers laid out to the rules (Chapter 76.2).

Chapter 76's coverage check found the first issues' car park layout a principle, not a design: four
rows of heads on two mains, 3.6 m apart, nothing within 10 m of the south wall or 6 m of the north,
and 13 m² per head where there were heads. It asked for a layout to EN 12845's ordinary hazard
rules in the construction issue, and PLU-04 and PLU-05 didn't give it one. This issue does:

- Heads on a 3.43 x 3.20 m grid over the whole basement, 14 columns by 10 rows, half a spacing from
  each wall: 11.0 m² per head, under 12; none in the stair and lift cores.
- Three cross mains along y, between head columns and clear of the column grid, fed by a header
  along the south wall from the sprinkler valve set, and a branch line along each row from the main
  that serves it. The mains and header run 180 mm above the branches, over the soil collector they
  would otherwise cross.
- Building A's rainwater pipes in the basement, which every new row would cross, at high level:
  each falls 1:100 under the soffit from its downpipe to the north end, over the water mains, and
  drops short of the car park's extract duct, under which it reaches the collector to the tank.
  Downpipes 3 and 4 join pipes 1 and 2 where they pass, instead of running a second pipe beside
  each. Building B's rainwater, which crossed the
  basement diagonally through the rows, goes round it in the ground, east of the ramps.
- The rainwater collector to the tank, which was level, falls 1:100 from each end to the tank's
  inlet.
- A stack's connection to the soil collector that would pass under a row's branch too close runs
  at 1:100 to just short of the collector and drops into it.

The heads' height, spacing limits and pipe sizes are teaching figures, not the engineer's
calculation.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell.api.root
import ifcopenshell.api.system

import consult as C
import numpy as np
import ifcopenshell.util.placement
import ifcopenshell.util.element as U
import s04_complete as P
from s01_plumbing import MAIN_Z

CHECKPOINT = "PLU-06-car-park-sprinklers"
WIDTH, DEPTH = 48.0, 32.0                      # the basement, inside its walls' grid lines
COLUMNS, ROWS = 14, 10
SX, SY = WIDTH / COLUMNS, DEPTH / ROWS
XS = [SX / 2 + SX * i for i in range(COLUMNS)]
YS = [SY / 2 + SY * j for j in range(ROWS)]
CORES = [(8.0, 10.8, 16.0, 16.8), (32.0, 10.8, 40.0, 16.8)]   # walls' grid lines; heads stay 0.3 m off
MAINS = [(6.86, range(0, 4)), (20.57, range(4, 11)), (41.14, range(11, 14))]   # x, the columns each serves
HEADER_Y, VALVE_X = 1.0, 37.5
MAIN_HIGH = MAIN_Z + 0.18                      # mains and header, over the soil collector
RAIN_TOP, RAIN_FALL = -0.30, 1 / 100           # the rainwater pipes, under the soffit


def location(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3]


def endpoint(segment):
    """Where a straight segment made by consult.segment ends."""
    matrix = ifcopenshell.util.placement.get_local_placement(segment.ObjectPlacement)
    return matrix[:3, 3] + matrix[:3, 2] * segment.Representation.Representations[0].Items[0].Depth


def in_core(x, y):
    return any(x0 - 0.3 < x < x1 + 0.3 and y0 - 0.3 < y < y1 + 0.3 for x0, y0, x1, y1 in CORES)


def build(model):
    types = {t.Name: t for t in model.by_type("IfcTypeProduct")}
    system = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Car park sprinklers")
    b1 = C.storey(model, "B1")
    for element in [e for e in model.by_type("IfcDistributionElement")
                    if (e.Name or "").startswith(("Sprinkler head 1.", "Sprinkler head 2.", "Sprinkler branch ",
                                                  "Sprinkler main 1", "Sprinkler main 2"))]:
        ifcopenshell.api.root.remove_product(model, product=element)

    main, branch, head = types["SPR-DN100"], types["SPR-DN32"], types["SPR-HEAD-K80"]
    parts = [C.segment(model, "IfcPipeSegment", main, b1, (MAINS[0][0], HEADER_Y, MAIN_HIGH),
                       (MAINS[-1][0], HEADER_Y, MAIN_HIGH), (0.114,), "Sprinkler header")]
    heads = 0
    for m, (mx, columns) in enumerate(MAINS, start=1):
        parts.append(C.segment(model, "IfcPipeSegment", main, b1, (mx, HEADER_Y, MAIN_HIGH), (mx, YS[-1], MAIN_HIGH),
                               (0.114,), f"Sprinkler main {m}"))
        for j, y in enumerate(YS, start=1):
            served = [XS[i] for i in columns if not in_core(XS[i], y)]
            if not served:
                continue
            parts.append(C.segment(model, "IfcPipeSegment", branch, b1, (mx, y, MAIN_HIGH), (mx, y, MAIN_Z), (0.042,),
                                   f"Sprinkler drop {m}.{j}"))
            for side in ([x for x in served if x < mx], [x for x in served if x > mx]):
                if not side:
                    continue
                far = min(side) if side[0] < mx else max(side)
                parts.append(C.segment(model, "IfcPipeSegment", branch, b1, (mx, y, MAIN_Z), (far, y, MAIN_Z),
                                       (0.042,), f"Sprinkler branch {m}.{j}"))
                for x in side:
                    heads += 1
                    parts.append(C.box(model, "IfcFireSuppressionTerminal", head, b1, (x, y, MAIN_Z - 0.12),
                                       (0.05, 0.05, 0.1), f"Sprinkler head {m}.{j}.{XS.index(x) + 1}"))
    ifcopenshell.api.system.assign_system(model, products=parts, system=system)
    print(f"    {heads} heads, {SX * SY:.1f} m² each")

    # The rainwater pipes at high level, clear of the new rows.
    rainwater = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Rainwater")
    old = {e.Name: e for e in model.by_type("IfcPipeSegment") if (e.Name or "").startswith(("Downpipe ", "Rainwater pipe "))}
    kind, top = U.get_type(old["Downpipe 1"]), P.STOREYS["Roof"].elevation
    for element in old.values():
        ifcopenshell.api.root.remove_product(model, product=element)
    end_y = 30.3                                   # short of the car park's extract duct, along y 31
    rain = []
    tank_x, tank_z = 18.0, -2.0                    # where the collector turns north into the tank
    collector = lambda x: tank_z + RAIN_FALL * abs(x - tank_x)
    for n, x in ((1, 3.4), (2, 44.6)):
        z = lambda y: RAIN_TOP - RAIN_FALL * (y - 4.0)
        rain += [C.segment(model, "IfcPipeSegment", kind, b1, (x, 4.0, top), (x, 4.0, z(4.0)), (0.11,), f"Downpipe {n}"),
                 C.segment(model, "IfcPipeSegment", kind, b1, (x, 12.8, top), (x, 12.8, z(12.8)), (0.11,), f"Downpipe {n + 2}"),
                 C.segment(model, "IfcPipeSegment", kind, b1, (x, 4.0, z(4.0)), (x, end_y, z(end_y)), (0.11,),
                           f"Rainwater pipe {n}"),
                 C.segment(model, "IfcPipeSegment", kind, b1, (x, end_y, z(end_y)), (x, end_y, collector(x) + 0.05),
                           (0.11,), f"Rainwater drop {n}"),
                 C.segment(model, "IfcPipeSegment", kind, b1, (x, end_y, collector(x) + 0.05), (x, 31.42, collector(x)),
                           (0.11,), f"Rainwater pipe {n} to the collector")]
    # The collector itself was level: it falls 1:100 from each end to the tank's inlet.
    old_collector = next(e for e in model.by_type("IfcPipeSegment") if e.Name == "Rainwater collector")
    collector_kind = U.get_type(old_collector)
    ifcopenshell.api.root.remove_product(model, product=old_collector)
    rain += [C.segment(model, "IfcPipeSegment", collector_kind, b1, (x, 31.5, collector(x)), (tank_x, 31.5, tank_z),
                       (0.16,), f"Rainwater collector {side}") for side, x in (("west", 3.4), ("east", 44.6))]
    building_b = next(e for e in model.by_type("IfcPipeSegment") if e.Name == "Building B rainwater to the tank")
    start, end = location(building_b), endpoint(building_b)
    ifcopenshell.api.root.remove_product(model, product=building_b)
    route = [tuple(start), (67.6, start[1]), (67.6, 33.0), (23.0, 33.0), (23.0, 34.6)]
    length = sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(route, route[1:]))
    fall, z, points = (start[2] - end[2]) / length, start[2], [tuple(start)]
    for a, b in zip(route, route[1:]):
        z -= fall * np.hypot(b[0] - a[0], b[1] - a[1])
        points.append((b[0], b[1], z))
    rain += [C.segment(model, "IfcPipeSegment", kind, U.get_container(rain[0]), a, b, (0.16,),
                       f"Building B rainwater to the tank {i}") for i, (a, b) in enumerate(zip(points, points[1:]), start=1)]
    ifcopenshell.api.system.assign_system(model, products=rain, system=rainwater)

    # Stack connections that pass too close under a row's branch: high, then a drop into the collector.
    soil = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Soil and waste")
    branch_bottom = MAIN_Z - 0.021
    for connection in [e for e in model.by_type("IfcPipeSegment") if (e.Name or "").startswith("Stack ")
                       and e.Name.endswith("connection")]:
        a, b = location(connection), endpoint(connection)
        if abs(a[0] - b[0]) > 1e-6:
            continue
        radius = 0.08
        rows = [y for y in YS if min(a[1], b[1]) < y < max(a[1], b[1])]
        z_at = lambda y: a[2] + (b[2] - a[2]) * (y - a[1]) / (b[1] - a[1])
        if not any(z_at(y) - radius < branch_bottom + 0.05 and z_at(y) + radius > branch_bottom - 0.10 for y in rows):
            continue
        name, kind_, container = connection.Name, U.get_type(connection), U.get_container(connection)
        ifcopenshell.api.root.remove_product(model, product=connection)
        turn_y = b[1] - np.sign(b[1] - a[1]) * 0.4
        turn = (a[0], turn_y, a[2] - 0.01 * abs(turn_y - a[1]))
        new = [C.segment(model, "IfcPipeSegment", kind_, container, tuple(a), turn, (0.16,), name),
               C.segment(model, "IfcPipeSegment", kind_, container, turn, tuple(b), (0.16,), f"{name} drop")]
        ifcopenshell.api.system.assign_system(model, products=new, system=soil)
    return model
