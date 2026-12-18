"""The BEP's deliverables register, checked against the models (Chapter 98).

For each container in the register: is its name in the office's pattern and its originator one of
the BEP's parties; do its requirement files exist; and does its current model meet them? Prints a
table and exits with 1 if a container due at the current stage fails.

Requirements apply to what will stand after the works (RHQ-BEP.md § 4): elements whose status is
DEMOLISH are taken out of the model, in memory, before it's checked.

    python check_register.py [--stage Design]

Licence: GPL-3.0-or-later.
"""
import argparse
import csv
import pathlib
import re
import sys

import ifcopenshell
import ifcopenshell.api.root
import ifcopenshell.util.element
from ifctester import ids

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
NAME = re.compile(r"^RHQ-(?P<originator>[A-Z]{3})-[A-Z0-9]{1,2}-[A-Z0-9]{2}-M3-(?P<discipline>[A-Z]{3})-[0-9]{4}\.ifc$")
PARTIES = {"KMU": "KMU Architekten", "SRG": "Statik Rhein GmbH", "HTS": "Haustechnik Süd", "EPK": "Elektroplan KA",
           "VMW": "Vermessung Weber", "BGK": "Baugrund Karlsruhe", "IVK": "Ingenieurbüro Verkehr Karlsruhe"}


def standing(model):
    """The model as it will stand after the works: DEMOLISH elements taken out, in memory."""
    for element in model.by_type("IfcElement"):
        statuses = [s for p in ifcopenshell.util.element.get_psets(element).values() if isinstance(p, dict)
                    for s in (p.get("Status") or [])]
        if "DEMOLISH" in statuses:
            ifcopenshell.api.root.remove_product(model, product=element)
    return model


def check(row, stage):
    problems, results = [], []
    match = NAME.match(row["Container"])
    if not match:
        problems.append("name doesn't follow the pattern")
    elif match["originator"] != row["Originator"] or match["originator"] not in PARTIES:
        problems.append(f"originator {match['originator']} isn't the row's or isn't a party to the BEP")
    requirements = [r for r in row["Requirements"].split(";") if r]
    for requirement in requirements:
        if not (PROJECT / requirement).exists():
            problems.append(f"{requirement} doesn't exist")
    if row["Stage"] != stage or problems:
        return problems, results
    model = standing(ifcopenshell.open(PROJECT / row["File"]))
    for requirement in requirements:
        specification = ids.open(str(PROJECT / requirement))
        specification.validate(model)
        for spec in specification.specifications:
            if not spec.applicable_entities:
                results.append((spec.name, "n/a", 0))
            else:
                results.append((spec.name, "pass" if spec.status else "FAIL", len(spec.failed_entities)))
    return problems, results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="Design")
    stage = parser.parse_args().stage
    failed = False
    with open(HERE / "RHQ-deliverables.csv", newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            problems, results = check(row, stage)
            due = row["Stage"] == stage
            verdict = "problem" if problems else ("FAIL" if any(r[1] == "FAIL" for r in results) else "ok")
            print(f"{row['Container']:<32} {row['Stage']:<7} {verdict if due or problems else 'later'}")
            for problem in problems:
                print(f"    {problem}")
            for name, status, failures in results:
                if status != "n/a":
                    print(f"    {status:<4} {name}" + (f" ({failures} failed)" if failures else ""))
            failed |= due and verdict != "ok"
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
