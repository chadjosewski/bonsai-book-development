"""Check the electrical devices room by room, against the architect's rooms: every room the brief
lights has a light fitting, every apartment room a socket, every bedroom and apartment hall a smoke
alarm (LBO BW § 15 (7): rooms people sleep in, and the corridors that lead from them), and every
circulation space and plant room an emergency luminaire. And the other way round: any device that
stands in no room at all, in a shaft or a wall.

    python rooms.py ../ELE-05-riser-shaft.ifc ../../harbour/ARC-32-riser-shaft.ifc

Licence: GPL-3.0-or-later.
"""
import sys
from collections import defaultdict

from shapely.geometry import Point, Polygon

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

electrical, architecture = ifcopenshell.open(sys.argv[1]), ifcopenshell.open(sys.argv[2])
UNLIT = ("shop", "Parking bay")                       # let as shells, or part of the car park
APARTMENT = ("Living and kitchen", "Bedroom", "Hall", "Bathroom")
SLEEP_OR_ESCAPE = ("Bedroom", "Hall")
EMERGENCY = ("core", "lobby", "Corridor", "Car park", "Electrical room", "District heating substation",
             "Water and sprinkler valves", "Market hall", "Hall under the gallery")


def kind(element):
    if element.is_a("IfcLightFixture"):
        return "emergency" if "emergency" in element.Name else "light"
    if element.is_a("IfcOutlet"):
        return "socket"
    if element.is_a("IfcSensor"):
        return "smoke alarm" if "smoke alarm" in element.Name else "detector"
    return None


devices = defaultdict(list)
for element in electrical.by_type("IfcDistributionElement"):
    if kind(element) and U.get_container(element):
        devices[U.get_container(element).Name].append((kind(element), Point(P.get_local_placement(element.ObjectPlacement)[:2, 3])))

missing = defaultdict(list)
rooms = 0
for space in architecture.by_type("IfcSpace"):
    name = space.LongName or ""
    if any(word in name for word in UNLIT):
        continue
    rooms += 1
    outline = Polygon([p[:2] for p in space.Representation.Representations[0].Items[0].SweptArea.OuterCurve.Points.CoordList])
    outline = outline.buffer(0.05)
    here = {k for k, point in devices[U.get_aggregate(space).Name] if outline.contains(point)}
    label = f"{space.Name} {name}"
    if not here & {"light", "emergency"}:
        missing["a light fitting"].append(label)
    if name.startswith(APARTMENT) and space.Name[:2] in ("04", "05") and "socket" not in here and name != "Hall":
        missing["a socket"].append(label)
    if name.startswith(SLEEP_OR_ESCAPE) and space.Name[:2] in ("04", "05") and "smoke alarm" not in here:
        missing["a smoke alarm"].append(label)
    if any(word in name for word in EMERGENCY) and "emergency" not in here:
        missing["an emergency luminaire"].append(label)

outlines = defaultdict(list)
for space in architecture.by_type("IfcSpace"):
    outlines[U.get_aggregate(space).Name].append(Polygon(
        [p[:2] for p in space.Representation.Representations[0].Items[0].SweptArea.OuterCurve.Points.CoordList]).buffer(0.3))
for storey, found in devices.items():
    if storey not in outlines:
        continue                                      # the roof: the array and the plant, not rooms
    for what, point in found:
        if not any(o.contains(point) for o in outlines[storey]):
            missing["a room: devices"].append(f"{storey} {what} at ({point.x:.2f}, {point.y:.2f})")

print(f"{rooms} rooms checked")
for what, labels in missing.items():
    print(f"Without {what}: {len(labels)}" if not what.startswith("a room") else f"In no room: {len(labels)}")
    for label in labels[:6]:
        print(f"  {label}")
    if len(labels) > 6:
        print("  …")
if not missing:
    print("Every room has what it needs")
