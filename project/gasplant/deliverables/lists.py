"""Chapter 105: the line list and the equipment list, read from the models.

    python lists.py MBR-PIP.ifc MBR-EQP.ifc

Writes MBR-line-list.csv and MBR-equipment-list.csv. Every value comes from the IFC: a line's
size, service, class, rating and insulation from the properties on its elements, its length from
its pipe segments, and its ends from the nozzles its open ports meet.

Licence: GPL-3.0-or-later.
"""
import collections
import csv
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.util.placement
import ifcopenshell.util.system as S

piping, equipment = ifcopenshell.open(sys.argv[1]), ifcopenshell.open(sys.argv[2])


def where(port):
    return ifcopenshell.util.placement.get_local_placement(port.ObjectPlacement)[:3, 3]


nozzles = [(p.Name, where(p)) for p in equipment.by_type("IfcDistributionPort")]
lines = collections.defaultdict(list)
for element in piping.by_type("IfcDistributionFlowElement") + piping.by_type("IfcSensor"):
    number = E.get_pset(element, "MBR_Line", "LineNumber")
    if number:
        lines[number].append(element)

rows = []
for number in sorted(lines, key=lambda n: n.split("-")[2]):
    elements = lines[number]
    data = E.get_pset(elements[0], "MBR_Line")
    segments = [e for e in elements if e.is_a("IfcPipeSegment")]
    length = sum(E.get_pset(e, "Qto_PipeSegmentBaseQuantities", "Length") or
                 e.Representation.Representations[0].Items[0].Depth for e in segments)
    ends = []
    for e in elements:
        for port in S.get_ports(e):
            other = S.get_connected_port(port)
            if other:   # joined to another line: name what it meets there, a control valve or a tee
                o = other.Nests[0].RelatingObject
                theirs = E.get_pset(o, "MBR_Line", "LineNumber")
                if theirs and theirs != number:
                    if o.is_a("IfcValve") and o.Tag:   # a control or relief valve at a spec break
                        ends.append(o.Tag)
                    elif o.is_a("IfcPipeFitting") and E.get_predefined_type(o) == "JUNCTION" and other.Name:
                        ends.append(f"{other.Name} on {theirs}")   # a branch, at its header's tee
                continue
            if True:
                hit = [n for n, p in nozzles if np.linalg.norm(p - where(port)) < 0.005]
                ends.append(hit[0] if hit else f"open at {e.Name}")
        if e.is_a("IfcPipeFitting") and E.get_predefined_type(e) in ("OBSTRUCTION", "BATTERYLIMIT"):
            ends.append(e.Tag)
        if e.is_a("IfcValve") and E.get_predefined_type(e) in ("REGULATING", "PRESSURERELIEF"):
            ends.append(e.Tag)
    rating = E.get_pset(E.get_type(segments[0]), "MBR_PipeClass", "Rating")
    counts = collections.Counter(E.get_predefined_type(e) if e.is_a("IfcPipeFitting") else e.is_a()[3:] for e in elements)
    rows.append({"Line": number, "Size": data["NominalDiameter"], "Service": data["Service"], "Class": data["PipeClass"],
                 "Rating": rating, "Insulation": data["Insulation"], "Ends": " / ".join(dict.fromkeys(ends)),
                 "Length (m)": f"{length:.1f}", "Bends": counts.get("BEND", 0), "Tees": counts.get("JUNCTION", 0),
                 "Valves": counts.get("Valve", 0), "Instruments": counts.get("Sensor", 0)})
with open("MBR-line-list.csv", "w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

items = []
for element in sorted(equipment.by_type("IfcElement"), key=lambda e: (e.Tag or "", e.Name)):
    type_ = E.get_type(element)
    data = E.get_pset(type_, "MBR_Equipment") if type_ else None
    if not data:
        continue
    items.append({"Tag": data["Tag"], "Service": data["Service"], "IFC class": element.is_a(),
                  "Type": E.get_predefined_type(element), "Size": data["Size"], "Design pressure": data["DesignPressure"],
                  "Design temperature": data["DesignTemperature"],
                  "Nozzles": len(S.get_ports(element)), "Area": element.ContainedInStructure[0].RelatingStructure.Name})
with open("MBR-equipment-list.csv", "w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(items[0]))
    writer.writeheader()
    writer.writerows(items)
print(f"{len(rows)} lines, {sum(float(r['Length (m)']) for r in rows):.0f} m of pipe; {len(items)} items of equipment")
