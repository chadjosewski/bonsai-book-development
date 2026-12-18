"""MBR-PIP-C01-drawings: what the piping layouts still needed for construction (Chapter 105.2).

- A plant grid on the rack's frames: axes 1 to 12 at the frames, A and B along the rack's two
  column lines. Bonsai draws it on every layout and section, as it draws a building's grid.
- Every item of equipment's plant coordinates under its tag on the 1:100 layouts, and a dimension
  chain between the grid's axes along each layout's edge.
- Every pipe support off the rack marked with its standard type, PS-1 to PS-5, read from the steel
  model; the rack's own shoes, PS-6, are covered by a note on the details sheet.
- Two sections at 1:50 on sheet PL-108: across the rack at frame 4, and through the compressor
  shelter, with the elevations of the rack's tiers and the shelter's roof.
- The standard support details at 1:20 on sheet PL-109: one cut through a real support of each type.

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "project" / "build"))

import numpy as np

import ifcopenshell
import ifcopenshell.api.document
import ifcopenshell.api.grid
import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.util.element
import ifcopenshell.util.placement

import drawing_sets as DS
import drawings
import definitions as D
import routing as RT
import s08_layouts as L

CHECKPOINT = "MBR-PIP-C01-drawings"
CHAR, HEIGHT = L.CHAR, L.HEIGHT
FRAMES = {str(n + 1): x for n, x in enumerate(np.arange(D.RACK_X[0], D.RACK_X[1] + 0.01, D.RACK_BAY))}
ROWS = {"A": D.RACK_Y[0], "B": D.RACK_Y[1]}
MARKS = {   # the steel model's MBR_Support.Type: the standard support's mark and its name on the details sheet
    "Post from grade": ("PS-1", "POST FROM GRADE"),
    "Post on the compressor shelter roof": ("PS-2", "POST ON THE SHELTER ROOF"),
    "Post on the rack's top stringer": ("PS-3", "POST ON THE RACK STRINGER"),
    "Rod hanger from the shelter roof": ("PS-4", "HANGER FROM THE SHELTER ROOF"),
    "Rod hanger from a rack stringer": ("PS-5", "HANGER FROM A RACK STRINGER"),
    "Welded shoe, 100 mm, guided": ("PS-6", "SHOE ON THE RACK BEAM"),
}
# The details: the support each is cut through, chosen clear of other lines, and the view's height band.
DETAILS = {"PS-1": "400-PG-1001-C1-N shoe at support 1", "PS-2": "100-CO-1006-A1-N shoe at support 2",
           "PS-3": "80-FL-7012-A1-N shoe at support 1", "PS-4": "300-PG-1010-C1-N support 1 hanger",
           "PS-5": "250-PG-2006-B1-N support 2 hanger", "PS-6": "300-PG-1003-C1-N shoe at frame 3"}
NOTES = {    # what each detail is made of, from the steel model's types
    "PS-1": "POST HEA 160 FROM GRADE, HEAD IPE 160 x 700, SHOE 300 x 20, GUIDED",
    "PS-2": "POST HEA 160 ON THE SHELTER ROOF, HEAD IPE 160 x 700, SHOE 300 x 20",
    "PS-3": "POST HEA 160 ON THE RACK'S TOP STRINGER, HEAD IPE 160 x 700, SHOE 300 x 20",
    "PS-4": "ROD M20 WITH PIPE CLAMP, FROM THE SHELTER ROOF",
    "PS-5": "ROD M20 WITH PIPE CLAMP, FROM THE RACK STRINGER ABOVE",
    "PS-6": "WELDED SHOE 100 MM, GUIDED. PS-6 AT EVERY RACK FRAME UNLESS NOTED",
}
SECTIONS = [  # name, centre (the cut plane's), looking, width, height, depth
    ("PL SECTION 1-1 ACROSS THE PIPE RACK", (52.0, 39.0, 5.75), "EAST", 15.0, 12.5, 3.5),
    ("PL SECTION 2-2 THROUGH THE COMPRESSOR SHELTER", (52.0, 28.0, 4.0), "EAST", 18.0, 10.0, 10.5),
]
SECTION = {"Scale": "1/50", "HumanScale": "1:50", "CurrentShadingStyle": "Technical",
           "Exclude": "IfcSpace + IfcOpeningElement + IfcDistributionPort"}
DETAIL_CSS = """
/* Moorbrück gas plant: support details (Chapter 105.2). The steel is the subject, in black; the pipe
   it carries in a mid grey; everything else light. */
