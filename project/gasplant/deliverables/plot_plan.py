"""Chapter 105: the plot plan, drawn from the federated models' footprints.

    python plot_plan.py MBR-EQP.ifc MBR-STR.ifc MBR-CIV.ifc MBR-plot-plan.svg

A plot plan is the plant seen from above: the fence, roads, buildings, the pipe rack and every
item of equipment, tagged, with the spacing the layout was checked against (Chapter 103). It's
drawn here from the models themselves, so it can't disagree with them: move a vessel in the
build, rebuild, and the plan follows. 1:400 on A3 landscape, plant north up.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import shapely
import shapely.ops

import ifcopenshell
import ifcopenshell.util.element as E

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "build"))
import definitions as D  # noqa: E402
from footprints import footprints  # noqa: E402

equipment, steel, civil = (ifcopenshell.open(p) for p in sys.argv[1:4])
OUT = sys.argv[4]
ISSUE = sys.argv[5] if len(sys.argv) > 5 else None   # e.g. "C01 2027-01-15 Construction issue"

MM_PER_M = 2.5                       # 1:400
SHEET = (420.0, 297.0)               # A3 landscape, mm
ORIGIN = (22.0, 222.0)               # where plant (0, 0) lands on the sheet, mm
AREA_COLOURS = {"Inlet": "#d98c3f", "Compression": "#c46a2b", "Dehydration": "#b8863b", "Metering and export": "#9c6b30",
                "Liquids": "#d9a35f", "Relief": "#a34a28", "Utilities": "#8c8c8c"}


def xy(x, y):
    return ORIGIN[0] + x * MM_PER_M, ORIGIN[1] - y * MM_PER_M


def polygon(shape, style):
    shapes = getattr(shape, "geoms", [shape])
    out = []
    for s in shapes:
        pts = " ".join(f"{a:.2f},{b:.2f}" for a, b in (xy(*p) for p in s.exterior.coords))
        out.append(f'<polygon points="{pts}" {style}/>')
    return "\n".join(out)


svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET[0]}mm" height="{SHEET[1]}mm" '
       f'viewBox="0 0 {SHEET[0]} {SHEET[1]}" font-family="Helvetica, Arial, sans-serif">',
       f'<rect width="{SHEET[0]}" height="{SHEET[1]}" fill="#ffffff"/>',
       '<style>text { font-size: 2.6px; } text.tag { font-weight: bold; } text.h { font-weight: bold; fill: #ffffff; '
       'stroke: #ffffff; stroke-width: 0.8px; } text.note { fill: #555555; }</style>']

# Civil: pad, roads, buildings, fence, in that order so the fence draws on top.
civ = footprints(civil)
order = {"IfcSlab": 0, "IfcPavement": 1, "IfcFooting": 2, "IfcWall": 3, "IfcColumn": 3, "IfcRailing": 4}
for e, (shape, low, high) in sorted(civ.items(), key=lambda item: order.get(item[0].is_a(), 5)):
    kind = E.get_predefined_type(e)
    if e.is_a("IfcSlab") and kind == "PAVING":
        svg.append(polygon(shape, 'fill="#f2f0ea" stroke="none"'))
    elif e.is_a("IfcPavement"):
        svg.append(polygon(shape, 'fill="#dcdad3" stroke="none"'))
    elif e.is_a("IfcSlab") and kind == "ROOF" and "shelter" in e.Name.lower():
        svg.append(polygon(shape, 'fill="none" stroke="#777777" stroke-width="0.25" stroke-dasharray="1.5 1"'))
    elif e.is_a("IfcWall") or (e.is_a("IfcSlab") and kind == "ROOF"):
        svg.append(polygon(shape, 'fill="#bdbab2" stroke="#555555" stroke-width="0.25"'))
    elif e.is_a("IfcRailing"):
        svg.append(polygon(shape, 'fill="#333333" stroke="none"'))

# Steel: the rack's outline and the platforms, as outlines.
rack = shapely.box(D.RACK_X[0], D.RACK_Y[0], D.RACK_X[1], D.RACK_Y[1])
svg.append(polygon(rack, 'fill="none" stroke="#555555" stroke-width="0.35"'))
for i in range(int((D.RACK_X[1] - D.RACK_X[0]) / D.RACK_BAY) + 1):
    x = D.RACK_X[0] + i * D.RACK_BAY
    (a, b), (c, d) = xy(x, D.RACK_Y[0]), xy(x, D.RACK_Y[1])
    svg.append(f'<line x1="{a:.2f}" y1="{b:.2f}" x2="{c:.2f}" y2="{d:.2f}" stroke="#555555" stroke-width="0.25"/>')
for tag, (level, (x0, y0, x1, y1)) in D.PLATFORMS.items():
    svg.append(polygon(shapely.box(x0, y0, x1, y1), 'fill="none" stroke="#555555" stroke-width="0.2" '
                       'stroke-dasharray="0.8 0.5"'))
tx, ty = xy(D.RACK_X[0] + 37.5, (D.RACK_Y[0] + D.RACK_Y[1]) / 2)
svg.append(f'<text x="{tx:.2f}" y="{ty + 1:.2f}" class="note">PIPE RACK, TOS +5.000 / +7.000, 11 BAYS × 6 m</text>')

# Equipment, coloured by area, tagged at its centre (or beside it when it's small).
eqp = footprints(equipment)
tags = {}
for e, (shape, low, high) in eqp.items():
    area = E.get_container(e).Name
    if e.is_a("IfcElementAssembly"):
        continue
    style = f'fill="{AREA_COLOURS.get(area, "#999999")}" fill-opacity="{0.35 if low < -0.5 else 0.85}" ' \
            f'stroke="#3a2a1a" stroke-width="0.2"' + (' stroke-dasharray="1 0.6"' if low < -0.5 else "")
    svg.append(polygon(shape, style))
    if e.Tag:
        tags.setdefault(e.Tag, []).append(shape)
for tag, shapes in sorted(tags.items()):
    shape = shapely.union_all(shapes)
    c = shape.centroid
    x0, y0, x1, y1 = shape.bounds
    small = (x1 - x0) < 3.0 or (y1 - y0) < 1.5
    px, py = xy(c.x, c.y)
    if small:
        px, py = xy(x1 + 0.6, c.y)
        svg.append(f'<text x="{px:.2f}" y="{py + 0.9:.2f}" class="tag">{tag}</text>')
    else:
        svg.append(f'<text x="{px:.2f}" y="{py + 0.9:.2f}" class="tag" text-anchor="middle">{tag}</text>')

# The spacing the layout was checked against: 90 m from the control room to the flare.
room = shapely.union_all([s for e, (s, _, _) in civ.items() if E.get_container(e).Name == "Ground floor"])
flare = shapely.union_all(tags["FL-701"])
a, b = shapely.ops.nearest_points(room, flare)
(ax, ay), (bx, by) = xy(a.x, a.y), xy(b.x, b.y)
svg.append(f'<line x1="{ax:.2f}" y1="{ay:.2f}" x2="{bx:.2f}" y2="{by:.2f}" stroke="#2b59c3" stroke-width="0.3" '
           'stroke-dasharray="2 1"/>')
mx, my = (ax + bx) / 2, (ay + by) / 2
svg.append(f'<text x="{mx:.2f}" y="{my - 1.5:.2f}" fill="#2b59c3" text-anchor="middle">{room.distance(flare):.1f} m '
           f'(minimum 90 m)</text>')
cx, cy = xy(11, 6.5)
svg.append(f'<text x="{cx:.2f}" y="{cy + 0.9:.2f}" class="tag" text-anchor="middle">CONTROL ROOM</text>')
gx, gy = xy(27, -3)
svg.append(f'<text x="{gx:.2f}" y="{gy:.2f}" class="note" text-anchor="middle">GATE, ACCESS ROAD</text>')

# North arrow, scale bar, title block.
nx, ny = 395.0, 30.0
svg.append(f'<polygon points="{nx},{ny - 10} {nx - 3},{ny} {nx},{ny - 2.5} {nx + 3},{ny}" fill="#1a1a1a"/>')
svg.append(f'<text x="{nx}" y="{ny - 12}" text-anchor="middle" style="font-size:4px;font-weight:bold">N</text>')
svg.append(f'<text x="{nx}" y="{ny + 5}" text-anchor="middle" class="note">PLANT NORTH = TRUE NORTH</text>')
sx, sy = 22.0, 262.0
for i in range(5):
    a, b = sx + i * 10 * MM_PER_M, sx + (i + 1) * 10 * MM_PER_M
    svg.append(f'<rect x="{a}" y="{sy}" width="{b - a}" height="1.5" fill="{"#1a1a1a" if i % 2 == 0 else "#ffffff"}" '
               'stroke="#1a1a1a" stroke-width="0.2"/>')
    svg.append(f'<text x="{a}" y="{sy + 5}" text-anchor="middle">{i * 10}</text>')
svg.append(f'<text x="{sx + 50 * MM_PER_M}" y="{sy + 5}" text-anchor="middle">50 m</text>')
svg.append(f'<text x="{sx}" y="{sy - 2}" class="note">SCALE 1:400 AT A3</text>')
tb = (290.0, 250.0, 410.0, 287.0)
svg.append(f'<rect x="{tb[0]}" y="{tb[1]}" width="{tb[2] - tb[0]}" height="{tb[3] - tb[1]}" fill="none" '
           'stroke="#1a1a1a" stroke-width="0.4"/>')
rows = [("MOORBRÜCK GAS PLANT", True), ("PLOT PLAN", True), ("MBR-PIP-DR-0001, drawn from " + ", ".join(pathlib.Path(p).stem for p in sys.argv[1:4]), False),
        ("Plant coordinates in m from the south-west fence corner;", False),
        ("origin 370 000 E, 5 840 000 N (EPSG:25832), ±0.00 = 18.20 m NHN", False),
        ("Fictional plant for a book. Not for construction.", False)]
if ISSUE:
    revision, date, description = ISSUE.split(" ", 2)
    rows.insert(2, (f"Revision {revision}, {date}: {description.lower()}", True))
for i, (text, bold) in enumerate(rows):
    weight = ' font-weight="bold"' if bold else ""
    svg.append(f'<text x="{tb[0] + 3}" y="{tb[1] + 6 + i * 5.2:.1f}"{weight}>{text}</text>')
ly = 50.0
svg.append(f'<text x="375" y="{ly}" font-weight="bold">AREAS</text>')
for i, (area, colour) in enumerate(AREA_COLOURS.items()):
    y = ly + 4 + i * 4.5
    svg.append(f'<rect x="375" y="{y - 2.5}" width="4" height="3" fill="{colour}" fill-opacity="0.85" stroke="#3a2a1a" '
               'stroke-width="0.2"/>')
    svg.append(f'<text x="381" y="{y}">{area}</text>')
svg.append(f'<text x="375" y="{ly + 40}" class="note">Dashed: buried (V-801),</text>')
svg.append(f'<text x="375" y="{ly + 43.5}" class="note">platforms, shelter roof</text>')
svg.append("</svg>")
# Each tag's white halo is a copy drawn under it, for renderers without paint-order (CairoSVG).
svg = [line.replace('class="tag"', 'class="h"') + "\n" + line if 'class="tag"' in line else line for line in svg]
pathlib.Path(OUT).write_text("\n".join(svg), encoding="utf-8")
print(f"{OUT}: {len(tags)} tags")
