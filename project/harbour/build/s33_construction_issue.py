"""ARC, step 33: the architect's set at construction issue C01 (Chapter 77.2).

Every sheet of the design set, A-000 to A-601, drawn again from ARC-32 (the fit-out, the basement's
rooms, the market hall's spaces and the riser shaft are all new since the design issue) and issued
for construction: revision C01, suitability A1 "For construction", the construction stage. The
register gets a row for each. Every plan's, elevation's and section's section and grid lines are pulled
inside its crop (annotate_sets.inset_references, the services sets' rule), so no bubble is cut by the
crop: the design issue printed "A-3" for "A-302" at the edge of every Building A plan.

On the apartment plans (levels 4 and 5) the rooms' tags are placed again (place_room_tags): at
3.5 mm, "04.15 Bedroom 1" on one line was wider than the bedroom, and step 29 put each tag at its
room's centre, where a door's tag, a window's tag or a grid line could be. Each tag is now three
lines at 2.5 mm (number, use, area), placed at the point nearest the room's centre where it fits
inside the room clear of the door and window tags, the door swings, the grid lines and the tags
already placed. Where three lines don't fit, two do ("04.24 Hall" and the area); a
room too crowded for either gets its tag where it overlaps least, and is reported. The sheets are created by scripts/drawings/create_set.py, with the
site model linked for the site plan as Chapter 65 does. The register is sorted by date, and the
register sheet's schedule is made big enough to show it all. The door and room schedules on A-601 are
written again from this model (step 24's write_schedules): since step 24 the apartments have become
rooms, the riser shaft has taken area from six spaces (00.07, 01.02, 02.02, 03.02, and
04.54 and 05.54, the living rooms of apartments 04.05 and 05.05) and new doors have marks, and a schedule left
as step 24 wrote it would issue the design figures.

Last, every sheet of drawings is laid out again (fit_sheets): each view at the largest ISO 5455
scale at which the sheet's views fit inside the border, clear of the title block, and the views
centred in that space. The design issue kept each view where step 23 put it, at the scale step 18
gave it: the site plan was 1:500 in a corner of an A1 sheet that holds it at 1:200.

Licence: GPL-3.0-or-later.
"""
import re

import ifcopenshell.api.document
import ifcopenshell.api.pset
import ifcopenshell.util.element
import pandas

import annotate_sets  # noqa: E402
import drawing_sets  # noqa: E402
import drawings  # noqa: E402
import layouts
import s22_titleblock
import s24_schedules
import s23_sheet_set

CHECKPOINT = "ARC-33-construction-issue"
ROOM_TAG_PLANS = ("A LEVEL 4 PLAN", "A LEVEL 5 PLAN")
TEXT_HEIGHT = 0.25          # 2.5 mm at 1:100, in metres on the plan
CHAR_WIDTH = 0.75 * TEXT_HEIGHT     # measured on the printed sheets: about 0.19 m a character
LINE = 1.75 * TEXT_HEIGHT           # and 0.44 m a line


def _box(x, y, lines, pad=0.08):
    """The area a tag of these lines covers, centred on (x, y), in plan metres."""
    import shapely
    w = max(len(t) for t in lines) * CHAR_WIDTH / 2 + pad
    h = len(lines) * LINE / 2 + pad
    return shapely.box(x - w, y - h, x + w, y + h)


