"""Rebuild a reference project's checkpoints from its build scripts.

Usage:
    python scripts/build_project.py kmu                # build every step into build/kmu/
    python scripts/build_project.py kmu --until 14     # stop after the step for chapter 14
    python scripts/build_project.py kmu --compare      # compare each result with the committed
                                                       # checkpoint in project/<project>/ (by fingerprint)

    python scripts/build_project.py harbour --warehouse-arches  # build only the first nine steps in build/harbour-arches

Steps are the modules project/build/<project>/sNN_*.py (or project/<project>/build/sNN_*.py),
run in order. The first
step creates the model; each later step changes the previous step's result.
Every step's output is written to build/<project>/<CHECKPOINT>.ifc with stable
GlobalIds and a fixed header, so rebuilding gives byte-for-byte the same files.

Licence: GPL-3.0-or-later.
"""
import argparse
import importlib
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "project" / "build"))
sys.path.insert(0, str(ROOT / "scripts"))

import common  # noqa: E402
import fingerprint  # noqa: E402


def sort_sets(model):
    """Order the members of unordered SET attributes by entity number, in
    relationships, unit assignments and representations. IFC gives them no
    order, but IfcOpenShell builds them from Python sets, whose order changes
    from run to run."""
    import ifcopenshell.ifcopenshell_wrapper as W

    cache = {}
    for rel in (model.by_type("IfcRelationship") + model.by_type("IfcResourceLevelRelationship")
                + model.by_type("IfcUnitAssignment") + model.by_type("IfcRepresentation")):
        decl = W.schema_by_name(model.schema_identifier).declaration_by_name(rel.is_a()).as_entity()
        if decl.name() not in cache:
            positions = []
            for i, attribute in enumerate(decl.all_attributes()):
                aggregation = attribute.type_of_attribute().as_aggregation_type()
                if aggregation and aggregation.type_of_aggregation_string() == "set":
                    positions.append(i)
            cache[decl.name()] = positions
        for i in cache[decl.name()]:
            value = rel[i]
            if isinstance(value, tuple) and value and all(hasattr(v, "id") for v in value):
                rel[i] = sorted(value, key=lambda v: v.id())


def write(model, path):
    sort_sets(model)
    model.header.file_name.name = path.name
    model.header.file_name.time_stamp = "2026-12-04T00:00:00"
    model.header.file_name.author = ("",)
    model.header.file_name.organization = ("",)
    model.header.file_name.preprocessor_version = "IfcOpenShell"
    model.header.file_name.originating_system = "Bonsai for Blender: In Practice build scripts"
    model.write(str(path))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--until", type=int)
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--warehouse-arches", action="store_true",
                        help="build the revised Quarter survey and refurbishment in build/harbour-arches")
    args = parser.parse_args()
    if args.warehouse_arches:
        if args.project != "harbour" or args.until not in (None, 8, 9):
            parser.error("--warehouse-arches is for harbour through ARC-08 or ARC-09")
        args.until = args.until or 9

    # KMU's steps live in project/build/kmu/; the Rheinhafen Quarter's next to its brief, in
    # project/harbour/build/ (BRIEF.md § 12).
    step_dir = ROOT / "project" / "build" / args.project
    if not step_dir.is_dir():
        step_dir = ROOT / "project" / args.project / "build"
    sys.path.insert(0, str(step_dir))
    out_dir = ROOT / "build" / ("harbour-arches" if args.warehouse_arches else args.project)
    out_dir.mkdir(parents=True, exist_ok=True)

    steps = sorted(step_dir.glob("s[0-9][0-9]_*.py"))
    model = None
    failures = 0
    corrections = []   # (text in a difference, reason): deliberate departures from v1, cumulative
    for path in steps:
        number = int(path.stem[1:3])
        if args.until and number > args.until:
            break
        module = importlib.import_module(path.stem)
        known = {e.id() for e in model} if model is not None else set()
        started = time.time()
        previous = model
        model = module.build(model)
        if model is not previous:   # the step started a model of its own: everything in it is new
            known = set()
        # A revision rebuilt from scratch seeds from the issue it revises, so unchanged elements keep their GlobalIds.
        common.stable_guids(model, getattr(module, "GUID_SEED", module.CHECKPOINT), known)
        out = out_dir / f"{module.CHECKPOINT}.ifc"
        # Detail the lift assemblies on the outgoing copy. Inserting their
        # profiles earlier would renumber every later STEP example in the book.
        output = model
        if args.project == "harbour" and model.by_type("IfcTransportElement"):
            from hoist import equip_checkpoint
            sort_sets(model)
            output = equip_checkpoint(model)
        write(output, out)
        line = f"{module.CHECKPOINT:<28} {len(list(output)):>6} entities  {time.time() - started:5.1f} s"
        corrections += getattr(module, "V1_CORRECTIONS", [])
        if args.compare:
            committed = ROOT / "project" / args.project / f"{module.CHECKPOINT}.ifc"
            differences = list(fingerprint.diff(fingerprint.fingerprint(str(committed)), fingerprint.fingerprint(str(out))))
            intended = [d for d in differences if any(text in d for text, _ in corrections)]
            differences = [d for d in differences if d not in intended]
            line += "  matches" if not differences else f"  {len(differences)} difference(s)"
            if intended:
                line += f" ({len(intended)} intended, V1_CORRECTIONS)"
            print(line)
            for d in differences[:12]:
                print("    " + d[:240])
            failures += bool(differences)
        else:
            print(line)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
