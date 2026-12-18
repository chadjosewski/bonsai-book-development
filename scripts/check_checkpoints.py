"""Check every reference-project checkpoint.

Usage:
    python scripts/check_checkpoints.py            # schema validation and expectations
    python scripts/check_checkpoints.py --rules    # also check EXPRESS rules (slower)
    python scripts/check_checkpoints.py --build kmu --rules   # the scripted checkpoints in build/kmu/,
                                                              # with no known issues allowed

For each project/kmu/NN-*.ifc file, in chapter order:

1. Opens it with IfcOpenShell and validates it against the schema
   (and, with --rules, the EXPRESS where-rules and functions).
2. Runs the chapter's expectations from EXPECT below: facts the chapter says
   the checkpoint contains. A new Bonsai release that changes behaviour shows
   up here as a failed expectation.

Exits with status 1 if any checkpoint fails, so it can run in CI.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.validate

PROJECT = pathlib.Path(__file__).resolve().parent.parent / "project" / "kmu"


def count(model, ifc_class):
    return len(model.by_type(ifc_class))


def pset_on_all(model, ifc_class, pset):
    elements = model.by_type(ifc_class)
    return bool(elements) and all(E.get_pset(e, pset) for e in elements)


# Chapter number -> list of (description, test). Add to these as chapters change.
EXPECT = {
    8: [("one column C-01 on My Storey", lambda m: [(c.Name, E.get_container(c).Name)
         for c in m.by_type("IfcColumn")] == [("C-01", "My Storey")])],
    10: [("three storeys and a roof", lambda m: count(m, "IfcBuildingStorey") == 4)],
    11: [("a grid with seven axes", lambda m: count(m, "IfcGridAxis") == 7)],
    12: [("a map conversion", lambda m: count(m, "IfcMapConversion") == 1)],
    14: [("twelve walls", lambda m: count(m, "IfcWall") == 12)],
    15: [("three floor slabs, no roof slab", lambda m: count(m, "IfcSlab") == 3
          and not any(s.PredefinedType == "ROOF" for s in m.by_type("IfcSlab")))],
    16: [("a roof slab", lambda m: sum(s.PredefinedType == "ROOF" for s in m.by_type("IfcSlab")) == 1)],
    18: [("eight windows and a door", lambda m: count(m, "IfcWindow") == 8 and count(m, "IfcDoor") == 1)],
    21: [("three spaces", lambda m: count(m, "IfcSpace") == 3)],
    23: [("windows typed", lambda m: all(E.get_type(w) for w in m.by_type("IfcWindow")))],
    25: [("Pset_WallCommon on every wall", lambda m: pset_on_all(m, "IfcWall", "Pset_WallCommon"))],
    34: [("base quantities on every wall", lambda m: pset_on_all(m, "IfcWall", "Qto_WallBaseQuantities"))],
    36: [("a work schedule", lambda m: count(m, "IfcWorkSchedule") == 1)],
    37: [("a structural analysis model", lambda m: count(m, "IfcStructuralAnalysisModel") == 1),
         ("the analysis model holds the 5 members and 6 connections",
          lambda m: sorted(e.is_a() for r in m.by_type("IfcRelAssignsToGroup")
                           if r.RelatingGroup.is_a("IfcStructuralAnalysisModel") for e in r.RelatedObjects)
          == ["IfcStructuralCurveMember"] * 5 + ["IfcStructuralPointConnection"] * 6)],
    58: [("the architecture alone: no duct segments", lambda m: count(m, "IfcDuctSegment") == 0)],
    40: [("no ducts in the architect's model", lambda m: count(m, "IfcDuctSegment") == 0)],
    42: [
        ("three external styles", lambda m: count(m, "IfcExternallyDefinedSurfaceStyle") == 3),
        ("every window has a material", lambda m: all(E.get_material(w) for w in m.by_type("IfcWindow"))),
    ],
    82: [("KMU_Daylight on every space", lambda m: pset_on_all(m, "IfcSpace", "KMU_Daylight"))],
}


# Issues the book knows about, by chapter: none. Since the 2026-12-18 review the committed
# checkpoints in project/kmu/ are the scripted builds (build/kmu/), the same bytes as the release
# packages, and all validate clean. The one deliberately defective file is Chapter 67.1's
# validation/42-validation-exercise.ifc, checked separately below: 25 issues with rules.
KNOWN = {}
EXERCISES = {"validation/42-validation-exercise.ifc": (0, 25)}

# Files that must share one lineage: the exercise, its control and its answer, and the services
# model merged with them (Chapter 67.1). The exercise is opened from project/kmu (the chapter
# says to copy it there), so its links are resolved from there.
LINEAGE = ["42-render.ifc", "validation/42-validation-exercise.ifc", "58-validated.ifc"]
SERVICES = "disciplines/kmu-mep.ifc"
OPENED_FROM = {"validation/42-validation-exercise.ifc": "."}
SPATIAL = ("IfcProject", "IfcSite", "IfcBuilding", "IfcBuildingStorey")


def spatial_ids(model):
    return {(e.is_a(), e.Name): e.GlobalId for c in SPATIAL for e in model.by_type(c)}


def lineage_problems():
    """The exercise, control and answer share their spatial GlobalIds and door D01's; the services
    model shares the architect's spatial GlobalIds; every IFC the files link resolves."""
    problems = []
    models = {name: ifcopenshell.open(str(PROJECT / name)) for name in LINEAGE + [SERVICES]}
    reference = spatial_ids(models[LINEAGE[0]])
    door = {name: [d.GlobalId for d in models[name].by_type("IfcDoor") if d.Name == "D01"] for name in LINEAGE}
    for name in LINEAGE[1:]:
        if spatial_ids(models[name]) != reference:
            problems.append(f"{name}: spatial GlobalIds differ from {LINEAGE[0]}")
        if door[name] != door[LINEAGE[0]] or len(door[name]) != 1:
            problems.append(f"{name}: door D01 {door[name]}, {LINEAGE[0]} has {door[LINEAGE[0]]}")
    shared = {k: v for k, v in spatial_ids(models[SERVICES]).items() if reference.get(k) == v}
    if len(shared) != len(spatial_ids(models[SERVICES])):
        problems.append(f"{SERVICES}: shares {len(shared)} of its spatial GlobalIds with {LINEAGE[0]}")
    for name in LINEAGE:
        base = PROJECT / OPENED_FROM.get(name, str(pathlib.Path(name).parent))
        for ref in models[name].by_type("IfcDocumentReference"):
            if ref.Location and ref.Location.lower().endswith(".ifc") and not (base / ref.Location).exists():
                problems.append(f"{name}: links {ref.Location}, not found from {base.relative_to(PROJECT)}")
    return problems


