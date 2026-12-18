"""Check that every door and window mark in the model prints on its storey's plan sheet, and that each
plan sheet prints only marks of its own storey (Chapter 77.2).

A tag in the IFC isn't enough: a tag outside its drawing's view is in the model and not on the paper,
and Bonsai still writes its text into the drawing's SVG, outside the part the sheet shows. So this
checks two things: that the mark's text is in the sheet, and that the tag, with room for its symbol
(0.6 m round it at 1:100), is inside its plan's view in the model. A view that stops short of its
floor fails the second.

    python marks_on_sheets.py ../ARC-33-construction-issue.ifc SHEETS_FOLDER

SHEETS_FOLDER holds the plan sheets as SVG, named by sheet number (A-100.svg …) or as Bonsai names
them ("A-100 - B1 PLAN.svg"). Exits with 1 and lists every mark that's missing or on the wrong sheet.

Licence: GPL-3.0-or-later.
"""
import pathlib
import re
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

SYMBOL = 0.6     # metres round a tag's point that its symbol and text take

SHEETS = {"B1": "A-100", "Ground floor": "A-101", "Level 1": "A-102", "Level 2": "A-103", "Level 3": "A-104",
          "Level 4": "A-105", "Level 5": "A-106", "Roof": "A-107", "Market hall": "A-111", "Gallery": "A-112"}
MARK = re.compile(r"\b[AB](?:U[0-9]|RF|[0-9]{2})-[DW][0-9]{3}\b")


def storey(element):
    container = U.get_container(element)
    while container is not None and not container.is_a("IfcBuildingStorey"):
        container = U.get_aggregate(container)
    return container.Name if container else None


model = ifcopenshell.open(sys.argv[1])
folder = pathlib.Path(sys.argv[2])
printed = {}
for number in set(SHEETS.values()):
    path = next(iter(folder.glob(f"{number}.svg")), None) or next(iter(folder.glob(f"{number} - *.svg")), None)
    if path is None:
        sys.exit(f"FAIL  no sheet {number} in {folder}")
    printed[number] = set(MARK.findall(path.read_text(encoding="utf-8")))

problems, expected = [], {}
for element in model.by_type("IfcDoor") + model.by_type("IfcWindow"):
    if not element.Tag:
        continue
    sheet = SHEETS.get(storey(element))
    if sheet is None:
        problems.append(f"{element.Tag}: on {storey(element)}, which has no plan sheet")
        continue
    expected.setdefault(sheet, set()).add(element.Tag)
for sheet in sorted(SHEETS.values()):
    for mark in sorted(expected.get(sheet, set()) - printed[sheet]):
        problems.append(f"{mark}: in the model on {sheet}'s storey, not printed on {sheet}")
    for mark in sorted(printed[sheet] - expected.get(sheet, set())):
        problems.append(f"{mark}: printed on {sheet}, not an element of its storey")
# The tags themselves: each inside its plan's view.
cameras = {c.Name: c for c in model.by_type("IfcAnnotation") if c.ObjectType == "DRAWING"}
for camera_name, camera in cameras.items():
    if not camera_name.startswith(("A ", "B ")) or not camera_name.endswith(" PLAN"):
        continue
    block = camera.Representation.Representations[0].Items[0].TreeRootExpression
    half = np.array((block.XLength / 2, block.YLength / 2))
    inverse = np.linalg.inv(P.get_local_placement(camera.ObjectPlacement))
    group = next(r.RelatingGroup for r in camera.HasAssignments if r.is_a("IfcRelAssignsToGroup"))
    for tag in (o for r in group.IsGroupedBy for o in r.RelatedObjects if o.is_a("IfcAnnotation") and o.ObjectType == "TEXT"):
        product = next((r.RelatingProduct for r in tag.HasAssignments if r.is_a("IfcRelAssignsToProduct")), None)
        if product is None or product.is_a() not in ("IfcDoor", "IfcWindow") or not product.Tag:
            continue
        local = (inverse @ P.get_local_placement(tag.ObjectPlacement)[:, 3])[:2]
        if np.any(np.abs(local) + SYMBOL > half):
            problems.append(f"{product.Tag}: its tag on {camera_name} is outside the view "
                            f"(at {local[0]:+.2f}, {local[1]:+.2f} m from its centre; the view is ±{half[0]:g} × ±{half[1]:g} m)")
total = sum(len(v) for v in expected.values())
print(f"{total} marks in the model; " + ", ".join(f"{s} {len(printed[s])}" for s in sorted(printed)))
for problem in problems:
    print(f"FAIL  {problem}")
print("PASS  every mark is printed on its storey's plan sheet, its tag inside the view, and no sheet has another storey's" if not problems
      else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
