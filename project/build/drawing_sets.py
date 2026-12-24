"""A consultant's construction drawing set, as data in the consultant's own IFC (Chapter 77.2).

Each discipline's set is made the same way the architect's was in Chapters 58 and 62-63:

- the project grid, which a consultant's model doesn't have until it's given one, copied from the
  architect's definitions so the plans carry the same grid lines and bubbles;
- a plan camera per storey, cut just under the slab soffit so that everything in the ceiling void
  is drawn below the cut, with the consultant's stylesheet: the architecture, drawn from the linked
  architect's model, in grey, the consultant's own elements in black;
- an A1 sheet per drawing on the consultant's own title block, stamped with the construction issue's
  revision, and its layout SVG in the consultant's layouts/ folder;
- a drawing register as a spreadsheet.

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib
import re

import numpy as np

import ifcopenshell.api.document
import ifcopenshell.guid
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.grid
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.util.element

import common
import drawings

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
GRID_X = {str(n): 8.0 * (n - 1) for n in range(1, 8)}
GRID_Y = {"A": 0.0, "B": 6.0, "C": 10.8, "D": 16.8}
GRID_EXTENSION = 2.0
SOFFIT_GAP = 0.27                       # the cut: 20 mm under a 250 mm slab's soffit
A_CENTRE, A_SIZE = (24.0, 12.0), (64.0, 40.0)
B_CENTRE, B_SIZE = (73.0, 7.0), (44.0, 30.0)
PAPER = (841.0, 594.0)
HEADER = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:ns1="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" '
          'xmlns:xlink="http://www.w3.org/1999/xlink" id="root" version="1.1" width="{w}mm" height="{h}mm" '
          'viewBox="0 0 {w} {h}">\n')

# The architecture, linked, in grey; whatever the consultant models stays in Bonsai's black.
UNDERLAY_CSS = """
/* Rheinhafen Quarter: the consultants' construction drawings (Chapter 77.2). The architect's model
   is linked and drawn as an underlay, in grey, under the consultant's own elements. */
