"""Chapter 75's airflow check, for any issue of the mechanical model: the airflow in every duct from
the terminals downstream of it, each duct's velocity against the project's limits, a size for every
duct over its limit, and the scope of what was checked: how many terminals reach a riser, how many
ducts the walk visited, and how many ducts and terminals have no ports at all.

    python airflow.py MEC-06-riser-shaft.ifc [--top 12]

It's the same walk as the one printed in Chapter 75, with the same rules:
- a terminal with no AirFlowRate is reported as unknown, not counted as zero; a zero is a zero, and a
  negative airflow stops the check;
- an element with two connected inlets (SINK ports) stops the check: which way the air comes is
  ambiguous;
- a path that comes back to an element it has already passed stops the check;
- a duct's section comes from its type's Pset_DuctSegmentTypeCommon, or a type name that follows the
  convention exactly (SD-RECT-500x300, SD-RD-125); anything else stops the check;
- a riser is a duct whose name contains "riser", in any case; every other duct is in a ceiling;
- a demand wider than the largest standard size is reported for the engineer, not left out.

Tests: python test_airflow.py

Licence: GPL-3.0-or-later.
"""
import argparse
import math
import re
from collections import defaultdict

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.system as S

# The project's velocity limits, in m/s: this project's assumptions, not a standard.
LIMITS = {"riser": 6.0, "ceiling": 5.0}
WIDTHS = range(200, 3100, 100)          # the standard widths, mm


class CheckError(Exception):
    pass


def limit(element):
    return LIMITS["riser"] if "riser" in (element.Name or "").lower() else LIMITS["ceiling"]


def upstream(element):
    """The element the air comes from: the one connected to this element's inlet (SINK) port."""
    inlets = [S.get_connected_port(p) for p in S.get_ports(element) if p.FlowDirection == "SINK"]
    inlets = [p for p in inlets if p]
    if len(inlets) > 1:
        raise CheckError(f"{element.Name} has {len(inlets)} connected inlets: which way does the air come?")
    return S.get_port_element(inlets[0]) if inlets else None


def walk(model):
    """Each element's airflow (m³/s), the terminals with no airflow, and the end of each terminal's path."""
    flow, unknown, ends = defaultdict(float), [], {}
    for terminal in model.by_type("IfcAirTerminal"):
        q = U.get_pset(terminal, "Pset_AirTerminalOccurrence", "AirFlowRate")
        if q is None:
            unknown.append(terminal.Name)
            continue
        if q < 0:
            raise CheckError(f"{terminal.Name} has a negative airflow, {q}")
        element, seen, last = terminal, set(), terminal
        while element is not None:
            if element.id() in seen:
                raise CheckError(f"The path from {terminal.Name} loops back to {element.Name}")
            seen.add(element.id())
            flow[element] += q
            last, element = element, upstream(element)
        ends[terminal] = last
    return flow, unknown, ends


def section(element):
    """The duct's section in m²: from its type's properties, or a type name that follows the convention."""
    kind = U.get_type(element)
    common = U.get_pset(kind, "Pset_DuctSegmentTypeCommon") or {} if kind else {}
    w, h = common.get("NominalDiameterOrWidth"), common.get("NominalHeight")
    if w and h:
        return w * h
    name = kind.Name if kind else ""
    if match := re.fullmatch(r"SD-RECT-(\d+)x(\d+)", name):
        return int(match[1]) / 1000 * int(match[2]) / 1000
    if match := re.fullmatch(r"SD-RD-(\d+)", name):
        return math.pi * (int(match[1]) / 2000) ** 2
    raise CheckError(f"{element.Name}: no size in its type's properties or name ({name or 'no type'})")


def depth(element):
    match = re.fullmatch(r"SD-RECT-\d+x(\d+)", U.get_type(element).Name)
    return int(match[1]) / 1000 if match else math.sqrt(section(element))


def suggest(element, q):
    """The narrowest standard width at the duct's depth within its limit, or None if there's none."""
    d = depth(element)
    return next((w for w in WIDTHS if q / (w / 1000 * d) <= limit(element)), None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("--top", type=int, default=12)
    args = parser.parse_args()
    model = ifcopenshell.open(args.model)
    try:
        flow, unknown, ends = walk(model)
        ducts = sorted((e for e in flow if e.is_a("IfcDuctSegment")), key=lambda e: -flow[e])
        print(f"{'Segment':<30}{'Flow (m³/h)':>12}{'Size':>10}{'v (m/s)':>9}")
        fast = []
        for i, element in enumerate(ducts):
            v = flow[element] / section(element)
            if v > limit(element):
                fast.append(element)
            if i < args.top:
                print(f"{element.Name:<30}{flow[element] * 3600:>12.0f}{U.get_type(element).Name[8:]:>10}{v:>9.1f}"
                      f"{f'  over {limit(element):g}' if v > limit(element) else ''}")
    except CheckError as error:
        raise SystemExit(f"Check stopped: {error}")

    all_ducts = model.by_type("IfcDuctSegment")
    terminals = model.by_type("IfcAirTerminal")
    risers = defaultdict(list)
    for terminal, end in ends.items():
        if end.is_a("IfcDuctSegment") and "riser" in (end.Name or "").lower():
            risers[end.Name].append(terminal)
    print(f"… {len(ducts)} of {len(all_ducts)} ducts carry air; {len(fast)} over their limit")
    for name, served in sorted(risers.items()):
        total = sum(U.get_pset(t, "Pset_AirTerminalOccurrence", "AirFlowRate") for t in served) * 3600
        print(f"{len(served)} of {len(terminals)} terminals reach {name}: {total:,.0f} m³/h there; the walk ends at it")
    print(f"{len(unknown)} terminals with no airflow")
    print(f"{sum(1 for e in all_ducts if not S.get_ports(e))} ducts and "
          f"{sum(1 for e in terminals if not S.get_ports(e))} terminals with no ports: outside the network, not checked")
    open_ends = [p for e in model.by_type("IfcDistributionFlowElement") for p in S.get_ports(e)
                 if not S.get_connected_port(p)]
    print(f"{len(open_ends)} unconnected ports")
    for element in fast:
        width = suggest(element, flow[element])
        print(f"{element.Name}: " + (f"{width}x{depth(element) * 1000:.0f} for {limit(element):g} m/s" if width
                                     else f"wider than {WIDTHS[-1]} mm: for the engineer"))


if __name__ == "__main__":
    main()
