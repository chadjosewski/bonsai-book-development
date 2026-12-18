"""ELE, step 6: the electrical model coordinated with the riser shaft (ARC-32), MEC-06 and PLU-06.

The architect's shaft for the office risers takes floor from the meeting rooms on levels 1 to 3, the
refuse store on the ground floor and the living rooms of apartments 04.05 and 05.05, and the
mechanical engineer's MEC-06 moves the risers into it and gives each office floor new connectors
and pipe branches. Every light fitting, detector, socket or control that now stands in the shaft or
touches anything of MEC-06 moves to the nearest clear place in what is left of its room, as ELE-04's
did against MEC-05.

PLU-06 lays the car park's sprinklers out over the whole basement, and a column of heads now runs
along grid x 12, where the basement's cable ladder went north: the ladder, and the ends of the two
it meets, move to x 13.7, between two columns of heads.

And checks/distribution.py (Chapter 77.1) found one sub-main that feeds nothing: ELE-03 gave the
main switchboard a sub-main from itself, because the step that excludes it compared two Python
objects for the same IFC entity with `is`, which two lookups of one entity don't reliably pass; `==`
does. The circuit goes. Its rooms check found the three plant rooms in the basement without an
emergency luminaire, where someone working on the plant in a power cut must see to make it safe:
each gets one, on the car park board's second emergency circuit.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

from shapely.geometry import Point, box

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.util.element as U
import ifcopenshell.util.placement
import ifcopenshell.util.system

import consult as C
import coordinate
import s04_construction as E
from s05_coordinated import DEVICES

CHECKPOINT = "ELE-05-riser-shaft"
PROJECT = HERE.parent.parent
ARCHITECTURE = PROJECT / "harbour/ARC-32-riser-shaft.ifc"
SHAFT = box(15.75, 15.0, 19.85, 16.415)      # ARC-32's shaft, walls included
PLANT_ROOMS = ("U1.04", "U1.05", "U1.06")    # water and sprinkler valves, substation, electrical room
LADDER_X = 13.7                              # between PLU-06's heads at x 12.0 and 15.4


def build(model):
    # The car park's ladder, off the line of sprinkler heads.
    ladder = next(t for t in model.by_type("IfcCableCarrierSegmentType") if t.Name == "LAD-300")
    power = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Power")
    for name, a, b in (("B1 cable ladder 1", (LADDER_X, 17.2, -1.0), (LADDER_X, 27.6, -1.0)),
                       ("B1 cable ladder 2", (LADDER_X, 17.2, -1.0), (34.0, 17.2, -1.0)),
                       ("B1 cable ladder 3", (LADDER_X, 17.2, -1.0), (10.2, 17.2, -1.0))):
        old = next(e for e in model.by_type("IfcCableCarrierSegment") if e.Name == name)
        container = U.get_container(old)
        ifcopenshell.api.root.remove_product(model, product=old)
        new = C.segment(model, "IfcCableCarrierSegment", ladder, container, a, b, (0.3, 0.06), name)
        ifcopenshell.api.system.assign_system(model, products=[new], system=power)

    # The main switchboard's sub-main from itself.
    loop = next(c for c in model.by_type("IfcDistributionCircuit") if c.Name == "Sub-main MSB main switchboard")
    for breaker in [e for e in ifcopenshell.util.system.get_system_elements(loop) if e.is_a("IfcProtectiveDevice")]:
        ifcopenshell.api.root.remove_product(model, product=breaker)
    ifcopenshell.api.system.remove_system(model, system=loop)

    E.ARC = ARCHITECTURE                       # the rooms as the shaft has left them
    spaces = E.rooms()

    # An emergency luminaire in each plant room, copied from the car park's.
    template = next(f for f in model.by_type("IfcLightFixture") if f.Name == "U1.07 emergency luminaire 1")
    z = ifcopenshell.util.placement.get_local_placement(template.ObjectPlacement)[2, 3]
    circuit = next(c for c in model.by_type("IfcDistributionCircuit") if c.Name == "B1 DB car park emergency 2")
    for building, level, number, name, outline, floor, height in spaces:
        if number in PLANT_ROOMS:
            fitting = ifcopenshell.api.root.copy_class(model, product=template)
            fitting.Name = f"{number} emergency luminaire 1"
            x, y = outline.centroid.coords[0]
            matrix = ifcopenshell.util.placement.get_local_placement(template.ObjectPlacement)
            matrix[0, 3], matrix[1, 3], matrix[2, 3] = x, y, z
            ifcopenshell.api.geometry.edit_object_placement(model, product=fitting, matrix=matrix, is_si=True)
            for group in [r.RelatingGroup for r in fitting.HasAssignments if r.is_a("IfcRelAssignsToGroup")]:
                ifcopenshell.api.system.unassign_system(model, products=[fitting], system=group)   # copied with it
            ifcopenshell.api.system.assign_system(model, products=[fitting], system=circuit)
    obstacles = coordinate.Obstacles(
        coordinate.boxes(PROJECT / "harbour-mec/MEC-06-riser-shaft.ifc")
        + coordinate.boxes(PROJECT / "harbour-plu/PLU-06-car-park-sprinklers.ifc")
        + coordinate.boxes(PROJECT / "harbour-str/STR-02-analysis.ifc", keep=lambda e: e.is_a() in ("IfcBeam", "IfcColumn"))
        + coordinate.boxes(ARCHITECTURE, keep=lambda e: "riser shaft wall" in (e.Name or "")))
    mine = {g: (lo, hi) for g, _, lo, hi in coordinate.boxes(model, keep=lambda e: e.is_a() in DEVICES)}
    moved = stuck = 0
    for element in [e for cls in DEVICES for e in model.by_type(cls)]:
        lo, hi = mine.get(element.GlobalId, (None, None))
        if lo is None:
            continue
        x, y = (lo[:2] + hi[:2]) / 2
        in_shaft = SHAFT.contains(Point(x, y)) and U.get_container(element).Name != "B1"
        if not in_shaft and not obstacles.hit(lo, hi):
            continue
        level = U.get_container(element).Name
        # The room it is in, or, in the shaft, the one the shaft took the floor from: the nearest on its storey.
        here = [s[4] for s in spaces if s[1] == level and s[4].distance(Point(x, y)) < 2.0]
        room = min(here, key=lambda r: r.distance(Point(x, y))) if here else None
        step = obstacles.clear(lo, hi, inside=room.buffer(-0.05) if room is not None else None, reach=3.0)
        if step is None:
            stuck += 1
            print(f"    no clear place: {element.Name}")
            continue
        matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
        matrix[0, 3] += step[0]
        matrix[1, 3] += step[1]
        ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix, is_si=True)
        moved += 1
    print(f"    moved {moved} devices clear; {stuck} found no clear place in their rooms")
    return model
