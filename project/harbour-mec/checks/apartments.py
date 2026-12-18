"""Check each apartment's ventilation and heating against the architect's rooms.

Ventilation: an MVHR unit supplies the living room and bedrooms and extracts from the bathroom and
kitchen, and the two must balance, or the flat is pressurised or depressurised against its
neighbours. Heating: every room with an underfloor heating loop, and how much of the room the loop
covers once it has been laid round the stacks.

    python apartments.py MEC-05-coordinated.ifc ../harbour/ARC-31-basement-and-hall.ifc

Licence: GPL-3.0-or-later.
"""
import re
import sys
from collections import defaultdict

import shapely

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.shape
import ifcopenshell.geom

mechanical, architecture = ifcopenshell.open(sys.argv[1]), ifcopenshell.open(sys.argv[2])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def footprint(element):
    """The element's outline in plan, from its triangulated shape."""
    shape = ifcopenshell.geom.create_shape(settings, element)
    v = ifcopenshell.util.shape.get_vertices(shape.geometry)
    f = ifcopenshell.util.shape.get_faces(shape.geometry)
    return shapely.union_all([shapely.Polygon(v[t][:, :2]) for t in f if shapely.Polygon(v[t][:, :2]).area > 1e-9])


supply, extract = defaultdict(float), defaultdict(float)
for terminal in mechanical.by_type("IfcAirTerminal"):
    q = (U.get_pset(terminal, "Pset_AirTerminalOccurrence", "AirFlowRate") or 0) * 3600
    room = re.match(r"(0[45])\.(\d)(\d) supply valve", terminal.Name)
    flat = re.match(r"(0[45])\.0(\d) (bathroom|kitchen) extract valve", terminal.Name)
    if room:
        supply[f"{room[1]}.0{room[2]}"] += q
    elif flat:
        extract[f"{flat[1]}.0{flat[2]}"] += q

print(f"{'Apartment':<10}{'Supply m³/h':>12}{'Extract m³/h':>13}{'Balance':>9}")
for flat in sorted(supply.keys() | extract.keys()):
    balance = round(supply[flat] - extract[flat]) or 0
    print(f"{flat:<10}{supply[flat]:>12.0f}{extract[flat]:>13.0f}{balance:>+9d}")

loops = {l.Name.split()[0]: footprint(l) for l in mechanical.by_type("IfcSpaceHeater")
         if l.Name.endswith("underfloor heating loop")}
rooms = [s for s in architecture.by_type("IfcSpace") if re.fullmatch(r"0[45]\.[1-6]\d", s.Name or "")]
missing = [s.Name for s in rooms if s.Name not in loops]
cover = sorted((loops[s.Name].area / footprint(s).area, s.Name) for s in rooms if s.Name in loops)
print(f"\n{len(rooms)} apartment rooms, {len(rooms) - len(missing)} with a loop; without: {missing or 'none'}")
print("Least covered:", ", ".join(f"{name} {share:.0%}" for share, name in cover[:4]))