.IfcWall, .IfcSlab, .IfcColumn, .IfcBeam, .IfcDoor, .IfcWindow, .IfcStair, .IfcStairFlight, .IfcRailing,
.IfcCurtainWall, .IfcPlate, .IfcMember, .IfcCovering, .IfcRoof, .IfcFooting, .IfcMaterialLayer,
.IfcFurniture, .IfcTransportElement, .IfcBuildingElementProxy { stroke: #a8a8a8 !important; }
.cut.IfcWall, .cut.IfcSlab, .cut.IfcColumn, .cut.IfcMaterialLayer, .cut.IfcBeam, .cut.IfcMember,
.cut.IfcPlate, .cut.IfcCurtainWall { fill: #e4e4e4 !important; }
.IfcAnnotation.PredefinedType-GRID path { stroke: #707070 !important; }
"""


def ensure_grid(model):
    """The project grid on the ground floor, as the architect set it out (ARC-01)."""
    if model.by_type("IfcGrid"):
        return model.by_type("IfcGrid")[0]
    storey = next((s for s in model.by_type("IfcBuildingStorey") if s.Name == "Ground floor"), None) \
        or model.by_type("IfcSite")[0]                    # a site model has no storeys: the grid is on the site
    grid = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGrid", name="Grid A")
    ifcopenshell.api.geometry.edit_object_placement(model, product=grid)
    ifcopenshell.api.spatial.assign_container(model, products=[grid], relating_structure=storey)
    e = GRID_EXTENSION
    x_min, x_max = min(GRID_X.values()) - e, max(GRID_X.values()) + e
    y_min, y_max = min(GRID_Y.values()) - e, 6.0 * (len(GRID_Y) - 1) + e
    for tag, y in GRID_Y.items():
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="UAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x_min, y, 0.0]), p2=np.array([x_max, y, 0.0]),
                                                grid_axis=axis)
    for tag, x in GRID_X.items():
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="VAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x, y_min, 0.0]), p2=np.array([x, y_max, 0.0]),
                                                grid_axis=axis)
    return grid


# The site plan's: its own paving is slabs too, so only the buildings' walls and openings go grey.
SITE_UNDERLAY_CSS = """
/* Rheinhafen Quarter: the external works drawings (Chapter 77.2). The buildings, linked from the
   architect's model, in grey; the paving, kerbs and planting in black. */
.IfcWall, .IfcColumn, .IfcDoor, .IfcWindow, .IfcStair, .IfcStairFlight, .IfcRailing, .IfcCurtainWall,
.IfcPlate, .IfcMember, .IfcMaterialLayer { stroke: #a8a8a8 !important; }
.cut.IfcWall, .cut.IfcColumn, .cut.IfcMaterialLayer, .cut.IfcCurtainWall, .cut.IfcPlate { fill: #e4e4e4 !important; }
/* The paving's surfaces are meshes: the folds between their triangles are the falls, drawn fine. */
.projection.IfcSlab { stroke: #b8b8b8 !important; stroke-width: 0.1 !important; }
"""


def ensure_contexts(model):
    """The annotation contexts Bonsai's drawings use, as a new Bonsai project has them."""
    import ifcopenshell.api.context
    import ifcopenshell.util.representation as R
    for kind, view in (("Model", "MODEL_VIEW"), ("Model", "SECTION_VIEW"), ("Model", "ELEVATION_VIEW"),
                       ("Model", "PLAN_VIEW"), ("Plan", "PLAN_VIEW"), ("Plan", "REFLECTED_PLAN_VIEW")):
        if R.get_context(model, kind, "Annotation", view) is None:
            parent = R.get_context(model, kind)
            ifcopenshell.api.context.add_context(model, context_type=kind, context_identifier="Annotation",
                                                 target_view=view, parent=parent)


def write_stylesheet(folder, name, underlay=UNDERLAY_CSS):
    """Bonsai's stylesheet as the office uses it (ARC's kmu.css), with the underlay rules after it."""
    base = (PROJECT / "harbour" / "drawings" / "assets" / "kmu.css").read_text(encoding="utf-8")
    path = folder / "drawings" / "assets" / f"{name}.css"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(base + (underlay or ""), encoding="utf-8")
    return f"drawings/assets/{name}.css"


def write_titleblock(folder, name, office, project="RHEINHAFEN QUARTER"):
    """The office title block, with the consultant's name and register sheet in place of the architect's."""
    svg = (PROJECT / "harbour" / "layouts" / "titleblocks" / "KMU-A1.svg").read_text(encoding="utf-8")
    svg = svg.replace("RHEINHAFEN QUARTER", project.upper())
    svg = svg.replace("KMU ARCHITEKTEN", office.upper()).replace("KMU Architekten: A1", f"{office}: A1")
    svg = svg.replace("THE REVISION REGISTER IS ON SHEET A-000.", "THE REVISION REGISTER IS ISSUED WITH THE SET.")
    path = folder / "layouts" / "titleblocks" / f"{name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


VIEW_TITLE_WIDTH = 140.0   # Bonsai's own view title is 50 mm wide, and cuts a longer drawing name off (Chapter 105.2)
VIEW_TITLE = """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<!-- The book's view title (Chapter 105.2): Bonsai's three fields on a title {w:g} mm wide,
     as the sets' longest drawing names need. -->
<svg xmlns="http://www.w3.org/2000/svg" version="1.1" viewBox="0 0 {w:g} 10" width="{w:g}mm" height="10mm">
  <circle cx="5" cy="5" r="4.85" style="fill:none;stroke:#000000;stroke-width:0.3"/>
  <path d="M 9.85,5 H {line:g}" style="fill:none;stroke:#000000;stroke-width:0.26"/>
  <text x="5" y="6.46" style="font-size:4.96px;font-family:'OpenGost Type B TT';text-anchor:middle">{{{{Identification}}}}</text>
  <text x="11.3" y="3.54" style="font-size:3.54px;font-family:'OpenGost Type B TT'">{{{{Name}}}}</text>
  <text x="11.46" y="8.41" style="font-size:3.54px;font-family:'OpenGost Type B TT'">{{{{Scale}}}}</text>
</svg>
"""


def write_view_title(folder):
    """The set's view title, in layouts/assets, where Bonsai looks for it before its own."""
    assets = pathlib.Path(folder) / "layouts" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "view-title.svg").write_text(VIEW_TITLE.format(w=VIEW_TITLE_WIDTH, line=VIEW_TITLE_WIDTH - 2), encoding="utf-8")


# ISO 5455's scales: the only ones a view may be drawn at.
SCALES = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000)
FIT_MARGIN = 10.0    # mm kept clear inside the border and round the title block
FIT_GAP = 20.0       # mm between two views on one sheet
FIT_TITLE = 13.0     # the view title under each view, 3 mm gap and 10 mm high
# Where views can go on the A1 title blocks of the Rheinhafen Quarter's firms, in mm from the top
# left: the border is 20-831 x 10-584 and the title block fills its bottom right corner from
# (651, 510). Above the title block is the full width; to its left is the full height.
FIT_AREAS = ((20 + FIT_MARGIN, 10 + FIT_MARGIN, 831 - FIT_MARGIN, 510 - FIT_MARGIN),
             (20 + FIT_MARGIN, 10 + FIT_MARGIN, 651 - FIT_MARGIN, 584 - FIT_MARGIN))


def _paper(camera, denominator):
    block = camera.Representation.Representations[0].Items[0].TreeRootExpression
    return 1000.0 * block.XLength / denominator, 1000.0 * block.YLength / denominator


def fit_views(model, cameras, stacked=False, columns=None):
    """Lay out one sheet's views: each at the largest ISO 5455 scale at which they all fit inside the
    border, clear of the title block, and the views centred in that space. The views go in rows of
    `columns` (all in one row by default; one per row if `stacked`), each column as wide as its widest
    view. Every view goes up or down the same number of steps of the series, so views drawn at one
    scale stay at one scale. Sets each camera's scale and returns [(camera, x, y)], the top left of each
    view in mm, or None if nothing fits."""
    columns = 1 if stacked else (columns or len(cameras))
    current = [int(float(ifcopenshell.util.element.get_pset(c, "EPset_Drawing", "Scale").split("/")[1])) for c in cameras]
    best = None
    for steps in range(-4, 5):
        indices = [SCALES.index(d) - steps for d in current]
        if not all(0 <= i < len(SCALES) for i in indices):
            continue
        denominators = [SCALES[i] for i in indices]
        sizes = [_paper(c, d) for c, d in zip(cameras, denominators)]
        rows = [sizes[k:k + columns] for k in range(0, len(sizes), columns)]
        widths = [max(row[c][0] for row in rows if c < len(row)) for c in range(columns)]
        heights = [max(h for _, h in row) + FIT_TITLE for row in rows]
        width = sum(widths) + FIT_GAP * (columns - 1)
        height = sum(heights) + FIT_GAP * (len(rows) - 1)
        area = next((a for a in FIT_AREAS if width <= a[2] - a[0] and height <= a[3] - a[1]), None)
        if area and (best is None or steps > best[0]):
            best = (steps, denominators, sizes, widths, heights, area, width, height)
    if best is None:
        return None
    _, denominators, sizes, widths, heights, area, width, height = best
    left = area[0] + (area[2] - area[0] - width) / 2
    top = area[1] + (area[3] - area[1] - height) / 2
    placed = []
    for n, (camera, denominator, (w, h)) in enumerate(zip(cameras, denominators, sizes)):
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
        if pset["Scale"] != f"1/{denominator}":
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={
                "Scale": f"1/{denominator}", "HumanScale": f"1:{denominator}"})
        row, column = divmod(n, columns)
        # Each view centred in its cell: its column's width and its row's height, less the view title.
        x = left + sum(widths[:column]) + FIT_GAP * column + (widths[column] - w) / 2
        y = top + sum(heights[:row]) + FIT_GAP * row + (heights[row] - FIT_TITLE - h) / 2
        placed.append((camera, round(x, 1), round(y, 1)))
    return placed


def write_layout(folder, sheet, titleblock, reference, camera, x, y):
    """The sheet's layout, as Bonsai writes it: the title block and the drawing, placed in mm."""
    block = camera.Representation.Representations[0].Items[0].TreeRootExpression
    denominator = float(ifcopenshell.util.element.get_pset(camera, "EPset_Drawing", "Scale").split("/")[1])
    dw, dh = 1000.0 * block.XLength / denominator, 1000.0 * block.YLength / denominator
    w, h = PAPER
    svg = (HEADER.format(w=w, h=h)
           + f'    <g data-type="titleblock" ns1:insensitive="true">\n'
           f'        <image xlink:href="titleblocks/{titleblock}.svg" x="0" y="0" width="{w:g}" height="{h:g}" />\n'
           f'    </g>\n'
           f'<g data-type="drawing" data-id="{reference.id()}" data-drawing="{camera.GlobalId}">'
           f'<image data-type="foreground" xlink:href="../drawings/{camera.Name}.svg" x="{x:g}" y="{y:g}" '
           f'width="{dw:g}" height="{dh:g}" /><image data-type="view-title" xlink:href="assets/view-title.svg" '
           f'x="{x:g}" y="{y + dh + 3:g}" width="{VIEW_TITLE_WIDTH:g}" height="10.0" /></g></svg>\n')
    path = folder / "layouts" / f"{sheet.Identification} - {sheet.Name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def plan_views(model, prefix, storeys, building_b=()):
    """(drawing name, storey, centre, size, cut) for each storey of Building A asked for, and Building B's."""
    elevations = sorted((float(s.Elevation), s.Name) for s in model.by_type("IfcBuildingStorey")
                        if s.Name not in ("Market hall", "Gallery"))
    views = []
    for i, (elevation, name) in enumerate(elevations):
        if name not in storeys:
            continue
        above = elevations[i + 1][0] if i + 1 < len(elevations) else elevation + 3.4
        views.append((f"{prefix} {name.upper()} PLAN", name, A_CENTRE, A_SIZE, above - elevation - SOFFIT_GAP))
    for name, cut in building_b:
        views.append((f"{prefix} {name.upper()} PLAN", name, B_CENTRE, B_SIZE, cut))
    return views


def stable_guid(checkpoint, entity):
    """The GlobalId build_project.py's stable_guids will give a new, uniquely named entity, so the
    layout can name the drawing before the step ends."""
    import uuid
    seed = f"{common._seed_name(checkpoint)}/{entity.is_a()}/{entity.Name}/1"
    return ifcopenshell.guid.compress(uuid.uuid5(common._NAMESPACE, seed).hex)


def build_set(model, checkpoint, folder, letter, discipline, office, titleblock, views, issue, first=1, properties=None,
              underlay=UNDERLAY_CSS, grid=True, project="RHEINHAFEN QUARTER"):
    """Cameras, references, sheets and layouts for one consultant's set; returns the register's rows.
    A view is (drawing name, storey name or elevation, centre, size, cut), with an optional sixth
    item: the drawing's own settings, such as its scale."""
    folder = pathlib.Path(folder)
    ensure_contexts(model)
    if grid:
        ensure_grid(model)
    stylesheet = write_stylesheet(folder, titleblock.lower(), underlay)
    write_titleblock(folder, titleblock, office, project)
    write_view_title(folder)
    storeys = {s.Name: float(s.Elevation) for s in model.by_type("IfcBuildingStorey")}
    settings = {"Scale": "1/100", "HumanScale": "1:100", "CurrentShadingStyle": "Technical",
                "Exclude": "IfcSpace + IfcFurniture + IfcOpeningElement", "Stylesheet": stylesheet}
    settings.update(properties or {})
    rows = []
    revision, date, description = issue
    for number, (name, storey, (x, y), (w, h), cut, *own) in enumerate(views, start=first):
        elevation = storeys[storey] if isinstance(storey, str) else storey
        camera = drawings.add_drawing(model, name, "PLAN_VIEW", drawings.plan_matrix(x, y, elevation, cut=cut),
                                      w, h, cut + 0.5, {**settings, **(own[0] if own else {})})
        camera.GlobalId = stable_guid(checkpoint, camera)
        drawings.sync_references(model, camera)
        identification = f"{letter}-{100 + number:03d}"
        title = re.sub(r"^\S+ ", "", name)
        sheet = drawings.add_sheet(model, identification, title, titleblock)
        ifcopenshell.api.document.edit_information(model, information=sheet, attributes={
            "Revision": revision, "LastRevisionTime": f"{date}T00:00:00", "Description": f"{revision} {description}",
            "Purpose": "A1 For construction", "IntendedUse": "Construction stage"})
        reference = drawings.add_drawing_to_sheet(model, sheet, camera)
        (_, x, y), = fit_views(model, [camera])
        write_layout(folder, sheet, titleblock, reference, camera, x, y)
        rows.append({"Sheet": identification, "Title": title, "Discipline": discipline, "Revision": revision,
                     "Date": date, "Description": description})
    with open(folder / "drawings" / "register.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def finished_views(model):
    """Exclude removed elements in C01 views, including those in linked architecture.

    Keep the special filters of the three phase plans. The drawing cameras, tags
    and opening geometry stay in place. Only their visibility changes.
    """
    removed = "/Pset_.*Common/.Status=DEMOLISH"
    phases = {"B MARKET HALL EXISTING", "B MARKET HALL DEMOLITION", "B MARKET HALL NEW"}
    for camera in model.by_type("IfcAnnotation"):
        if camera.ObjectType != "DRAWING" or camera.Name in phases:
            continue
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
        filters = (pset.get("Exclude") or "").split(" + ")
        if removed not in filters:
            excludes = " + ".join(filter(None, [*filters, removed]))
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"Exclude": excludes})
