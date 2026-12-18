"""Chapter 103: check the plant's layout against the brief's spacing rules (BRIEF.md § 5).

    python check_spacing.py MBR-EQP.ifc MBR-CIV.ifc

The rules are minimums taken from published loss-prevention guidance, marked illustrative in
the brief: no engineer has checked them for this plant.

1. The flare stands at least 90 m from the control room, edge to edge in plan.
2. The control room stands at least 15 m from the nearest process equipment. Utilities
   (instrument air) aren't process equipment.
3. Storage tanks stand at least one diameter apart, shell to shell, the larger tank's diameter.

Distances are between plan footprints (build/footprints.py), the same shapes the plot plan draws.
Prints every measured distance with its margin, and exits 1 if a rule fails.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import shapely

import ifcopenshell
import ifcopenshell.util.element as E

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "build"))
from footprints import footprints  # noqa: E402

FLARE_TO_CONTROL_ROOM = 90.0
CONTROL_ROOM_TO_PROCESS = 15.0
UTILITIES = {"X-901", "V-901"}

equipment, civil = (ifcopenshell.open(p) for p in sys.argv[1:3])
eqp = footprints(equipment)
civ = footprints(civil)


def by_tag(tag):
    return shapely.union_all([shape for e, (shape, _, _) in eqp.items() if e.Tag == tag])


# The control room: everything on its ground floor (walls, floor, roof), as one footprint.
room = shapely.union_all([shape for e, (shape, _, _) in civ.items() if E.get_container(e).Name == "Ground floor"])

failed = 0


def report(rule, what, distance, minimum):
    global failed
    ok = distance >= minimum - 1e-6
    failed += not ok
    print(f"{'pass' if ok else 'FAIL'}  {rule}: {what}: {distance:.1f} m, minimum {minimum:.0f} m, "
          f"margin {distance - minimum:+.1f} m")


report("Flare to control room", "FL-701", by_tag("FL-701").distance(room), FLARE_TO_CONTROL_ROOM)

tags = sorted({e.Tag for e in eqp if e.Tag} - UTILITIES - {"FL-701"})
nearest = min(tags, key=lambda tag: by_tag(tag).distance(room))
report("Control room to process equipment", f"nearest is {nearest}", by_tag(nearest).distance(room),
       CONTROL_ROOM_TO_PROCESS)

tanks = sorted({e.Tag: e for e in equipment.by_type("IfcTank") if E.get_predefined_type(e) == "STORAGE"}.items())
for i, (a, ea) in enumerate(tanks):
    for b, eb in tanks[i + 1:]:
        sa, sb = by_tag(a), by_tag(b)
        diameter = max(sa.bounds[2] - sa.bounds[0], sb.bounds[2] - sb.bounds[0])
        if sa.distance(sb) < 3 * diameter:   # only neighbours: tanks far apart need no check
            report("Tank to tank", f"{a} and {b}", sa.distance(sb), diameter)

sys.exit(1 if failed else 0)
