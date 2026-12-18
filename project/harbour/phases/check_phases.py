"""Check a refurbishment's phases, and total what's demolished and what's new (Chapter 46).

Every element in the building has exactly one Status; an assembly's parts agree; no new window or
door sits in a wall that's demolished, or in an opening it shares; then volumes and counts by
Status and class.

    python check_phases.py ARC-09-warehouse-phases.ifc "Building B"

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.shape

model = ifcopenshell.open(sys.argv[1])
building = next(b for b in model.by_type("IfcBuilding") if b.Name == sys.argv[2])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def statuses(element):
    for properties in U.get_psets(element).values():
        if "Status" in properties:
            return tuple(properties["Status"])
    return ()


elements = [e for e in U.get_decomposition(building)
            if e.is_a("IfcElement") and not e.is_a("IfcFeatureElement")]
problems = []
for e in elements:
    found = statuses(e)
    if e.is_a("IfcElementAssembly"):
        parts = {statuses(p) for p in U.get_decomposition(e)}
        if len(parts) != 1 or len(next(iter(parts))) != 1:
            problems.append(f"{e.Name}: its parts have {sorted(parts)}")
    elif len(found) != 1:
        problems.append(f"{e.Name}: {len(found)} statuses {found}")

for opening in [e for e in U.get_decomposition(building) if e.is_a("IfcOpeningElement")]:
    fillings = [r.RelatedBuildingElement for r in opening.HasFillings]
    host = opening.VoidsElements[0].RelatingBuildingElement
    if len(fillings) > 1:
        problems.append(f"{host.Name}: an opening with {len(fillings)} fillings")
    for f in fillings:
        if statuses(f) == ("NEW",) and statuses(host) == ("DEMOLISH",):
            problems.append(f"{f.Name}: new, in {host.Name}, which is demolished")

print(f"{len(elements)} elements, {len(problems)} problems")
for p in problems:
    print("  ", p)

totals = collections.defaultdict(lambda: [0, 0.0])
for e in elements:
    if e.is_a("IfcElementAssembly") or not e.Representation or len(statuses(e)) != 1:
        continue
    volume = ifcopenshell.util.shape.get_volume(ifcopenshell.geom.create_shape(settings, e).geometry)
    key = (statuses(e)[0], e.is_a())
    totals[key][0] += 1
    totals[key][1] += volume
for (status, cls), (count, volume) in sorted(totals.items()):
    print(f"{status:<9} {cls:<26} {count:4}  {volume:8.1f} m³")
