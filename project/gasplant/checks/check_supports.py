"""Chapter 105: check that every line is held at least every span of its size, across the models.

    python check_supports.py MBR-PIP-C01.ifc MBR-STR-C01.ifc

For every horizontal run of pipe above grade, the supports under or over it (any element in the steel
model whose MBR_Support names the line: shoes, hangers) are measured along it, and the longest
unsupported length, ends included, is compared with the line's span from ASME B31.1's suggested spans:
the water column for liquid services, the gas column for gas. A run's ends are its bends, held by the
runs either side or the nozzle it rises to.

Runs on the pipe rack are held by its frames, 6 m apart, and lines of DN50 and under are supported in
the field from the steel and larger lines around them, as the piping general notes say: both are
listed, not failed.

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.util.placement

SPAN = {
    "liquid": [(25, 2.1), (50, 3.0), (80, 3.7), (100, 4.3), (150, 5.2), (200, 5.8), (250, 6.4), (300, 7.0), (400, 8.2)],
    "gas": [(25, 2.7), (50, 4.0), (80, 4.6), (100, 5.2), (150, 6.4), (200, 7.3), (250, 8.2), (300, 9.1), (400, 10.7)]}
LIQUID = {"CO", "PW", "TG", "DR"}
RACK_X, RACK_Y, TIERS = (31.0, 97.0), (36.0, 42.0), (5.0, 7.0)

piping, steel = (ifcopenshell.open(p) for p in sys.argv[1:3])


def span(number):
    dn, service = int(number.split("-")[0]), number.split("-")[1]
    return next(s for d, s in SPAN["liquid" if service in LIQUID else "gas"] if dn <= d)


# Horizontal segments, per line, as (axis, offset across, z, start, end) along their axis.
runs = collections.defaultdict(list)
for seg in piping.by_type("IfcPipeSegment"):
    number = seg.Name.split(" ")[0]
    m = ifcopenshell.util.placement.get_local_placement(seg.ObjectPlacement)
    origin, axis = m[:3, 3], m[:3, 2]
    if abs(axis[2]) > 1e-6 or origin[2] < 0.3:
        continue
    depth = seg.Representation.Representations[0].Items[0].Depth
    k = 0 if abs(axis[0]) > 0.5 else 1
    a, b = origin[k], origin[k] + axis[k] * depth
    runs[(number, k, round(origin[1 - k], 3), round(origin[2], 3))].append((min(a, b), max(a, b)))

supports = collections.defaultdict(list)
for e in steel.by_type("IfcElement"):
    line = E.get_pset(e, "MBR_Support", "LineNumber")
    if line:
        supports[line].append(ifcopenshell.util.placement.get_local_placement(e.ObjectPlacement)[:3, 3])

failures, notes, checked = [], [], 0
for (number, k, across, z), pieces in sorted(runs.items()):
    pieces.sort()
    merged = [list(pieces[0])]
    for a, b in pieces[1:]:   # a valve, a tee or an instrument between two segments: still one run
        if a - merged[-1][1] < 1.5:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    for a, b in merged:
        if b - a < 1.0:
            continue
        held = sorted(p[k] for p in supports[number]
                      if abs(p[1 - k] - across) < 0.3 and a - 0.01 <= p[k] <= b + 0.01)
        marks = [a] + held + [b]
        gap = max(q - p for p, q in zip(marks, marks[1:]))
        checked += 1
        if gap <= span(number) + 0.01:
            continue
        mid = (a + b) / 2
        plan = (mid, across) if k == 0 else (across, mid)
        on_rack = RACK_X[0] <= plan[0] <= RACK_X[1] and RACK_Y[0] <= plan[1] <= RACK_Y[1] and \
            any(abs(z - t) < 0.4 for t in TIERS)
        text = f"{number} at +{z:.2f}, {'x' if k == 0 else 'y'} {a:.1f}–{b:.1f}: {gap:.1f} m unsupported, span {span(number):.1f} m"
        if on_rack:
            notes.append(text + " (on the rack)")
        elif int(number.split("-")[0]) <= 50:
            notes.append(text + " (small bore, field supported)")
        else:
            failures.append(text)

print(f"{checked} runs, {sum(map(len, supports.values()))} supports")
for text in notes:
    print("  note: " + text)
for text in failures:
    print("  " + text)
print("Supports: " + ("OK" if not failures else f"{len(failures)} run(s) over span"))
sys.exit(1 if failures else 0)
