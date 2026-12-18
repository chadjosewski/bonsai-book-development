"""Compare an IFC file before and after another program saved it, line by line (Chapter 70).

    python compare_roundtrip.py ARC-28-sustainability.ifc native-save.ifc

Counts the entities, then sorts each changed line into one whose only change is how its numbers
are written, and one that says something different. Line endings are ignored.

Licence: GPL-3.0-or-later.
"""
import re
import sys

NUMBER = re.compile(r"-?\d+\.\d*(?:E[-+]?\d+)?")


def data(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    return [line for line in lines[lines.index("DATA;"):] if line.startswith("#")]


before, after = data(sys.argv[1]), data(sys.argv[2])
print(f"entities: {len(before)} before, {len(after)} after")
digits, changed, largest = 0, [], 0.0
for old, new in zip(before, after):
    if old == new:
        continue
    a, b = NUMBER.findall(old), NUMBER.findall(new)
    if NUMBER.sub("#", old) == NUMBER.sub("#", new) and len(a) == len(b):
        digits += 1
        largest = max([largest] + [abs(float(x) - float(y)) for x, y in zip(a, b)])
    else:
        changed.append((old, new))
print(f"{digits} lines differ only in how numbers are written, by at most {largest:.1e}")
print(f"{len(changed)} lines say something different:")
for old, new in changed:
    print(f"  - {old[:110]}\n  + {new[:110]}")