def place_room_tags(model):
    """Each room tag on the apartment plans: three lines at 2.5 mm, at the clear point nearest its room's
    centre. Returns (placed, crowded): the tags moved, and the rooms with no clear place."""
    import re
    import numpy as np
    import shapely
    import ifcopenshell.api.pset
    import ifcopenshell.geom
    import ifcopenshell.util.element as U
    import ifcopenshell.util.shape

    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    def outline(element):
        shape = ifcopenshell.geom.create_shape(settings, element)
        v = ifcopenshell.util.shape.get_vertices(shape.geometry)
        f = ifcopenshell.util.shape.get_faces(shape.geometry)
        return shapely.union_all([p for p in (shapely.Polygon(v[t][:, :2]) for t in f) if p.area > 1e-9])

    grids = [a for g in model.by_type("IfcGrid") for a in g.UAxes + g.VAxes]
    grid_lines = shapely.union_all([shapely.LineString([p.Coordinates for p in a.AxisCurve.Points]).buffer(0.1)
                                    for a in grids]
                                   + [shapely.LineString([(-100, 8.4), (200, 8.4)]).buffer(0.1),     # section B-B
                                      shapely.LineString([(34.5, -100), (34.5, 100)]).buffer(0.1)])  # section A-A
    placed, crowded = 0, []
    for camera in (drawings.camera(model, name) for name in ROOM_TAG_PLANS):
        members = [o for r in drawings.drawing_group(camera).IsGroupedBy for o in r.RelatedObjects
                   if o.is_a("IfcAnnotation") and o.ObjectType == "TEXT"]
        product = {o: next((r.RelatingProduct for r in o.HasAssignments if r.is_a("IfcRelAssignsToProduct")), None)
                   for o in members}
        rooms = [o for o in members if product[o] is not None and product[o].is_a("IfcSpace")
                 and re.fullmatch(r"0[45]\.[1-6]\d", product[o].Name or "")]
        tags = [o for o in members if product[o] is not None and product[o].is_a() in ("IfcDoor", "IfcWindow")]
        obstacles = []
        for tag in tags:
            x, y = drawings._matrix(tag)[:2, 3]
            obstacles.append(shapely.box(x - 0.9, y - 0.6, x + 0.9, y + 0.85))       # symbol and mark above it
            if product[tag].is_a("IfcDoor"):
                obstacles.append(outline(product[tag]).envelope.buffer(0.05))         # the swing
        hard = shapely.union_all(obstacles)
        taken = []
        for tag in sorted(rooms, key=lambda t: product[t].Name):
            space = product[tag]
            three = [space.Name, space.LongName or "", "00.0 m²"]
            two = [f"{space.Name} {space.LongName or ''}", "00.0 m²"]
            room = outline(space).buffer(-0.12)
            centre = room.representative_point() if not room.contains(room.centroid) else room.centroid
            minx, miny, maxx, maxy = room.bounds
            candidates = sorted(((x, y) for x in np.arange(minx, maxx, 0.1) for y in np.arange(miny, maxy, 0.1)),
                                key=lambda p: (p[0] - centre.x) ** 2 + (p[1] - centre.y) ** 2)
            chosen = None
            # Three lines clear of everything; then clear of the tags and swings but not the grid; then
            # two shorter lines; and in a room too crowded for any, where it overlaps least.
            for lines in (three, two):
                for avoid in (shapely.union_all([hard, grid_lines] + taken), shapely.union_all([hard] + taken)):
                    chosen = next((p for p in candidates
                                   if room.contains(b := _box(*p, lines)) and not b.intersects(avoid)), None)
                    if chosen:
                        break
                if chosen:
                    break
            if chosen is None:
                lines = two
                avoid = shapely.union_all([hard] + taken)
                inside = [p for p in candidates if room.buffer(0.12).contains(_box(*p, lines))] or candidates
                chosen = min(inside, key=lambda p: _box(*p, lines).intersection(avoid).area)
                crowded.append(space.Name)
            taken.append(_box(*chosen, lines))
            drawings.move(model, tag, (chosen[0], chosen[1], drawings._matrix(tag)[2, 3]))
            literals = [i for r in tag.Representation.Representations for i in r.Items if i.is_a("IfcTextLiteral")]
            area = literals[-1].Literal
            context = tag.Representation.Representations[0].ContextOfItems
            texts = ["{{Name}}", "{{LongName}}", area] if lines is three else ["{{Name}} {{LongName}}", area]
            drawings.replace_shape(model, tag, context, [drawings.text_literal(model, t) for t in texts])
            pset = U.get_pset(tag, "EPset_Annotation")
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"Classes": "regular"})
            placed += 1
    return placed, crowded
ISSUE = ("C01", "2027-01-15", "Construction issue")


