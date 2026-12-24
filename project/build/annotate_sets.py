"""The services sets' annotation and sections (Chapter 77.3): what turns a printed model into drawings.

- Size tags: a text annotation on each long run with room for it of duct, pipe or cable tray, in each plan it's drawn in,
  tied to the run's first segment and printing its type's name, `{{type.Name}}` (SD-RECT-500x300,
  CW-DN32, LAD-300), as Bonsai fills it in when it creates the drawing. A run is the collinear
  segments of one type at one height; one tag per run, beside it and turned to read along it, at
  its middle or, if another tag is there, the nearest clear place along it. Risers crossing a plan's cut are tagged beside them.
- Electrical symbols: a symbol annotation on each socket, light fitting, detector, call point and
  board, drawn from the set's own symbols file, with the fittings' own outlines left out by the
  stylesheet, as an electrical drawing shows them.
- Sections: a long section along Building A's corridor and a cross section through the riser shaft,
  on sheets of their own, with marks on the plans the sections cross.

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib

import numpy as np

import ifcopenshell.api.document
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.placement

import drawing_sets as DS
import drawings

OFFSET = 0.052                       # annotations sit just in front of the camera's cut plane
MIN_RUN = 2.5                        # shorter runs aren't tagged
CHAR, HEIGHT = 0.17, 0.32            # a tag's character width and height on a 1:100 plan, in metres
SECTION = {"Scale": "1/100", "HumanScale": "1:100", "CurrentShadingStyle": "Technical",
           "Exclude": "IfcSpace + IfcFurniture + IfcOpeningElement"}
# Building A: a long section along the corridor, looking north; a cross section through the riser
# shaft (x 15.75-19.85), looking east from just west of it so every riser in the shaft is in it.
SECTIONS = [  # name suffix, location, looking, width, height, depth
    ("SECTION 1-1 ALONG THE CORRIDOR", (24.0, 8.4, 10.0), "NORTH", 54.0, 31.0, 4.0),
    ("SECTION 2-2 THROUGH THE RISER SHAFT", (16.0, 15.0, 10.0), "EAST", 38.0, 31.0, 4.5),
]


def _shapes(model, elements):
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    for element in elements:
        if not element.Representation:
            continue
        try:
            shape = ifcopenshell.geom.create_shape(settings, element)
        except RuntimeError:
            continue
        verts = np.array(shape.geometry.verts).reshape(-1, 3)
        yield element, verts.min(axis=0), verts.max(axis=0)


def _plans(model):
    for camera in model.by_type("IfcAnnotation"):
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing") or {}
        if camera.ObjectType == "DRAWING" and pset.get("TargetView") == "PLAN_VIEW":
            m = np.array(drawings._matrix(camera), float)
            block = camera.Representation.Representations[0].Items[0].TreeRootExpression
            cx, cy, cz = m[:3, 3]
            yield camera, (cx - block.XLength / 2, cy - block.YLength / 2, cx + block.XLength / 2,
                           cy + block.YLength / 2), cz - block.ZLength, cz


def _at(x, y, z, along_y=False):
    m = np.eye(4)
    if along_y:   # reading up the sheet, along a run that goes north-south
        m[:3, 0], m[:3, 1] = (0, 1, 0), (-1, 0, 0)
    m[:3, 3] = (x, y, z)
    return m


def tag_runs(model, classes):
    """Report visible runs and risers, short runs and tags that could not fit on each plan."""
    plan_context = drawings.context(model, "Plan", "PLAN_VIEW")
    runs, risers = {}, []
    for element, lo, hi in _shapes(model, [e for c in classes for e in model.by_type(c)]):
        size = hi - lo
        kind = ifcopenshell.util.element.get_type(element)
        name = kind.Name if kind else element.Name
        if size[2] > 1.5 and max(size[0], size[1]) < 1.6:
            risers.append((element, lo, hi))
            continue
        if size[2] > 0.8:
            continue                                       # sloping or odd: not a run
        k = 0 if size[0] >= size[1] else 1
        if size[k] < 0.05:
            continue
        across = round((lo[1 - k] + hi[1 - k]) / 2, 2)
        z = round((lo[2] + hi[2]) / 2, 2)
        runs.setdefault((name, k, across, z), []).append((lo[k], hi[k], element, size[1 - k]))
    tags = short = crowded = 0
    for camera, (x0, y0, x1, y1), z_lo, z_hi in _plans(model):
        before = tags, short, crowded
        z = z_hi - OFFSET
        placed = []   # the tags' boxes on this plan, (x0, y0, x1, y1) in metres: no tag on another

        def free(box, lines=()):
            # Inside the crop with a margin, or the crop cuts the tag (two rainwater tags on P-101's top
            # edge printed as fragments), and clear of the other tags and runs.
            inside = x0 + 0.3 <= box[0] and box[2] <= x1 - 0.3 and y0 + 0.3 <= box[1] and box[3] <= y1 - 0.3
            return inside and not any(box[0] < p[2] and p[0] < box[2] and box[1] < p[3] and p[1] < box[3]
                                      for p in (*placed, *lines))

        level = {}   # this plan's runs, merged through fittings and tees, and their footprints
        for key, pieces in runs.items():
            if not z_lo <= key[3] <= z_hi:
                continue
            pieces = sorted(pieces, key=lambda p: p[0])
            merged = [list(pieces[0])]
            for a, b, element, width in pieces[1:]:
                if a - merged[-1][1] < 1.5:           # through a fitting or a tee: the same run
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b, element, width])
            level[key] = merged
        footprints = [((a, key[2] - w / 2, b, key[2] + w / 2) if key[1] == 0 else (key[2] - w / 2, a, key[2] + w / 2, b))
                      + (key,) for key, merged in level.items() for a, b, _, w in merged]

        for (name, k, across, rz), merged in sorted(level.items(), key=lambda r: -max(p[1] - p[0] for p in r[1])):
            others = [f[:4] for f in footprints if f[4] != (name, k, across, rz)]   # no tag across another run
            for a, b, element, width in merged:
                lo_, hi_ = max(a, (x0, y0)[k]), min(b, (x1, y1)[k])
                if hi_ <= lo_ or not (y0, x0)[k] <= across <= (y1, x1)[k]:
                    continue
                if hi_ - lo_ < MIN_RUN:
                    short += 1
                    continue
                length = len(name) * CHAR
                for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.125, 0.875):
                    mid = lo_ + (hi_ - lo_) * t
                    for side in (1, -1):
                        gap = width / 2 + 0.35 + HEIGHT / 2
                        c = across + side * gap
                        box = ((mid - length / 2, c - HEIGHT / 2, mid + length / 2, c + HEIGHT / 2) if k == 0 else
                               (c - HEIGHT / 2, mid - length / 2, c + HEIGHT / 2, mid + length / 2))
                        if free(box, others):
                            break
                    else:
                        continue
                    break
                else:
                    crowded += 1
                    continue                              # nowhere clear on this plan
                placed.append(box)
                x, y = (mid, c) if k == 0 else (c, mid)
                drawings.add_annotation(model, camera, "TEXT", _at(x, y, z, along_y=(k == 1)), plan_context,
                                        [drawings.text_literal(model, "{{type.Name}}")], product=element)
                tags += 1
        # Risers: one tag each, set off to the east and stacked where several rise side by side.
        for element, lo, hi in sorted(risers, key=lambda r: ((r[1][0] + r[2][0]) / 2, (r[1][1] + r[2][1]) / 2)):
            if not (lo[2] <= z_hi and hi[2] >= z_lo):
                continue
            cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
            if not (x0 <= cx <= x1 and y0 <= cy <= y1):
                continue
            kind = ifcopenshell.util.element.get_type(element)
            length = len(kind.Name if kind else element.Name) * CHAR * 0.8
            for step in range(12):
                y = cy - step * HEIGHT * 0.8
                box = (hi[0] + 0.15, y - HEIGHT * 0.4, hi[0] + 0.15 + length, y + HEIGHT * 0.4)
                if free(box):
                    break
            else:
                crowded += 1
                continue
            placed.append(box)
            drawings.add_annotation(model, camera, "TEXT", _at(box[0] + length / 2, y, z), plan_context,
                                    [drawings.text_literal(model, "{{type.Name}}")], product=element,
                                    properties={"Classes": "small"})
            tags += 1
        print(f"  {camera.Name}: {tags - before[0]} tagged, {short - before[1]} short, "
              f"{crowded - before[2]} without a clear position")
    print(f"  Size tags: {tags + crowded} eligible, {tags} placed, {short} short, {crowded} without a clear position")
    return tags


# --- electrical symbols ------------------------------------------------------------------------
EMERGENCY_TYPES = {"EM-3"}   # luminaire types that are emergency luminaires: the symbol with the bar
SYMBOLS = {   # IFC class: symbol id
    "IfcOutlet": "ele-socket", "IfcLightFixture": "ele-luminaire", "IfcSensor": "ele-detector",
    "IfcAlarm": "ele-call-point", "IfcElectricDistributionBoard": "ele-board"}
SYMBOLS_SVG = """<?xml version="1.0" encoding="utf-8" ?>
<!-- The Rheinhafen Quarter's electrical drawing symbols (Chapter 77.3), after IEC 60617, in paper
     millimetres, and the markers Bonsai's drawings use (section, elevation, tags), drawn for the book.
     Bonsai draws a text annotation's EPset_Annotation.Symbol from this file, in drawings/assets/. -->
