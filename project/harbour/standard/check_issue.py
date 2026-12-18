"""KMU Architekten: the checks every model passes before it's issued (office standard § 7).

Usage:
    python check_issue.py <model.ifc> [--config issue-checks.json] [--as RHQ-KMU-A-ZZ-M3-ARC-0001.ifc]

Runs every check, prints one line per check (PASS or FAIL, with what failed), and exits with 1 if
any check failed, so it can stop a Git commit or a CI job. The project's own values (its IDS files,
georeferencing and the areas in its brief) come from the JSON config beside the model. --as checks
the name the file will be issued under, when it differs from the working file's.

Needs IfcOpenShell and IfcTester: pip install ifcopenshell ifctester.

Licence: GPL-3.0-or-later.
"""
import argparse
import json
import logging
import pathlib
import re
import sys

import ifcopenshell
import ifcopenshell.util.classification
import ifcopenshell.util.element
import ifcopenshell.validate
from ifctester import ids

NAME = re.compile(r"^[A-Z0-9]{3}-[A-Z0-9]{3}-[A-Z0-9]{1,2}-[A-Z0-9]{2}-M3-[A-Z]{3}-[0-9]{4}\.ifc$")
MARK = re.compile(r"^[AB](U[0-9]|RF|[0-9]{2})-[DW][0-9]{3}$")      # building, storey, D or W, number


def check_schema(model, config):
    """The file follows IFC's schema and its rules."""
    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(model, logger, express_rules=True)
    return [f"{s.get('instance', '')} {s['message']}".strip() for s in logger.statements]


def check_ids(model, config):
    """The client's IDS files pass."""
    failures = []
    for path in config["ids"]:
        spec_file = ids.open(str(config["_root"] / path))
        spec_file.validate(model)
        failures += [f"{s.identifier or ''} {s.name}: {len(s.failed_entities)} failed"
                     for s in spec_file.specifications if not s.status]
    return failures


def check_marks(model, config):
    """Doors and windows have a mark, unique, in the office's format; demolished ones have none."""
    failures, seen = [], {}
    for element in model.by_type("IfcDoor") + model.by_type("IfcWindow"):
        status = (ifcopenshell.util.element.get_pset(element, f"Pset_{element.is_a()[3:]}Common", "Status") or [None])[0]
        if status == "DEMOLISH":
            if element.Tag:
                failures.append(f"{element.Name}: demolished but marked {element.Tag}")
            continue
        if not element.Tag or not MARK.match(element.Tag):
            failures.append(f"{element.Name}: mark {element.Tag!r}")
        elif element.Tag in seen:
            failures.append(f"{element.Tag} on {element.Name} and {seen[element.Tag]}")
        else:
            seen[element.Tag] = element.Name
    return failures


def check_types(model, config):
    """No unused types."""
    return [f"{t.is_a()} {t.Name} has no occurrences" for t in model.by_type("IfcTypeObject")
            if not any(rel.RelatedObjects for rel in t.Types)]


def check_containment(model, config):
    """Every element is in the spatial structure, directly or through what it's part of."""
    failures = []
    for element in model.by_type("IfcElement"):
        if element.is_a("IfcFeatureElement"):
            continue
        if not ifcopenshell.util.element.get_container(element) and not ifcopenshell.util.element.get_aggregate(element) \
                and not ifcopenshell.util.element.get_filled_void(element) and not element.Nests:
            failures.append(f"{element.is_a()} {element.Name}")
    return failures


def check_georeferencing(model, config):
    """The map conversion is the one agreed for the project."""
    expected = config["georeferencing"]
    conversions = model.by_type("IfcMapConversion")
    if len(conversions) != 1:
        return [f"{len(conversions)} map conversions"]
    c = conversions[0]
    failures = [f"{key} is {getattr(c, key)}, not {value}" for key, value in expected.items()
                if key != "CRS" and abs(getattr(c, key) - value) > 1e-6]
    if c.TargetCRS.Name != expected["CRS"]:
        failures.append(f"CRS is {c.TargetCRS.Name}, not {expected['CRS']}")
    return failures


def check_areas(model, config):
    """Spaces whose use the brief sizes are within its tolerance."""
    failures, brief = [], config["brief_areas"]
    tolerance = brief["tolerance_percent"]
    for space in model.by_type("IfcSpace") + model.by_type("IfcZone"):
        size = next((k for k in brief["sizes"] if (space.LongName or "").startswith(k)), None)
        if not size:
            continue
        if space.is_a("IfcZone"):            # an apartment divided into rooms: the rooms' sum
            rooms = [r for rel in space.IsGroupedBy for r in rel.RelatedObjects if r.is_a("IfcSpace")]
            areas = [ifcopenshell.util.element.get_pset(r, "Qto_SpaceBaseQuantities", "NetFloorArea") for r in rooms]
            area = None if not rooms or None in areas else sum(areas)
        else:
            area = ifcopenshell.util.element.get_pset(space, "Qto_SpaceBaseQuantities", "NetFloorArea")
        if area is None:
            failures.append(f"{space.Name} {space.LongName}: not measured")
            continue
        targets = [brief["sizes"][size]] + ([brief["agreed"][space.Name]] if space.Name in brief.get("agreed", {}) else [])
        off = min((100 * (area - t) / t for t in targets), key=abs)   # the brief's size, or one the client agreed
        if abs(off) > tolerance:
            failures.append(f"{space.Name} {space.LongName}: {area:.1f} m², {off:+.0f} %")
    return failures


def check_name(model, config):
    """The file's name follows the office's pattern."""
    return [] if NAME.match(config["_name"]) else [f"{config['_name']} doesn't match <project>-<originator>-…-M3-<discipline>-<number>.ifc"]


CHECKS = [check_schema, check_ids, check_marks, check_types, check_containment, check_georeferencing, check_areas,
          check_name]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model")
    parser.add_argument("--config", help="defaults to issue-checks.json beside the model")
    parser.add_argument("--as", dest="issue_name", help="the name the file will be issued under")
    args = parser.parse_args()
    logging.disable(logging.WARNING)
    path = pathlib.Path(args.model)
    config_path = pathlib.Path(args.config) if args.config else path.parent / "issue-checks.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["_root"], config["_name"] = config_path.parent, args.issue_name or path.name
    model = ifcopenshell.open(str(path))
    failed = 0
    for check in CHECKS:
        problems = check(model, config)
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'PASS'}  {check.__doc__}")
        for problem in problems[:10]:
            print(f"        {problem}")
        if len(problems) > 10:
            print(f"        … {len(problems)} in all")
    print(f"\n{len(CHECKS) - failed} of {len(CHECKS)} checks passed.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
