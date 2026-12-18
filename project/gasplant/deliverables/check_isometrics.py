"""Check an issue's isometrics, PCFs and spool lists against the line register (Chapter 105.1).

The register is the issue's line list, lines-C01.csv. Every line in it must have a sketch, a PCF and a
spool list, and be in the model; nothing must be there that isn't in it. For each line:
- the sketch's title is the line, and it prints the class in the line's number (the penultimate
  token, 300-PG-1003-C1-N is C1) with the rating pipe-classes.csv gives that class;
- the PCF's PIPELINE-REFERENCE is the line, and its PIPING-SPEC is the class;
- the spool list has the expected columns, at least one row, only rows for this line, each spool
  named once, a known kind and a length; and it's the same rows as the combined spool list's;
- the pipe in the spool list adds up to the pipe in the PCF (from its PIPE end points), within the
  rounding of the list's lengths to 10 mm.
So two PCFs swapped under each other's names, or an emptied spool list, fail. What it doesn't check:
the geometry against the model, and whether a receiving application reads the PCF.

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

COLUMNS = ["Line", "Spool", "Kind", "PipeLength_m", "Fittings", "CentrelineExtents_m"]
KINDS = {"spool", "loose pipe"}


def pcf_pipe_length(text):
    """Metres of straight pipe in a PCF: the distance between each PIPE's two END-POINTs (mm)."""
    total, block = 0.0, None
    for raw in text.splitlines():
        if raw and not raw.startswith(" "):
            block = []
            if raw.strip() == "PIPE":
                blocks.append(block)
        elif raw.strip().startswith("END-POINT") and block is not None:
            block.append([float(v) for v in raw.split()[1:4]])
    for points in blocks:
        if len(points) == 2:
            total += sum((a - b) ** 2 for a, b in zip(*points)) ** 0.5 / 1000
    return total


blocks = []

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

combined = collections.defaultdict(list)
combined_path = folder / f"MBR-spool-list-{folder.name}.csv"
if combined_path.exists():
    for row in csv.DictReader(open(combined_path, encoding="utf-8")):
        combined[row["Line"]].append(tuple(row.values()))
else:
    problems.append(f"no combined spool list, {combined_path.name}")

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
        title = re.search(r'font-weight="bold">([^<]*)<', svg.read_text(encoding="utf-8"))
        if not title or title.group(1) != line:
            problems.append(f"{line}: the sketch's title is {title.group(1) if title else 'missing'}")
    pcf = folder / f"{line}.pcf"
    pipe_in_pcf = None
    if pcf.exists():
        text = pcf.read_text(encoding="utf-8")
        reference = re.search(r"PIPELINE-REFERENCE (\S+)", text)
        if not reference or reference.group(1) != line:
            problems.append(f"{line}: the PCF is for {reference.group(1) if reference else 'no line'}")
        spec = re.search(r"PIPING-SPEC (\S+)", text)
        if not spec or spec.group(1) != code:
            problems.append(f"{line}: the PCF says {spec.group(1) if spec else 'no PIPING-SPEC'}, expected {code}")
        blocks.clear()
        pipe_in_pcf = pcf_pipe_length(text)
    spools = folder / f"{line}-spools.csv"
    if spools.exists():
        reader = csv.DictReader(open(spools, encoding="utf-8"))
        rows = list(reader)
        if reader.fieldnames != COLUMNS:
            problems.append(f"{line}: the spool list's columns are {reader.fieldnames}")
            continue
        if not rows:
            problems.append(f"{line}: the spool list has no rows")
            continue
        wrong = {r["Line"] for r in rows} - {line}
        if wrong:
            problems.append(f"{line}: the spool list has rows for {', '.join(sorted(wrong))}")
        named = collections.Counter(r["Spool"] for r in rows)
        if any(n > 1 for n in named.values()):
            problems.append(f"{line}: spools named twice: {', '.join(k for k, n in named.items() if n > 1)}")
        if {r["Kind"] for r in rows} - KINDS:
            problems.append(f"{line}: unknown kinds {sorted({r['Kind'] for r in rows} - KINDS)}")
        try:
            listed = sum(float(r["PipeLength_m"]) for r in rows)
        except ValueError:
            problems.append(f"{line}: a spool length isn't a number")
            continue
        if pipe_in_pcf is not None and abs(listed - pipe_in_pcf) > 0.005 * len(rows) + 0.001:
            problems.append(f"{line}: the spool list has {listed:.2f} m of pipe, the PCF {pipe_in_pcf:.3f} m")
        if sorted(map(tuple, (r.values() for r in rows))) != sorted(combined.get(line, [])):
            problems.append(f"{line}: the spool list and the combined list differ")

print(f"{len(register)} lines in the register; {len(in_model)} in the model, {len(found['sketch'])} sketches, "
      f"{len(found['PCF'])} PCFs, {len(found['spool list'])} spool lists")
for problem in problems:
    print(f"FAIL  {problem}")
print("PASS  every line has its sketch, PCF and spool list, and they agree with each other and the register"
      " (not checked: geometry against the model, and import into a receiving application)"
      if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