<svg xmlns="http://www.w3.org/2000/svg" version="1.1">
    <g id="ele-socket"><path d="M -1.6,0.6 A 1.6,1.6 0 0 1 1.6,0.6 Z" fill="white" stroke="black" style="stroke-width: 0.25;"/><line x1="0" y1="-1" x2="0" y2="-2.4" style="stroke: black; stroke-width: 0.25;"/><line x1="-1.6" y1="0.6" x2="1.6" y2="0.6" style="stroke: black; stroke-width: 0.35;"/></g>
    <g id="ele-luminaire"><circle r="1.4" fill="white" stroke="black" style="stroke-width: 0.25;"/><line x1="-1" y1="-1" x2="1" y2="1" style="stroke: black; stroke-width: 0.25;"/><line x1="-1" y1="1" x2="1" y2="-1" style="stroke: black; stroke-width: 0.25;"/></g>
    <g id="ele-luminaire-emergency"><circle r="1.4" fill="white" stroke="black" style="stroke-width: 0.25;"/><line x1="-1" y1="-1" x2="1" y2="1" style="stroke: black; stroke-width: 0.25;"/><line x1="-1" y1="1" x2="1" y2="-1" style="stroke: black; stroke-width: 0.25;"/><circle r="0.55" fill="black"/></g>
    <g id="ele-detector"><rect x="-1.4" y="-1.4" width="2.8" height="2.8" fill="white" stroke="black" style="stroke-width: 0.25;"/><path d="M -0.8,0.8 L 0,-0.9 L 0.8,0.8" fill="none" stroke="black" style="stroke-width: 0.25;"/></g>
    <g id="ele-call-point"><rect x="-1.4" y="-1.4" width="2.8" height="2.8" fill="white" stroke="black" style="stroke-width: 0.25;"/><circle r="0.7" fill="black"/></g>
    <g id="ele-board"><rect x="-2.4" y="-1.2" width="4.8" height="2.4" fill="white" stroke="black" style="stroke-width: 0.25;"/><path d="M -2.4,1.2 L 2.4,-1.2 L 2.4,1.2 Z" fill="black"/></g>
    <g id="section-tag"><circle r="5" fill="white" stroke="black" style="stroke-width: 0.25;"/><line x1="-5" x2="5" style="stroke: black; stroke-width: 0.25;"/></g>
    <g id="section-arrow"><path style="fill: black;" d="M -7.07 0 0 -7.07 7.07 0"/></g>
    <g id="elevation-tag"><circle r="5" fill="white" stroke="black" style="stroke-width: 0.25;"/><line x1="-5" x2="5" style="stroke: black; stroke-width: 0.25;"/></g>
    <g id="elevation-arrow"><path style="fill: black;" d="M -7.07 0 0 -7.07 7.07 0"/></g>
    <g id="circle-tag"><circle r="5" fill="white" stroke="black" style="stroke-width: 0.25;"/></g>
    <g id="dot"><circle r="1" fill="black"/></g>
