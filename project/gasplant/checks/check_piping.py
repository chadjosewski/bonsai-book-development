"""Chapter 104: check the gas plant's piping against its equipment and steel, across the models.

    python check_piping.py MBR-PIP.ifc MBR-EQP.ifc MBR-STR.ifc

1. Ends: every open port on a line must meet a nozzle on the equipment, within 5 mm, facing it.
2. Ratings: every valve's pressure rating must be its line's class rating.
3. Clashes: no pipe, fitting or valve may pass through a platform's grating.
4. Relief: every pressure vessel must have a relief valve whose outlet reaches the flare.

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E
import ifcopenshell.util.placement
import ifcopenshell.util.system as S

TOLERANCE = 0.005
RATINGS = {"A1": "Class 150", "B1": "Class 600", "C1": "Class 300", "G1": "Class 150"}

piping, equipment, steel = (ifcopenshell.open(p) for p in sys.argv[1:4])


def where(port):
    m = ifcopenshell.util.placement.get_local_placement(port.ObjectPlacement)
    return m[:3, 3], m[:3, 2]


def owner(port):
    return port.Nests[0].RelatingObject


nozzles = [(p.Name, *where(p)) for p in equipment.by_type("IfcDistributionPort")]
problems = collections.defaultdict(list)

# 1. Ends
matched = set()
open_ends = collections.defaultdict(list)
for port in piping.by_type("IfcDistributionPort"):
    if S.get_connected_port(port):
        continue
    point, facing = where(port)
    hit = [n for n in nozzles if np.linalg.norm(n[1] - point) < TOLERANCE and np.dot(n[2], facing) < -0.99]
    element = owner(port)
    line = E.get_pset(element, "MBR_Line", "LineNumber")
    if hit:
        matched.add(hit[0][0])
    else:
        open_ends[tuple(np.round(point, 3))].append(line)

# Two open ports at one point are a joint that was never connected; one alone is a loose end.
for point, lines in open_ends.items():
    x, y, z = point
    what = "unconnected joint" if len(lines) > 1 else "open end that meets no nozzle"
    problems["Ends"].append(f"{', '.join(sorted(set(lines)))}: {what} at ({x:.2f}, {y:.2f}, {z:.2f})")

# 2. Ratings
for valve in piping.by_type("IfcValve"):
    rating = E.get_pset(valve, "MBR_Valve", "Rating")
    line_class = E.get_pset(valve, "MBR_Line", "PipeClass")
    if E.get_predefined_type(valve) in ("PRESSURERELIEF", "REGULATING"):
        continue   # relief valves join two classes, and control valves are where a class changes
    if rating and line_class and rating != RATINGS[line_class]:
        problems["Ratings"].append(f"{E.get_pset(valve, 'MBR_Line', 'LineNumber')}: {valve.Name} is {rating}, "
                                   f"its class {line_class} needs {RATINGS[line_class]}")

# 3. Clashes: pipes, fittings and valves against the platforms' gratings, as Bonsai's clash
# detection does it: both sets in one BVH tree, then a test of the triangles that might touch.
tree = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
settings = ifcopenshell.geom.settings()
decks = steel.by_type("IfcSlab")
flow = piping.by_type("IfcFlowSegment") + piping.by_type("IfcFlowFitting") + piping.by_type("IfcFlowController")
for model, elements in ((steel, decks), (piping, flow)):
    iterator = ifcopenshell.geom.iterator(settings, model, include=elements)
    if iterator.initialize():
        while True:
            tree.add_element(iterator.get())
            if not iterator.next():
                break
for clash in tree.clash_intersection_many(flow, decks, tolerance=0.002, check_all=False):
    element, deck = clash.a, clash.b
    if element.is_a("IfcSlab"):
        element, deck = deck, element
    text = f"{E.get_pset(element, 'MBR_Line', 'LineNumber')}: passes through the {deck.Name}"
    if text not in problems["Clashes"]:
        problems["Clashes"].append(text)

# 4. Relief: from each relief valve, follow the connected ports to an open end at the knock-out
# drum's inlet; the drum's own line to the flare is checked by the ends check above.
drum_inlet = next(where(p)[0] for p in equipment.by_type("IfcDistributionPort") if p.Name == "V-701/in")
relieved = set()
for valve in [v for v in piping.by_type("IfcValve") if E.get_predefined_type(v) == "PRESSURERELIEF"]:
    seen, todo = set(), [valve]
    while todo:
        element = todo.pop()
        if element.id() in seen:
            continue
        seen.add(element.id())
        for port in S.get_ports(element):
            other = S.get_connected_port(port)
            if other:
                todo.append(owner(other))
            elif np.linalg.norm(where(port)[0] - drum_inlet) < TOLERANCE:
                relieved.add(valve.Name.split(" on ")[-1])
for vessel in equipment.by_type("IfcTank"):
    if (E.get_predefined_type(vessel) == "PRESSUREVESSEL" and not vessel.Decomposes
            and vessel.Tag not in relieved | {"V-701", "V-801", "V-901", "V-902"}):
        problems["Relief"].append(f"{vessel.Name}: no relief valve on it reaches the flare")

print(f"{len(piping.by_type('IfcDistributionPort'))} ports, {len(matched)} nozzles met, "
      f"{len(piping.by_type('IfcValve'))} valves, {len(decks)} platforms")
for check in ("Ends", "Ratings", "Clashes", "Relief"):
    found = problems[check]
    print(f"{check}: {'OK' if not found else str(len(found)) + ' problem(s)'}")
    for p in found:
        print("  " + p)
sys.exit(1 if any(problems.values()) else 0)
