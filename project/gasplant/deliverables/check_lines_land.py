"""Chapter 105: check the model's piping against the line list: does each line land on the nozzles the
list says it joins?

    python check_lines_land.py MBR-federated.ifc ../lines.csv

The piping and the equipment are separate models, so a pipe's open end isn't connected to its
nozzle by a relationship: it lands on it. This finds, for every line, the nozzles (equipment ports)
its open ends land on, within 5 mm, and compares them with the line list's From and To. A pig trap is
an IfcPipeFitting, so its connections are relationships; they count too.

Licence: GPL-3.0-or-later.
"""
import collections
import csv
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P
import ifcopenshell.util.system as S

model_path, lines_path = sys.argv[1:3]
model = ifcopenshell.open(model_path)
PIPING = ("IfcPipeSegment", "IfcPipeFitting", "IfcValve", "IfcSensor")


def equipment(e):
    """Equipment has nozzles; a pig trap is a pipe fitting in IFC, but it's equipment on the flow diagram."""
    return e.is_a() not in PIPING or U.get_predefined_type(e) == "PIGTRAP"   # from its type, USERDEFINED



def where(port):
    return P.get_local_placement(port.ObjectPlacement)[:3, 3]


# Nozzles: the equipment's ports, named "<tag>/<nozzle>" as in the line list.
nozzles = [(p.Name, where(p)) for e in model.by_type("IfcDistributionElement") if equipment(e)
           for p in S.get_ports(e)]
points = np.array([w for _, w in nozzles])

# Each line's open ends: the ports of its pipes, fittings and valves with nothing connected.
ends = collections.defaultdict(list)
for e in model.by_type("IfcDistributionElement"):
    if equipment(e):
        continue
    line = U.get_pset(e, "MBR_Line", "LineNumber")
    for port in S.get_ports(e):
        other = S.get_connected_port(port)
        if line and (other is None or equipment(other.Nests[0].RelatingObject)):
            ends[line].append(where(port))      # an open end, or one connected to a pig trap

found = {}
for line, positions in ends.items():
    landed = set()
    for w in positions:
        d = np.linalg.norm(points - w, axis=1)
        if d.min() < 0.005:
            landed.add(nozzles[int(d.argmin())][0])
        else:
            landed.add("(open end)")
    found[line] = landed

listed = {r["Line"]: r for r in csv.DictReader(open(lines_path, encoding="utf-8"))}
agree, problems = 0, []
for line, row in listed.items():
    expected = {x for x in (row["From"], row["To"]) if not x.startswith("bl:") and "/" in x}
    got = found.get(line, set()) - {"(open end)"}
    if expected <= got:
        agree += 1
    else:
        problems.append(f"{line}: listed {sorted(expected)}, lands on {sorted(got) or 'nothing'}")
print(f"{len(listed)} lines in the list; {agree} land on the nozzles the list gives")
# An open end that lands on no nozzle but on another pipe's port: two parts that touch and aren't joined.
piping_ports = [(p, where(p)) for e in model.by_type("IfcDistributionElement") if not equipment(e)
                for p in S.get_ports(e)]
for line, positions in ends.items():
    for w in positions:
        if np.linalg.norm(points - w, axis=1).min() < 0.005:
            continue
        for other, x in piping_ports:
            owner = other.Nests[0].RelatingObject
            if np.linalg.norm(x - w) < 0.005 and U.get_pset(owner, "MBR_Line", "LineNumber") != line:
                print(f"  {line} ends at {owner.Name}, touching it, but not connected")
for p in problems:
    print("  " + p)
