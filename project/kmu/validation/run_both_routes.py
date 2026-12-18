"""Run Chapter 67.1's two routes and print what each gives, so they can be compared.

Route 1 repairs the exercise, as the chapter's steps do (the 24 unused representations purged,
RL01's ElementType set to Balustrade). Route 2 starts from the supplied 58-validated.ifc. Each is
merged with disciplines/kmu-mep.ifc (MergeProjects), validated, optimised (Optimise) and validated
again. It works in a temporary copy of project/kmu and changes nothing here.

    python run_both_routes.py        (from project/kmu/validation/)
"""
import collections
import pathlib
import shutil
import tempfile

import ifcopenshell
import ifcopenshell.validate
import ifcpatch

KMU = pathlib.Path(__file__).resolve().parent.parent


def issues(model):
    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(model, logger, express_rules=True)
    return logger.statements


def kinds(statements):
    """One short label per issue: the rule, or the class of the entity it's about."""
    labels = []
    for s in statements:
        instance = str(s.get("instance") or "")
        cls = instance.split("=", 1)[1].split("(", 1)[0] if "=" in instance else "?"
        first = s["message"].splitlines()[0]
        labels.append(cls if first.startswith(("On instance", "With inverse")) else f"{cls}: rule")
    return dict(collections.Counter(labels))


def repair(model):
    unused = [r for r in model.by_type("IfcShapeRepresentation")
              if not r.OfProductRepresentation and not r.RepresentationMap and not r.OfShapeAspect]
    for representation in unused:
        items = list(representation.Items)
        model.remove(representation)
        for item in items:
            points = list(getattr(item, "Points", []) or [])
            if not model.get_inverse(item):
                model.remove(item)
            for point in points:
                if not model.get_inverse(point):
                    model.remove(point)
    for railing in model.by_type("IfcRailingType"):
        railing.ElementType = "Balustrade"
    return len(unused)


with tempfile.TemporaryDirectory() as folder:
    root = pathlib.Path(folder)
    shutil.copytree(KMU / "disciplines", root / "disciplines")
    (root / "patches").mkdir()
    exercise = ifcopenshell.open(str(KMU / "validation" / "42-validation-exercise.ifc"))
    print(f"exercise: {len(issues(exercise))} issues")
    purged = repair(exercise)
    print(f"route 1, repaired: {purged} representations purged, {len(issues(exercise))} issues")
    exercise.write(str(root / "58-mine.ifc"))
    shutil.copy(KMU / "58-validated.ifc", root / "58-validated.ifc")
    for route, name in (("route 1", "58-mine.ifc"), ("route 2", "58-validated.ifc")):
        merged = ifcpatch.execute({"input": name, "file": ifcopenshell.open(str(root / name)),
                                   "recipe": "MergeProjects", "arguments": [[str(root / "disciplines" / "kmu-mep.ifc")]]})
        out = root / "patches" / f"merged-{name}"
        ifcpatch.write(merged, str(out))
        found = issues(ifcopenshell.open(str(out)))
        print(f"{route}, {name} merged: {len(found)} issues {kinds(found)}, "
              f"{out.stat().st_size // 1024} KB, {len(list(merged))} entities")
        optimised = ifcpatch.execute({"input": str(out), "file": ifcopenshell.open(str(out)),
                                      "recipe": "Optimise", "arguments": []})
        out2 = root / "patches" / f"optimised-{name}"
        ifcpatch.write(optimised, str(out2))
        reopened = ifcopenshell.open(str(out2))
        found = issues(reopened)
        print(f"{route}, {name} optimised: {len(found)} issues {kinds(found)}, "
              f"{out2.stat().st_size // 1024} KB, {len(list(reopened))} entities")