def build(model):
    revision, date, description = ISSUE
    for sheet in (d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET"):
        ifcopenshell.api.document.edit_information(model, information=sheet, attributes={
            "Revision": revision, "LastRevisionTime": f"{date}T00:00:00", "Description": f"{revision} {description}",
            "Purpose": "A1 For construction", "IntendedUse": "Construction stage"})
    # Every plan, elevation and section: the reference lines' ends 15 mm inside the crop at the view's
    # scale, so no grid or section bubble is cut. (The first C01 run did the plans only, and the
    # elevations and sections printed their grid bubbles as half circles.) Not the site plan, whose
    # grid is the survey's, nor the details, which have no references.
    for camera in model.by_type("IfcAnnotation"):
        if camera.ObjectType != "DRAWING" or camera.Name == "SITE PLAN" or camera.Name.startswith("DETAIL"):
            continue
        if drawings.target_view(camera) in ("PLAN_VIEW", "ELEVATION_VIEW", "SECTION_VIEW"):
            scale = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing", "Scale")
            annotate_sets.inset_references(camera, inset=0.015 * float(scale.split("/")[1]))
    placed, crowded = place_room_tags(model)
    # The bridge's tag, from its centre on the section line B-B, to the south half of the bridge.
    level1 = drawings.camera(model, "A LEVEL 1 PLAN")
    for rel in drawings.drawing_group(level1).IsGroupedBy:
        for tag in rel.RelatedObjects:
            if tag.is_a("IfcAnnotation") and tag.ObjectType == "TEXT" and any(
                    r.RelatingProduct.is_a("IfcSpace") and r.RelatingProduct.Name == "01.07"
                    for r in tag.HasAssignments if r.is_a("IfcRelAssignsToProduct")):
                drawings.move(model, tag, (51.2, 7.6, drawings._matrix(tag)[2, 3]))
    print(f"  {placed} room tags placed on the apartment plans; no clear place: {crowded or 'none'}")
    s23_sheet_set.update_register(model)
    s24_schedules.write_schedules(model, layouts.ROOT)
    # The register, in the order the revisions were issued, and on A-000 at a size that shows it all:
    # the design issue's 260 x 60 mm held its first few rows.
    register = pandas.read_excel(s22_titleblock.REGISTER, engine="odf", dtype=str)
    # Written with each column as wide as its longest entry: pandas sets no widths, and Bonsai then draws
    # every column the same width, which cut "DRAWING REGISTER" and the descriptions short.
    drawings.write_schedule(register.sort_values(["Sheet", "Date", "Revision"], kind="stable"), s22_titleblock.REGISTER)
    cover = next(d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET" and d.Identification == "A-000")
    reference = next(r for r in cover.HasDocumentReferences if r.Description == "SCHEDULE")
    schedule = next(d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SCHEDULE"
                    and d.Name == "RHQ DRAWING REGISTER")
    layouts.write(cover, "KMU-A1", "A1", [("SCHEDULE", reference, schedule, 40.0, 40.0, 300.0, 420.0)])
    # The elevations show the buildings, not the survey's trees: the site model is linked for the set
    # (the site plan needs it), and its plane trees stood in front of both elevation sheets' façades.
    for name in ("SOUTH ELEVATION", "NORTH ELEVATION", "EAST ELEVATION", "WEST ELEVATION"):
        camera = drawings.camera(model, name)
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
        ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={
            "Exclude": 'IfcGeographicElement, Name=/Plane tree.*/'})
    fit_sheets(model)
    drawing_sets.finished_views(model)
    return model



def _views(sheet):
    """The sheet's drawings from its layout, in order, and whether they're stacked (one above the other)
    rather than side by side; nothing for a sheet that holds a schedule."""
    text = (layouts.ROOT / "layouts" / f"{sheet.Identification} - {sheet.Name}.svg").read_text(encoding="utf-8")
    if 'data-type="schedule"' in text:
        return None, None
    found = re.findall(r'data-drawing="([^"]+)"><image data-type="foreground" xlink:href="[^"]*" x="[^"]+" y="([^"]+)"', text)
    return [guid for guid, _ in found], len({y for _, y in found}) > 1


def fit_sheets(model):
    """Each sheet of drawings: its views at the largest standard scales that fit, centred
    (drawing_sets.fit_views, the rule every Rheinhafen Quarter set follows)."""
    for sheet in sorted((d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET"),
                        key=lambda d: d.Identification):
        guids, stacked = _views(sheet)
        if not guids:
            continue
        placed = drawing_sets.fit_views(model, [model.by_guid(g) for g in guids], stacked)
        if placed is None:
            print(f"  {sheet.Identification}: its views don't fit at any standard scale")
            continue
        items = [("DRAWING", next(r for r in sheet.HasDocumentReferences if r.Location == f"drawings/{camera.Name}.svg"),
                  camera, x, y) for camera, x, y in placed]
        layouts.write(sheet, "KMU-A1", "A1", items)
        print(f"  {sheet.Identification}: " + ", ".join(
            ifcopenshell.util.element.get_pset(c, "EPset_Drawing", "HumanScale") for c, _, _ in placed))