</svg>
"""
# The fittings' own outlines give way to the symbols.
SYMBOL_CSS = """
/* Chapter 77.3: the electrical fittings that get a symbol have their outlines left out, exactly
   the classes in SYMBOLS. Protective and switching devices get no symbol of their own: they are
   inside their boards, and the boards' symbols stand for them, so they aren't drawn at all. */
.IfcOutlet, .IfcLightFixture, .IfcSensor, .IfcAlarm, .IfcElectricDistributionBoard { display: none !important; }
"""


def symbols(model, folder, stylesheet):
    """A symbol on every electrical fitting in every plan it's drawn in; the set's symbols file."""
    folder = pathlib.Path(folder)
    (folder / "drawings" / "assets").mkdir(parents=True, exist_ok=True)
    (folder / "drawings" / "assets" / "symbols.svg").write_text(SYMBOLS_SVG, encoding="utf-8")
    css = folder / stylesheet
    if SYMBOL_CSS.strip() not in css.read_text(encoding="utf-8"):
        css.write_text(css.read_text(encoding="utf-8") + SYMBOL_CSS, encoding="utf-8")
    plan_context = drawings.context(model, "Plan", "PLAN_VIEW")
    # Each fitting goes on the plan of the storey it's contained in, and on no other: choosing by
    # where its middle falls between a plan's cut and its depth put Level 5's ceiling lights on the
    # roof plan as well, since the two plans' ranges overlap, and left out fittings outside them.
    plans = list(_plans(model))
    storeys = model.by_type("IfcBuildingStorey")
    plan_storey = {}
    for camera, *_ in plans:
        named = [s for s in storeys if s.Name.upper() in camera.Name.upper()]
        plan_storey[camera.id()] = max(named, key=lambda s: len(s.Name)) if named else None
    elements = [e for c in SYMBOLS for e in model.by_type(c)]
    centres = {e: (lo + hi) / 2 for e, lo, hi in _shapes(model, elements)}
    for element in elements:
        if element not in centres:   # no body: its placement
            centres[element] = np.array(ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3])
    placed, omitted, by_name = 0, [], 0
    for element in elements:
        storey = ifcopenshell.util.element.get_container(element)
        while storey is not None and not storey.is_a("IfcBuildingStorey"):
            storey = ifcopenshell.util.element.get_aggregate(storey)
        cx, cy, cz = centres[element]
        views = [(camera, z_hi) for camera, (x0, y0, x1, y1), z_lo, z_hi in plans
                 if plan_storey[camera.id()] == storey and x0 <= cx <= x1 and y0 <= cy <= y1]
        if not views:
            omitted.append(f"#{element.id()} {element.Name}")
            continue
        symbol = next(s for c, s in SYMBOLS.items() if element.is_a(c))
        if symbol == "ele-luminaire":
            kind = ifcopenshell.util.element.get_type(element)
            if kind and kind.Name in EMERGENCY_TYPES:
                symbol = "ele-luminaire-emergency"
            elif "emergency" in (element.Name or "").lower():
                symbol, by_name = "ele-luminaire-emergency", by_name + 1
        for camera, z_hi in views:
            drawings.add_annotation(model, camera, "TEXT", _at(cx, cy, z_hi - OFFSET), plan_context,
                                    [drawings.text_literal(model, " ")], product=element,
                                    properties={"Symbol": symbol})
            placed += 1
    print(f"  symbols: {placed} placed for {len(elements)} fittings, {len(omitted)} on no plan")
    for name in omitted:
        print(f"    no plan for {name}")
    if by_name:
        print(f"  warning: {by_name} emergency luminaires found by name only, not by type")
    return placed


# --- sections ------------------------------------------------------------------------------------
def inset_references(camera, inset=1.5):
    """Pull the ends of a drawing's reference lines (sections, and on sections the grid) inside its crop.

    Bonsai draws a reference line to the edge of the view, so the bubble at its end sits on the crop's
    edge and the crop cuts it in half: the first issue's six section sheets printed the reciprocal
    section mark cut, and every Building A plan printed the top end of the section through the shaft
    cut. Each end of an axis-aligned line that's within `inset` of the crop is moved to `inset` metres
    inside it (1.5 m is 15 mm at 1:100), leaving room for the whole bubble and its number."""
    block = camera.Representation.Representations[0].Items[0].TreeRootExpression
    half = (block.XLength / 2, block.YLength / 2)
    for rel in drawings.drawing_group(camera).IsGroupedBy:
        for annotation in rel.RelatedObjects:
            if not annotation.is_a("IfcAnnotation") or annotation.ObjectType not in ("SECTION", "GRID"):
                continue
            for representation in annotation.Representation.Representations:
                for item in representation.Items:
                    for curve in ([item] if item.is_a("IfcIndexedPolyCurve") else getattr(item, "Elements", ())):
                        if not curve.is_a("IfcIndexedPolyCurve"):
                            continue
                        points = [list(p) for p in curve.Points.CoordList]
                        if len(points) != 2:
                            continue
                        for axis in (0, 1):
                            other = 1 - axis
                            if abs(points[0][other] - points[1][other]) > 1e-6:
                                continue          # not a line along this axis
                            limit = half[axis] - inset
                            if abs(points[0][axis] - points[1][axis]) <= 2 * inset:
                                continue
                            for point in points:
                                point[axis] = max(-limit, min(limit, point[axis]))
                        curve.Points.CoordList = [tuple(p) for p in points]


def add_sections(model, checkpoint, folder, letter, discipline, titleblock, issue, first, properties=None):
    """The two sections, on sheets of their own after the plans, added to the set's register, and
    their marks on every plan."""
    folder = pathlib.Path(folder)
    stylesheet = next(iter((folder / "drawings" / "assets").glob(f"{titleblock.lower()}.css")))
    settings = {**SECTION, "Stylesheet": f"drawings/assets/{stylesheet.name}", **(properties or {})}
    revision, date, description = issue
    rows = []
    for number, (name, location, looking, width, height, depth) in enumerate(SECTIONS, start=first):
        camera = drawings.add_drawing(model, f"{letter} {name}", "SECTION_VIEW",
                                      drawings.section_matrix(location, looking), width, height, depth, settings)
        camera.GlobalId = DS.stable_guid(checkpoint, camera)
        drawings.sync_references(model, camera)
        inset_references(camera)
        identification = f"{letter}-{100 + number:03d}"
        sheet = drawings.add_sheet(model, identification, name, titleblock)
        ifcopenshell.api.document.edit_information(model, information=sheet, attributes={
            "Revision": revision, "LastRevisionTime": f"{date}T00:00:00", "Description": f"{revision} {description}",
            "Purpose": "A1 For construction", "IntendedUse": "Construction stage"})
        reference = drawings.add_drawing_to_sheet(model, sheet, camera)
        (_, x, y), = DS.fit_views(model, [camera])
        DS.write_layout(folder, sheet, titleblock, reference, camera, x, y)
        rows.append({"Sheet": identification, "Title": name, "Discipline": discipline, "Revision": revision,
                     "Date": date, "Description": description})
    # Once both sections exist, each gets the other's mark: synced as it was made, the first had none
    # for the second, and Bonsai added it later, at full height, cut by the crop on the corridor
    # sections. Then every plan gets both, and every end is pulled inside its crop.
    sections = [c for c in model.by_type("IfcAnnotation") if c.ObjectType == "DRAWING"
                and (ifcopenshell.util.element.get_pset(c, "EPset_Drawing") or {}).get("TargetView") == "SECTION_VIEW"
                and c.Name.startswith(f"{letter} SECTION")]
    for camera in sections + [c for c, *_ in _plans(model)]:
        drawings.sync_references(model, camera)
        inset_references(camera)
    register = folder / "drawings" / "register.csv"
    existing = list(csv.DictReader(open(register, encoding="utf-8"))) if register.exists() else []
    keep = [r for r in existing if r["Sheet"] not in {row["Sheet"] for row in rows}]
    with open(register, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(keep + rows)
    DS.finished_views(model)
    return rows
