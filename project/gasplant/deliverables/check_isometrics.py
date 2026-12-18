"""Check an issue's isometrics, PCFs and spool lists against the line register (Chapter 105.1).

The register is the issue's line list, lines-C01.csv. Every line in it must have a sketch, a PCF and a
spool list, and be in the model; nothing must be there that isn't in it. For each line, the class in
its number (the penultimate token, 300-PG-1003-C1-N is C1) must be what the sketch prints, with the
rating pipe-classes.csv gives that class, and what the PCF's PIPING-SPEC says.

    python check_isometrics.py ../lines-C01.csv ../pipe-classes.csv ../MBR-PIP-C01.ifc C01

Exits with 1 and lists every problem if anything doesn't match. Try it on a copy of C01: delete one
sketch, change one rating in a sketch, add an old sketch, and each shows up.

Licence: GPL-3.0-or-later.
"""
import collections
import csv
import pathlib
import re
import sys

import ifcopenshell
import ifcopenshell.util.element as E

register_path, classes_path, model_path, folder = sys.argv[1:5]
folder = pathlib.Path(folder)
problems = []

ids = [r["Line"] for r in csv.DictReader(open(register_path, encoding="utf-8"))]
twice = [i for i, n in collections.Counter(ids).items() if n > 1]
if twice:
    sys.exit(f"FAIL  in the register twice: {', '.join(twice)}: stopped.")
register = set(ids)
ratings = {r["Class"]: r["Rating"] for r in csv.DictReader(open(classes_path, encoding="utf-8"))}

model = ifcopenshell.open(model_path)
in_model = {E.get_pset(e, "MBR_Line", "LineNumber") for e in model.by_type("IfcPipeSegment")} - {None}
found = {
    "model": in_model,
    "sketch": {p.stem for p in folder.glob("*.svg") if not p.stem.startswith("MBR-")},
    "PCF": {p.stem for p in folder.glob("*.pcf")},
    "spool list": {p.name[:-len("-spools.csv")] for p in folder.glob("*-spools.csv")},
}
for what, have in found.items():
    for line in sorted(register - have):
        problems.append(f"{line}: in the register, no {what}")
    for line in sorted(have - register):
        problems.append(f"{line}: a {what}, not in the register")

for line in sorted(register):
    code = line.split("-")[-2]
    if code not in ratings:
        problems.append(f"{line}: class {code} isn't in pipe-classes.csv")
        continue
    expected = f"{code}, {ratings[code]}"
    svg = folder / f"{line}.svg"
    if svg.exists():
        printed = re.search(r"Pipe class</text><text[^>]*>([^<]*)", svg.read_text(encoding="utf-8"))
        if not printed or printed.group(1) != expected:
            problems.append(f"{line}: the sketch prints {printed.group(1) if printed else 'no class'}, expected {expected}")
    pcf = folder / f"{line}.pcf"
    if pcf.exists():
        spec = re.search(r"PIPING-SPEC (\S+)", pcf.read_text(encoding="utf-8"))
        if not spec or spec.group(1) != code:
            problems.append(f"{line}: the PCF says {spec.group(1) if spec else 'no PIPING-SPEC'}, expected {code}")

print(f"{len(register)} lines in the register; {len(in_model)} in the model, {len(found['sketch'])} sketches, "
      f"{len(found['PCF'])} PCFs, {len(found['spool list'])} spool lists")
for problem in problems:
    print(f"FAIL  {problem}")
print("PASS  every line matches" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