.IfcBeam, .IfcMember, .IfcColumn, .IfcPlate { stroke: #000000 !important; }
.cut.IfcBeam, .cut.IfcMember, .cut.IfcColumn { fill: #d0d0d0 !important; }
.IfcPipeSegment, .IfcPipeFitting, .IfcValve, .IfcFlowMeter { stroke: #6a6a6a !important; }
.IfcSlab, .IfcRoof, .IfcPavement, .IfcCourse, .IfcFooting, .IfcEarthworksFill { stroke: #b4b4b4 !important; }
"""


def steel_model():
    built = ROOT / "build" / "gasplant" / "MBR-STR-C01.ifc"
    return ifcopenshell.open(str(built if built.exists() else ROOT / "project" / "gasplant" / "MBR-STR-C01.ifc"))


def supports():
    """(mark, name, x, y, z, along_x) for every support in the steel model, from its shoe or its hanger;
    along_x: whether the pipe it carries runs east-west there, from the line's route."""
    routes = {r.line.number: r for r in RT.route_all()}
    out, steel = [], steel_model()
    for e in steel.by_type("IfcMember"):
        kind = ifcopenshell.util.element.get_pset(e, "MBR_Support", "Type")
        if not kind:
            continue
        x, y, z = (float(v) for v in ifcopenshell.util.placement.get_local_placement(e.ObjectPlacement)[:3, 3])
        route = routes[e.Name.split()[0]]
        best = None
        for p, q in zip(route.points, route.points[1:]):
            if abs(p[2] - q[2]) > 1e-6:
                continue
            k = 0 if abs(q[0] - p[0]) > 1e-6 else 1
            lo, hi = sorted((p[k], q[k]))
            t = min(max((x, y)[k], lo), hi)
            d = abs((x, y)[k] - t) + abs((x, y)[1 - k] - p[1 - k])
            if best is None or d < best[0]:
                best = (d, k == 0)
        out.append((MARKS[kind][0], e.Name, x, y, z, best[1]))
    return out


def plant_grid(model):
    """The plant grid: the rack's frames, 1 to 12, and its column lines, A and B."""
    site = model.by_type("IfcSite")[0]
    grid = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGrid", name="Plant grid")
    ifcopenshell.api.geometry.edit_object_placement(model, product=grid)
    ifcopenshell.api.spatial.assign_container(model, products=[grid], relating_structure=site)
    x0, y0, x1, y1 = L.PLOT
    for tag, y in ROWS.items():
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="UAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x0 - 1, y, 0.0]), p2=np.array([x1 + 1, y, 0.0]), grid_axis=axis)
    for tag, x in FRAMES.items():
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="VAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x, y0 - 1, 0.0]), p2=np.array([x, y1 + 1, 0.0]), grid_axis=axis)
    return grid


def _plans(model):
    for camera in model.by_type("IfcAnnotation"):
        if camera.ObjectType == "DRAWING" and drawings.target_view(camera) == "PLAN_VIEW":
            m = drawings._matrix(camera)
            w, h, _ = drawings._block(camera)
            yield camera, (m[0][3] - w / 2 + 1, m[1][3] - h / 2 + 1, m[0][3] + w / 2 - 1, m[1][3] + h / 2 - 1), m[2][3] - L.OFFSET


def _label_boxes(camera):
    """The boxes of the labels already on a plan: equipment tags (large) and line numbers."""
    boxes = []
    for rel in drawings.drawing_group(camera).IsGroupedBy:
        for a in rel.RelatedObjects:
            if not a.is_a("IfcAnnotation") or a.ObjectType != "TEXT":
                continue
            m = drawings._matrix(a)
            text = a.Representation.Representations[0].Items[0].Literal
            props = ifcopenshell.util.element.get_pset(a, "EPset_Annotation") or {}
            f = L.LARGE if props.get("Classes") == "large" else 1.0
            w, h = len(text) * CHAR * f, HEIGHT * f
            if abs(m[0][0]) < 0.5:   # reading up the sheet
                w, h = h, w
            boxes.append((m[0][3] - w / 2, m[1][3] - h / 2, m[0][3] + w / 2, m[1][3] + h / 2))
    return boxes


def locate_equipment(model):
    """Every item of equipment's plant coordinates under its tag, on the 1:100 layouts, and a dimension
    chain along each layout's edge between the grid's axes, so the grid can be set out."""
    plan = drawings.context(model, "Plan", "PLAN_VIEW")
    count = 0
    for camera, (x0, y0, x1, y1), z in _plans(model):
        if "OVERALL" in camera.Name:
            continue
        placed = _label_boxes(camera)
        for e in D.EQUIPMENT:
            ex, ey = e.at[:2]
            if not (x0 <= ex <= x1 and y0 <= ey <= y1):
                continue
            text = f"E {ex:.3f} N {ey:.3f}"
            w, h = len(text) * CHAR * 0.75, HEIGHT * 0.75
            # The whole coordinate inside the view, or it's clipped at the view's edge (C-301 lost one end
            # on each of PL-103 and PL-104): shift it inward along x, then try below and above the tag.
            shift = max(0.0, x0 + 0.3 - (ex - w / 2)) - max(0.0, (ex + w / 2) - (x1 - 0.3))
            box = None
            for dx, dy in [(shift + sx, sy) for sx in (0.0, -2.0, 2.0, -4.0, 4.0)
                           for sy in (-0.75, 0.75, -1.5, 1.5, -2.25, 2.25)]:
                candidate = (ex + dx - w / 2, ey + dy - h / 2, ex + dx + w / 2, ey + dy + h / 2)
                if (candidate[1] >= y0 + 0.3 and candidate[3] <= y1 - 0.3 and not L._overlaps(candidate, placed)):
                    box = candidate
                    break
            if box is None:
                print(f"  coordinates of {e.tag} not placed on {camera.Name}: no clear place inside the view")
                continue
            placed.append(box)
            drawings.add_annotation(model, camera, "TEXT", L._at(ex + dx, ey + dy, z), plan,
                                    [drawings.text_literal(model, text)], properties={"Classes": "small"})
            count += 1
        # The chains: between the frames along the layout's south edge, and A to B up its west edge.
        xs = [v for v in FRAMES.values() if x0 <= v <= x1]
        if len(xs) > 1:
            y = y0 + 1.2
            drawings.add_annotation(model, camera, "DIMENSION", L._at(xs[0], y, z), plan,
                                    [drawings.curve_set(model, [(v - xs[0], 0.0) for v in xs])])
        ys = [v for v in ROWS.values() if y0 <= v <= y1]
        if len(ys) > 1:
            x = x0 + 1.2
            drawings.add_annotation(model, camera, "DIMENSION", L._at(x, ys[0], z), plan,
                                    [drawings.curve_set(model, [(0.0, v - ys[0]) for v in ys])])
    return count


def mark_supports(model, found):
    """Each support's mark beside it, on every 1:100 layout it's on; the rack's shoes are left to the note."""
    plan = drawings.context(model, "Plan", "PLAN_VIEW")
    count = 0
    for camera, (x0, y0, x1, y1), z in _plans(model):
        if "OVERALL" in camera.Name:
            continue
        placed = _label_boxes(camera)
        for mark, name, x, y, sz, along_x in sorted(found, key=lambda s: (s[2], s[3])):
            if mark == "PS-6" or not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            w, h = len(mark) * CHAR * 0.75, HEIGHT * 0.75
            # Beside the pipe, across it: north or south of a pipe running east-west, east or west otherwise.
            offsets = ([(0, 0.55), (0, -0.55), (0.6, 0.55), (-0.6, -0.55)] if along_x in (True, None) else
                       [(0.55 + w / 2, 0), (-0.55 - w / 2, 0), (0.55 + w / 2, 0.4), (-0.55 - w / 2, -0.4)])
            # Further out in steps if the near places are taken: a mark left off without a word was how
            # 5 of the 66 supports off the rack came to have none.
            for dx, dy in offsets + [(dx * f, dy * f) for f in (2.0, 3.0) for dx, dy in offsets]:
                box = (x + dx - w / 2, y + dy - h / 2, x + dx + w / 2, y + dy + h / 2)
                if not L._overlaps(box, placed) and x0 <= box[0] and box[2] <= x1 and y0 <= box[1] and box[3] <= y1:
                    break
            else:
                print(f"  {mark} at E {x:.1f} N {y:.1f} not marked on {camera.Name}: no clear place")
                continue
            placed.append(box)
            drawings.add_annotation(model, camera, "TEXT", L._at(x + dx, y + dy, z), plan,
                                    [drawings.text_literal(model, mark)], properties={"Classes": "small"})
            count += 1
    return count


def _section_text(model, camera, point, text, classes=None):
    """A note on a section, in its plane: Bonsai's text, placed in world coordinates and facing the camera."""
    m = np.array(drawings._matrix(camera), float)
    m[:3, 3] = point
    context = drawings.context(model, "Model", "SECTION_VIEW")
    # A long note in lines of at most 32 characters, each a literal of its own: as one line, PS-3's ran
    # past the detail's edge and printed as "... SHOE 300 x".
    lines, line = [], ""
    for word in text.split(" "):
        if line and len(line) + 1 + len(word) > 32:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    return drawings.add_annotation(model, camera, "TEXT", m, context,
                                   [drawings.text_literal(model, line, alignment="bottom-left") for line in lines],
                                   properties={"Classes": classes} if classes else None)


def _sheet(model, folder, identification, name, issue, cameras, columns=None):
    """A sheet with several drawings, its layout written as Bonsai writes one: the views in rows of
    `columns`, at the largest standard scale that fits, centred (drawing_sets.fit_views)."""
    revision, date, description = issue
    sheet = drawings.add_sheet(model, identification, name, "EAP-A1")
    ifcopenshell.api.document.edit_information(model, information=sheet, attributes={
        "Revision": revision, "LastRevisionTime": f"{date}T00:00:00", "Description": f"{revision} {description}",
        "Purpose": "A1 For construction", "IntendedUse": "Construction stage"})
    w, h = DS.PAPER
    svg = (DS.HEADER.format(w=w, h=h) + '    <g data-type="titleblock" ns1:insensitive="true">\n'
           f'        <image xlink:href="titleblocks/EAP-A1.svg" x="0" y="0" width="{w:g}" height="{h:g}" />\n    </g>\n')
    for camera, x, y in DS.fit_views(model, cameras, columns=columns):
        reference = drawings.add_drawing_to_sheet(model, sheet, camera)
        bw, bh, _ = drawings._block(camera)
        denominator = float(ifcopenshell.util.element.get_pset(camera, "EPset_Drawing", "Scale").split("/")[1])
        dw, dh = 1000.0 * bw / denominator, 1000.0 * bh / denominator
        svg += (f'<g data-type="drawing" data-id="{reference.id()}" data-drawing="{camera.GlobalId}">'
                f'<image data-type="foreground" xlink:href="../drawings/{camera.Name}.svg" x="{x:g}" y="{y:g}" '
                f'width="{dw:g}" height="{dh:g}" /><image data-type="view-title" xlink:href="assets/view-title.svg" '
                f'x="{x:g}" y="{y + dh + 3:g}" width="{DS.VIEW_TITLE_WIDTH:g}" height="10.0" /></g>\n')
    (pathlib.Path(folder) / "layouts" / f"{identification} - {name}.svg").write_text(svg + "</svg>\n", encoding="utf-8")
    return {"Sheet": identification, "Title": name, "Discipline": "Piping", "Revision": revision, "Date": date,
            "Description": description}


def sections(model, folder):
    stylesheet = "drawings/assets/eap-a1.css"
    cameras = []
    for name, location, looking, width, height, depth in SECTIONS:
        camera = drawings.add_drawing(model, name, "SECTION_VIEW", drawings.section_matrix(location, looking),
                                      width, height, depth, {**SECTION, "Stylesheet": stylesheet})
        camera.GlobalId = DS.stable_guid(CHECKPOINT, camera)
        drawings.sync_references(model, camera)
        cameras.append(camera)
    rack, shelter = cameras
    # The elevations: tops of steel of the rack's tiers, and the shelter's roof, at the view's right edge.
    for tier, z in D.TIERS.items():
        _section_text(model, rack, (52.0, 46.0, z + 0.1), f"TOS {tier.upper()} TIER +{z:.3f}")
    _section_text(model, rack, (52.0, 46.0, 0.1), "GRADE +0.000")
    _section_text(model, shelter, (52.0, 36.2, D.SHELTER[4] + 0.1), f"SHELTER ROOF +{D.SHELTER[4]:.3f}")
    _section_text(model, shelter, (52.0, 36.2, 0.1), "GRADE +0.000")
    for camera, *_ in _plans(model):
        drawings.sync_references(model, camera)
    return _sheet(model, folder, "PL-108", "SECTIONS", L.ISSUE, [rack, shelter])


def details(model, folder, found):
    css = pathlib.Path(folder) / "drawings" / "assets" / "eap-a1-details.css"
    base = (pathlib.Path(folder) / "drawings" / "assets" / "eap-a1.css").read_text(encoding="utf-8")
    css.write_text(base.split("/* Moorbrück gas plant: piping layouts")[0] + DETAIL_CSS, encoding="utf-8")
    by_name = {s[1]: s for s in found}
    views = []
    for n, (mark, title) in enumerate(MARKS.values()):
        _, name, x, y, z, along_x = by_name[DETAILS[mark]]
        # Cut across the pipe, just before the support, looking along the pipe through it.
        if along_x is False:
            location, looking, centre = (x, y - 0.3, None), "NORTH", x
        else:
            location, looking, centre = (x - 0.3, y, None), "EAST", y
        above = min((t for t in (*D.TIERS.values(), D.SHELTER[4]) if t > z + 0.1), default=z + 1.0)
        low, high = {"PS-1": (-0.3, z + 0.7), "PS-2": (D.SHELTER[4] - 0.4, z + 0.7), "PS-3": (D.TIERS["upper"] - 0.4, z + 0.7),
                     "PS-4": (z - 0.6, D.SHELTER[4] + 0.4), "PS-5": (z - 0.6, above + 0.4), "PS-6": (z - 0.6, z + 0.7)}[mark]
        location = (location[0], location[1], (low + high) / 2)
        camera = drawings.add_drawing(model, f"PL DETAIL {mark} {title}", "SECTION_VIEW",
                                      drawings.section_matrix(location, looking), 2.4, high - low, 0.6,
                                      {**SECTION, "Scale": "1/20", "HumanScale": "1:20",
                                       "Stylesheet": "drawings/assets/eap-a1-details.css", "GlobalReferencing": False})
        camera.GlobalId = DS.stable_guid(CHECKPOINT, camera)
        views.append(camera)
    # Each detail's note, top left: what it's made of; PS-6's makes the rack's shoes a standard, so none is
    # marked on the layouts.
    for camera, mark in zip(views, MARKS.values()):
        m = drawings._matrix(camera)
        width, height, _ = drawings._block(camera)
        corner = m[:3, 3] - m[:3, 0] * (width / 2 - 0.08) + m[:3, 1] * (height / 2 - 0.2)
        _section_text(model, camera, corner, NOTES[mark[0]], "small")
    return _sheet(model, folder, "PL-109", "TYPICAL PIPE SUPPORT DETAILS", L.ISSUE, views, columns=3)


def view_titles(folder):
    """The book's view title, wide enough for the longest names (drawing_sets.VIEW_TITLE): s08's layouts
    were written before it, so they're given its width here."""
    DS.write_view_title(folder)
    for layout in (pathlib.Path(folder) / "layouts").glob("PL-*.svg"):
        text = layout.read_text(encoding="utf-8")
        layout.write_text(text.replace('width="50.222462" height="10.0"', f'width="{DS.VIEW_TITLE_WIDTH:g}" height="10.0"'), encoding="utf-8")


def build(model):
    folder = HERE.parent
    found = supports()
    plant_grid(model)
    for camera, *_ in _plans(model):
        drawings.sync_references(model, camera)
    located = locate_equipment(model)
    marked = mark_supports(model, found)
    rows = [sections(model, folder), details(model, folder, found)]
    register = folder / "drawings" / "register.csv"
    existing = [r for r in csv.DictReader(open(register, encoding="utf-8")) if r["Sheet"] not in ("PL-108", "PL-109")]
    with open(register, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(existing[0]))
        writer.writeheader()
        writer.writerows(existing + rows)
    view_titles(folder)
    print(f"  grid {len(FRAMES)} x {len(ROWS)}, {located} coordinates, {marked} support marks, 2 sections, {len(MARKS)} details")
    return model
