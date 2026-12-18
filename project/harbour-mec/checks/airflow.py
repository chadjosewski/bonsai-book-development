"""Chapter 75's airflow check, for any issue of the mechanical model: the airflow in every duct
from the diffusers downstream of it, each duct's velocity, the ports left unconnected, and a size
for every duct faster than the limit.

    python airflow.py MEC-05-coordinated.ifc [--top 12]

Licence: GPL-3.0-or-later.
"""
import argparse
import math
from collections import defaultdict

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.system as S

parser = argparse.ArgumentParser()
parser.add_argument("model")
parser.add_argument("--top", type=int, default=12)
args = parser.parse_args()
model = ifcopenshell.open(args.model)
LIMIT = {"riser": 6.0, "duct": 5.0}       # m/s: quiet enough in a shaft, and over an office ceiling


def upstream(element):
    """The element the air comes from: the one connected to this element's inlet (SINK) port."""
    for port in S.get_ports(element):
        if port.FlowDirection == "SINK":
            other = S.get_connected_port(port)
            if other:
                return S.get_port_element(other)


flow = defaultdict(float)
for terminal in model.by_type("IfcAirTerminal"):
    q = U.get_pset(terminal, "Pset_AirTerminalOccurrence", "AirFlowRate")
    element = terminal
    while q and element is not None:
        flow[element] += q
        element = upstream(element)


def size(element):
    """(width, depth) in metres from the type name, SD-RECT-500x300; a round duct, SD-RD-125, as its area's square."""
    name = U.get_type(element).Name.split("-")[-1]
    if "x" in name:
        return tuple(int(v) / 1000 for v in name.split("x"))
    side = math.sqrt(math.pi) * int(name) / 2000
    return side, side


ducts = sorted((e for e in flow if e.is_a("IfcDuctSegment")), key=lambda e: -flow[e])
print(f"{'Segment':<30}{'Flow (m³/h)':>12}{'Size':>10}{'v (m/s)':>9}")
fast = []
for element in ducts:
    w, d = size(element)
    v = flow[element] / (w * d)
    limit = LIMIT["riser" if "riser" in element.Name else "duct"]
    if v > limit:
        fast.append((element, d, limit))
    if ducts.index(element) < args.top:
        print(f"{element.Name:<30}{flow[element] * 3600:>12.0f}{U.get_type(element).Name[8:]:>10}{v:>9.1f}"
              f"{'  fast' if v > limit else ''}")
print(f"… {len(ducts)} ducts carry air; {len(fast)} faster than the limit")

open_ends = [p for e in model.by_type("IfcDistributionFlowElement") for p in S.get_ports(e)
             if not S.get_connected_port(p)]
print(f"{len(open_ends)} unconnected ports")

for element, depth, limit in fast:
    width = next(w for w in range(200, 3000, 100) if flow[element] / (w / 1000 * depth) <= limit)
    print(f"{element.Name}: {width}x{depth * 1000:.0f} for {limit:g} m/s")
