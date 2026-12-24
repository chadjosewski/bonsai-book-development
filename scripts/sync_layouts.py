"""Keep KMU and Rheinhafen Quarter sheet layouts in step with the scripted checkpoints.

    python scripts/sync_layouts.py kmu            # rewrite the layouts' IDs from build/kmu/
    python scripts/sync_layouts.py kmu --check    # only report layouts that are out of step

    python scripts/sync_layouts.py quarter --check  # six issued models in project/harbour*
    python scripts/sync_layouts.py quarter          # repair those layouts in place

A layout SVG places each drawing or schedule in a group that names it three ways: the drawing's
GlobalId (data-drawing), the sheet's IfcDocumentReference to it (data-id, an entity number) and,
for a schedule, the schedule's IfcDocumentInformation (data-document, an entity number). Bonsai's
Create Sheets finds them by those IDs; when one is wrong it silently leaves the drawing as a plain
link and drops the view title. The IDs come from the model, so this script derives them from what
each group shows (its image's path) and the sheet's references in the newest checkpoint that has
the sheet. check_checkpoints.py --build checks every checkpoint against the layouts.

Licence: GPL-3.0-or-later.
"""
import argparse
import pathlib
import re
import sys

import ifcopenshell

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAYOUTS = ROOT / "project" / "kmu" / "layouts"
QUARTER = {
    "harbour": "ARC-33-construction-issue.ifc",
    "harbour-str": "STR-03-drawings.ifc",
    "harbour-mec": "MEC-08-annotation.ifc",
    "harbour-plu": "PLU-08-annotation.ifc",
    "harbour-ele": "ELE-07-annotation.ifc",
    "harbour-site": "SIT-04-drawings.ifc",
}
GROUP = re.compile(r'<g (?P<attrs>[^>]*data-type="(?P<type>drawing|schedule)"[^>]*)>(?P<body>.*?)</g>', re.S)
HREF = re.compile(r'data-type="(?:foreground|content)" xlink:href="(?P<href>[^"]+)"')


def expected(model, sheet_id, kind, href):
    """The IDs a group placing `href` on sheet `sheet_id` should carry, or a problem string."""
    sheet = next((d for d in model.by_type("IfcDocumentInformation") if d.Identification == sheet_id and d.Scope == "SHEET"), None)
    if sheet is None:
        return None
    location = href.replace("\\", "/").removeprefix("../")
    matches = [r for r in sheet.HasDocumentReferences or [] if r.Location == location]
    if len(matches) != 1:
        return f"sheet {sheet_id} has {len(matches)} references to {location}, expected one"
    reference, = matches
    ids = {"data-id": str(reference.id())}
    stem = pathlib.PurePosixPath(location).stem
    if kind == "drawing":
        camera = next((a for a in model.by_type("IfcAnnotation") if a.ObjectType == "DRAWING" and a.Name == stem), None)
        if camera is None:
            return f"no drawing called {stem}"
        ids["data-drawing"] = camera.GlobalId
    else:
        schedule = next((d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SCHEDULE" and d.Name == stem), None)
        if schedule is None:
            return f"no schedule called {stem}"
        ids["data-document"] = str(schedule.id())
    return ids


def groups(layout):
    """(match, kind, href, {attribute: value}) for each placed drawing or schedule."""
    text = layout.read_bytes().decode("utf-8")   # keep the file's own line endings
    for m in GROUP.finditer(text):
        href = HREF.search(m.group("body"))
        attrs = dict(re.findall(r'(data-[a-z]+)="([^"]*)"', m.group("attrs")))
        yield m, m.group("type"), href.group("href") if href else None, attrs


def problems(model, layout):
    sheet_id = layout.stem.split(" - ")[0]
    found = []
    for _, kind, href, attrs in groups(layout):
        if href is None:
            found.append(f"{layout.name}: missing {kind} image path")
            continue
        ids = expected(model, sheet_id, kind, href)
        if ids is None:
            return []          # this checkpoint doesn't have the sheet yet
        if isinstance(ids, str):
            found.append(f"{layout.name}: {ids}")
            continue
        for key, value in ids.items():
            if attrs.get(key) != value:
                found.append(f"{layout.name}: {key} is {attrs.get(key)}, should be {value} ({href})")
    return found


def sync(layouts, models, check):
    """For each layout use the newest supplied checkpoint containing that sheet."""
    bad = 0
    for layout in sorted(layouts.glob("*.svg")):
        sheet_id = layout.stem.split(" - ")[0]
        model = next((m for m in models if any(d.Identification == sheet_id and d.Scope == "SHEET"
                                                for d in m.by_type("IfcDocumentInformation"))), None)
        if model is None:
            print(f"{layout.name}: no checkpoint has sheet {sheet_id}")
            bad += 1
            continue
        found = problems(model, layout)
        if check or not found:
            for line in found:
                print(line)
            bad += len(found)
            continue
        data = layout.read_bytes().decode("utf-8")
        for m, kind, href, attrs in reversed(list(groups(layout))):
            if href is None:
                sys.exit(f"{layout.name}: missing {kind} image path")
            ids = expected(model, sheet_id, kind, href)
            if isinstance(ids, str):
                sys.exit(f"{layout.name}: {ids}")
            start = m.start("attrs")
            new = m.group("attrs")
            for key, value in ids.items():
                new = re.sub(rf'{key}="[^"]*"', f'{key}="{value}"', new)
            data = data[:start] + new + data[m.end("attrs"):]
        layout.write_bytes(data.encode("utf-8"))
        remaining = problems(model, layout)
        if remaining:
            sys.exit("\n".join(remaining))
        print(f"{layout.name}: updated ({len(found)} ID(s))")
    return bad


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.project == "quarter":
        bad = 0
        for folder, name in QUARTER.items():
            root = ROOT / "project" / folder
            model = ifcopenshell.open(str(root / name))
            layouts = root / "layouts"
            expected_sheets = {s.Identification for s in model.by_type("IfcDocumentInformation") if s.Scope == "SHEET"}
            numbers = [p.stem.split(" - ")[0] for p in layouts.glob("*.svg")]
            if not expected_sheets or set(numbers) != expected_sheets or len(set(numbers)) != len(numbers):
                sys.exit(f"{folder}: missing, duplicate or unexpected sheet layouts")
            bad += sync(layouts, [model], args.check)
    else:
        checkpoints = sorted((ROOT / "build" / args.project).glob("[0-9][0-9]-*.ifc"))
        models = [ifcopenshell.open(str(p)) for p in reversed(checkpoints)]
        bad = sync(LAYOUTS, models, args.check)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
