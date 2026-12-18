"""MBR-PIP-C01-layouts: the piping layout drawings of the construction issue (Chapter 105).

Plans of the plant looking down from above everything, so the whole plant is in projection: the
overall piping plan at 1:200, and six piping layouts at 1:100, one per part of the plot, three across
and two down. They're cameras and sheets in the piping model, like the Rheinhafen Quarter's services
sets (Chapter 77.2), on the piping designer's A1 title block at C01. Bonsai draws them with the
equipment, steel and civil models linked: the piping in black, the equipment in a mid grey, the steel
and civil works in a light one.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import numpy as np

import drawing_sets as DS
import drawings
import definitions as D
import routing as RT

CHECKPOINT = "MBR-PIP-C01-layouts"
OFFSET = 0.052      # annotations sit just in front of the camera's cut plane
ISSUE = ("C01", "2027-01-15", "Construction issue")
OFFICE = "Emsland Anlagenplanung"
CUT = 14.0          # above the flare header's highest branches and the contactor; the flare stack is cut
LAYOUT_CSS = """
/* Moorbrück gas plant: piping layouts (Chapter 105). Piping in black; equipment mid grey; steel and
   civil works, linked, light grey. */
.IfcTank, .IfcCompressor, .IfcHeatExchanger, .IfcPump, .IfcFlowMeter, .IfcBurner, .IfcElementAssembly,
.IfcBuildingElementProxy, .IfcColumn.cut { stroke: #6a6a6a !important; }
.IfcBeam, .IfcMember, .IfcSlab, .IfcRailing, .IfcStairFlight, .IfcWall, .IfcFooting, .IfcCourse,
.IfcPavement, .IfcRoof, .IfcGeographicElement, .IfcEarthworksFill, .IfcFence, .IfcColumn,
.IfcBuildingElementPart, .IfcPlate { stroke: #b4b4b4 !important; }
.cut.IfcSlab, .cut.IfcColumn, .cut.IfcWall { fill: #ececec !important; }
"""
PLOT = (0.0, 0.0, 110.0, 70.0)
COLUMNS = (0.0, 37.0, 74.0, 111.0)
ROWS = (0.0, 35.0, 70.0)
NAMES = {(0, 0): "SOUTH-WEST - CONTROL ROOM, INLET SEPARATOR", (1, 0): "SOUTH - COMPRESSION",
         (2, 0): "SOUTH-EAST - METERING, LIQUIDS", (0, 1): "NORTH-WEST - INLET", (1, 1): "NORTH - AFTERCOOLERS, DEHYDRATION",
         (2, 1): "NORTH-EAST - EXPORT, RELIEF"}


def build(model):
    D.construction_issue()
    x0, y0, x1, y1 = PLOT
    views = [("PL OVERALL PIPING PLAN", 0.0, ((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0 + 4, y1 - y0 + 4), CUT,
              {"Scale": "1/200", "HumanScale": "1:200"})]
    for row in (1, 0):   # north first, as a key plan reads
        for col in range(3):
            a, b, c, d = COLUMNS[col], ROWS[row], COLUMNS[col + 1], ROWS[row + 1]
            views.append((f"PL PIPING LAYOUT {NAMES[(col, row)]}", 0.0, ((a + c) / 2, (b + d) / 2), (c - a + 2, d - b + 2),
                          CUT))
    DS.build_set(model, CHECKPOINT, HERE.parent, "PL", "Piping", OFFICE, "EAP-A1", views, ISSUE,
                 properties={"Exclude": "IfcSpace + IfcOpeningElement + IfcDistributionPort"},
                 underlay=LAYOUT_CSS, grid=False, project="Moorbrück gas plant")
    LOG.clear()
    label(model)
    import collections
    import csv
    with open(HERE.parent / "layouts" / f"line-labels-{CHECKPOINT}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Layout", "Line", "Result", "Reason"])
        writer.writeheader()
        writer.writerows(LOG)
    results = collections.Counter(row["Result"] for row in LOG)
    print(f"  line numbers: {len(LOG)} eligible, {results['clear of pipes']} clear of pipes, "
          f"{results['on a pipe: no clear place']} on a pipe, {results['omitted']} omitted; "
          f"{len({row['Line'] for row in LOG if row['Result'] != 'omitted'})} lines numbered somewhere")
    for row in LOG:
        if row["Result"] != "clear of pipes":
            print(f"    {row['Layout']}: {row['Line']}, {row['Result']}")
    return model


def _at(x, y, z, along_y=False):
    m = np.eye(4)
    if along_y:   # reading up the sheet, along a line that runs north–south
        m[:3, 0], m[:3, 1] = (0, 1, 0), (-1, 0, 0)
    m[:3, 3] = (x, y, z)
    return m


CHAR, HEIGHT = 0.22, 0.40        # a label's character width and height on a 1:100 plan, in metres, as Bonsai draws them
LARGE = 1.4                      # equipment tags are in the large text class


def _overlaps(box, boxes):
    return any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in boxes)


def _candidates(mine, length, placed, others):
    """A label's places beside the line's runs: longest run first, middle first, next to the pipe then a
    line further out, clear of the boxes."""
    for _, k, lo, hi, other, half, _ in mine:
        for step in (0, 1):
            for t in (0.5, 0.35, 0.65, 0.2, 0.8, 0.1, 0.9):
                mid = lo + (hi - lo) * t
                if mid - length / 2 < lo - 1.0 or mid + length / 2 > hi + 1.0:
                    continue
                for side in (1, -1):
                    c = other + side * (half + 0.15 + HEIGHT / 2 + step * HEIGHT)
                    box = ((mid - length / 2, c - HEIGHT / 2, mid + length / 2, c + HEIGHT / 2) if k == 0 else
                           (c - HEIGHT / 2, mid - length / 2, c + HEIGHT / 2, mid + length / 2))
                    if not _overlaps(box, placed) and not _overlaps(box, others):
                        yield k, mid, c, box


LOG = []   # one row per eligible line and layout: written to layouts/line-labels.csv


def label(model):
    """Every item of equipment tagged on every plan it's on; every line's number on each layout, beside
    one of its horizontal runs there, the longest where the label is clear of the other labels and of
    the other lines' pipes, or nowhere."""
    plan = drawings.context(model, "Plan", "PLAN_VIEW")
    routes = RT.route_all()
    for camera in (a for a in model.by_type("IfcAnnotation") if a.ObjectType == "DRAWING"):
        m = drawings._matrix(camera)
        block = camera.Representation.Representations[0].Items[0].TreeRootExpression
        cx, cy, z = float(m[0][3]), float(m[1][3]), float(m[2][3]) - OFFSET
        x0, x1 = cx - block.XLength / 2 + 1, cx + block.XLength / 2 - 1
        y0, y1 = cy - block.YLength / 2 + 1, cy + block.YLength / 2 - 1
        inside = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
        overall = "OVERALL" in camera.Name
        placed = []
        for e in D.EQUIPMENT:
            if inside(*e.at[:2]):
                drawings.add_annotation(model, camera, "TEXT", _at(e.at[0], e.at[1], z), plan,
                                        [drawings.text_literal(model, e.tag)], properties={"Classes": "large"})
                w, h = len(e.tag) * CHAR * LARGE * (2 if overall else 1), HEIGHT * LARGE * (2 if overall else 1)
                placed.append((e.at[0] - w / 2, e.at[1] - h / 2, e.at[0] + w / 2, e.at[1] + h / 2))
        if overall:
            continue
        # Every line's horizontal runs on this layout, as footprints a label mustn't sit on.
        runs = []
        for r in routes:
            for p, q in zip(r.points, r.points[1:]):
                if abs(p[2] - q[2]) > 1e-6 or p[2] < -0.1:
                    continue
                k = 0 if abs(q[0] - p[0]) > 1e-6 else 1
                lo, hi = sorted((p[k], q[k]))
                lo, hi = max(lo, (x0, y0)[k]), min(hi, (x1, y1)[k])
                other = p[1 - k]
                if hi - lo < 2.0 or not (y0, x0)[k] <= other <= (y1, x1)[k]:
                    continue
                half = RT.od(r.line.dn) / 2
                box = (lo, other - half, hi, other + half) if k == 0 else (other - half, lo, other + half, hi)
                runs.append((r, k, lo, hi, other, half, box))
        for r in sorted(routes, key=lambda r: -RT.od(r.line.dn)):          # the big lines choose first
            mine = sorted((x for x in runs if x[0] is r), key=lambda x: -(x[3] - x[2]))
            if not mine:
                continue                      # no run of 2 m or more above grade here: not eligible
            others = [x[6] for x in runs if x[0] is not r]
            length = len(r.line.number) * CHAR
            found = None
            for strict in (True, False):      # clear of the pipes if it can be; clear of the labels always
                found = next(_candidates(mine, length, placed, others if strict else []), None)
                if found:
                    break
            LOG.append({"Layout": camera.Name, "Line": r.line.number,
                        "Result": ("clear of pipes" if strict else "on a pipe: no clear place") if found else "omitted",
                        "Reason": "" if found else "no place on its runs clear of the other labels"})
            if not found:
                continue
            k, mid, c, box = found
            placed.append(box)
            x, y = (mid, c) if k == 0 else (c, mid)
            drawings.add_annotation(model, camera, "TEXT", _at(x, y, z, along_y=(k == 1)), plan,
                                    [drawings.text_literal(model, r.line.number)])