def layout_problems(model):
    """Every sheet's layout SVG must exist in project/kmu/ and name the drawings, references and
    schedules by this model's IDs (sync_layouts.py): Bonsai's Create Sheets relies on them."""
    import sync_layouts

    problems = []
    for reference in model.by_type("IfcDocumentReference"):
        if reference.Description != "LAYOUT":
            continue
        layout = PROJECT / reference.Location
        if not layout.exists():
            problems.append(f"layout {reference.Location} doesn't exist")
            continue
        problems += sync_layouts.problems(model, layout)
    return problems


def main():
    rules = "--rules" in sys.argv
    # --build kmu: check the scripted checkpoints in build/kmu/ instead, with no known issues
    # allowed. They're what v2 ships; the committed files are v1's, kept for comparison.
    build = sys.argv[sys.argv.index("--build") + 1] if "--build" in sys.argv else None
    folder = PROJECT.parents[1] / "build" / build if build else PROJECT
    failures = 0
    for path in sorted(folder.glob("[0-9][0-9]-*.ifc")):
        chapter = int(path.name[:2])
        model = ifcopenshell.open(str(path))
        logger = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(model, logger, express_rules=rules)
        issues = len(logger.statements)
        known = 0 if build else KNOWN.get(chapter, (0, 0))[1 if rules else 0]
        problems = [f"{issues} validation issue(s), {known} known"] if issues != known else []
        for description, test in EXPECT.get(chapter, []):
            try:
                ok = test(model)
            except Exception as error:  # an expectation that crashes is a failure too
                ok = False
                description += f" ({error})"
            if not ok:
                problems.append(f"expected {description}")
        if build:
            problems += layout_problems(model)
        status = "FAIL" if problems else ("known" if known else "ok")
        elements = count(model, "IfcElement")
        print(f"{status:5}  {path.name:<28} {model.schema:<5} {elements:>4} elements  {'; '.join(problems)}")
        failures += bool(problems)
    if not build:
        for name, (schema_issues, rule_issues) in EXERCISES.items():
            model = ifcopenshell.open(str(PROJECT / name))
            logger = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(model, logger, express_rules=rules)
            expected = rule_issues if rules else schema_issues
            ok = len(logger.statements) == expected
            print(f"{'ok' if ok else 'FAIL':5}  {name:<28} {len(logger.statements)} issue(s), {expected} planted")
            failures += not ok
        problems = lineage_problems()
        print(f"{'FAIL' if problems else 'ok':5}  {'lineage of 42, exercise, 58':<28} {'; '.join(problems) or 'one set of GlobalIds, links resolve'}")
        failures += bool(problems)
    print(f"\n{failures} checkpoint(s) failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
