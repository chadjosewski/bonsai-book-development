"""Feedback on a trainee's model for one of the office's Bonsai exercises (Chapter 100).

    python check_exercise.py EXERCISE MODEL.ifc

Prints, for each requirement, whether the model meets it and, if not, which elements don't, with
the chapter to read again. Exits with 0 when everything passes.

Licence: GPL-3.0-or-later.
"""
import json
import logging
import pathlib
import sys

import ifcopenshell
import ifcopenshell.util.element
from ifctester import ids

HERE = pathlib.Path(__file__).resolve().parent


def feedback(number, model_path):
    exercise = next(e for e in json.loads((HERE / "exercises.json").read_text())["exercises"] if e["id"] == int(number))
    model = ifcopenshell.open(model_path)
    specification = ids.open(str(HERE / exercise["ids"]))
    specification.validate(model)
    lines, passed = [f"Exercise {exercise['id']}: {exercise['title']} (Chapter{'s' if len(exercise['chapters']) > 1 else ''} {', '.join(map(str, exercise['chapters']))})"], True
    for spec in specification.specifications:
        if not spec.applicable_entities:
            lines.append(f"  ✗ {spec.name}: there's nothing to check yet. {spec.description}")
            passed = False
        elif spec.failed_entities:
            names = sorted({e.Name or f"#{e.id()}" for e in spec.failed_entities})
            lines.append(f"  ✗ {spec.name}: {len(spec.failed_entities)} of {len(spec.applicable_entities)} don't. "
                         f"{spec.description} For example: {', '.join(names[:3])}")
            passed = False
        else:
            lines.append(f"  ✓ {spec.name} ({len(spec.applicable_entities)})")
    # IDS can't ask whether an element has a type, so those requirements are checked here.
    for rule in exercise["typed"]:
        elements = model.by_type(rule["class"])
        untyped = [e for e in elements if not ifcopenshell.util.element.get_type(e)]
        if not elements:
            lines.append(f"  ✗ {rule['name']}: there's nothing to check yet. {rule['text']}")
        elif untyped:
            lines.append(f"  ✗ {rule['name']}: {len(untyped)} of {len(elements)} aren't. {rule['text']} "
                         f"For example: {', '.join(sorted(e.Name or f'#{e.id()}' for e in untyped)[:3])}")
        else:
            lines.append(f"  ✓ {rule['name']} ({len(elements)})")
        passed &= bool(elements) and not untyped
    # Nor where a property is set: on the type, or on each occurrence.
    for rule in exercise.get("on_type", []):
        elements = model.by_type(rule["class"])
        own = [e for e in elements
               if ifcopenshell.util.element.get_pset(e, rule["pset"], rule["property"], should_inherit=False) is not None]
        if own:
            lines.append(f"  ✗ {rule['name']}: {len(own)} of {len(elements)} have their own. {rule['text']} "
                         f"For example: {', '.join(sorted(e.Name or f'#{e.id()}' for e in own)[:3])}")
        else:
            lines.append(f"  ✓ {rule['name']} ({len(elements)})")
        passed &= not own
    lines.append("All done." if passed else "Not yet: fix the ✗ lines and check again.")
    return passed, "\n".join(lines)


if __name__ == "__main__":
    logging.disable(logging.WARNING)
    sys.stdout.reconfigure(encoding="utf-8")      # the ✓ and ✗ marks, on a Windows console too
    ok, text = feedback(*sys.argv[1:3])
    print(text)
    sys.exit(0 if ok else 1)
