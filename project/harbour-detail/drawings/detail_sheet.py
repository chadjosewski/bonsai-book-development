"""Chapter 108: a detail sheet from a detail model, cut by a vertical plane.

    python detail_sheet.py ../DET-02-roof-edge.ifc sheets.json DET-02-roof-edge.svg

Cuts every element of the model with a plane at x = constant (looking west, so the drawing's
left is south, outside), fills each cut with its material's colour and a hatch for its kind of
material, outlines it, and labels the elements its entry in sheets.json names with leaders, in the order
the reader meets them from outside in. A scale bar and a title block finish the sheet, on A3 landscape, at the
largest of 1:2, 1:5, 1:10 and 1:20 at which sheet.json's window fits.

The cut is exact: each element's triangles are intersected with the plane and the segments joined
into polygons, so what the sheet shows is what the model holds, to the millimetre.

Licence: GPL-3.0-or-later.
"""
import json
import pathlib
import sys

import numpy as np
import shapely
import shapely.geometry
import shapely.ops
from shapely.geometry import LineString

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E

MODEL, SHEET, OUT = sys.argv[1:4]
spec = json.load(open(SHEET, encoding="utf-8"))[pathlib.Path(MODEL).stem]   # the sheet for this model
model = ifcopenshell.open(MODEL)
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

X = spec["cut_x"]
WINDOW = shapely.box(*spec["window"])           # what to show: y0, z0, y1, z1 in metres
W, H = 420.0, 297.0
AREA = (260.0, 240.0)                           # the drawing's space on the sheet, mm
# The largest usual detail scale at which the window fits the drawing's space.
SCALE = next(s for s in (2, 5, 10, 20) if (spec["window"][2] - spec["window"][0]) * 1000 / s <= AREA[0]
             and (spec["window"][3] - spec["window"][1]) * 1000 / s <= AREA[1])
MM = 1000.0 / SCALE                             # sheet millimetres per metre
HATCH = {"concrete": "dots", "insulation": "wave", "brick": "diagonal", "steel": "solid", "aluminium": "solid",
         "timber": "grain", "membrane": "solid", "glass": "none", "gravel": "dots", "soil": "dots",
         "screed": "dots", "render": "none", "rubber": "solid", "plastic": "none"}


def cut(element):
    """The element's section by the plane x = X, as polygons in (y, z)."""
    shape = ifcopenshell.geom.create_shape(settings, element)
    v = np.array(shape.geometry.verts).reshape(-1, 3)
    segments = []
    for tri in np.array(shape.geometry.faces).reshape(-1, 3):
        p = v[tri]
        d = p[:, 0] - X
        if (d > 0).all() or (d < 0).all():
            continue
        points = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if d[i] == 0:
                points.append(p[i])
            if d[i] * d[j] < 0:
                t = d[i] / (d[i] - d[j])
                points.append(p[i] + t * (p[j] - p[i]))
        if len(points) >= 2:
            a, b = points[0], points[1]
            a, b = np.round(a, 6), np.round(b, 6)   # snap, so segments from neighbouring triangles meet
            if np.linalg.norm(a - b) > 1e-7:
                segments.append(LineString([(a[1], a[2]), (b[1], b[2])]))
    if not segments:
        return None
    rings = [shapely.geometry.Polygon(p.exterior) for p in shapely.ops.polygonize(shapely.ops.unary_union(segments))]
    if not rings:
        return None
    # Even-odd: a ring inside an odd number of others is a hole, such as a mullion's chamber.
    depth = [sum(other.contains(ring.representative_point()) for other in rings if other is not ring) for ring in rings]
    solid = shapely.union_all([r for r, k in zip(rings, depth) if k % 2 == 0])
    holes = [r for r, k in zip(rings, depth) if k % 2 == 1]
    return solid.difference(shapely.union_all(holes)) if holes else solid


def material_of(element):
    mats = E.get_materials(element)
    return (mats[0].Name, mats[0].Category or "") if mats else ("", "")


def colour_of(material_name):
    for mat in model.by_type("IfcMaterial"):
        if mat.Name != material_name:
            continue
        for rep in mat.HasRepresentation or []:
            for item in rep.Representations[0].Items:
                for style in item.Styles:
                    for s in style.Styles:
                        if s.is_a("IfcSurfaceStyleShading"):
                            c = s.SurfaceColour
                            return "#%02x%02x%02x" % tuple(int(255 * min(1, v * 1.15 + 0.08)) for v in (c.Red, c.Green, c.Blue))
    return "#dddddd"


cuts = []
for element in model.by_type("IfcElement"):
    section = cut(element)
    if section is not None:
        section = section.intersection(WINDOW)
    if section is not None and not section.is_empty and section.area > 1e-8:
        cuts.append((element, section))
y0, z0, y1, z1 = spec["window"]
draw_w, draw_h = (y1 - y0) * MM, (z1 - z0) * MM
ox = 30 + (AREA[0] - draw_w) / 2                # the drawing in the left two thirds of the sheet
oy = 15 + (AREA[1] - draw_h) / 2


def at(y, z):
    return ox + (y - y0) * MM, oy + (z1 - z) * MM


def path(shape):
    out = []
    for poly in getattr(shape, "geoms", [shape]):
        for ring in [poly.exterior, *poly.interiors]:
            out.append("M " + " L ".join(f"{at(y, z)[0]:.2f},{at(y, z)[1]:.2f}" for y, z in ring.coords) + " Z")
    return " ".join(out)


svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" '
       'font-family="Helvetica, Arial, sans-serif">', f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       '<defs>',
       '<pattern id="diagonal" width="2.5" height="2.5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
       '<line x1="0" y1="0" x2="0" y2="2.5" stroke="#5a2a1a" stroke-width="0.25"/></pattern>',
       '<pattern id="dots" width="2" height="2" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="0.25" '
       'fill="#444444"/></pattern>',
       '<pattern id="wave" width="4" height="2" patternUnits="userSpaceOnUse"><path d="M0,1 Q1,0 2,1 T4,1" '
       'fill="none" stroke="#7a6a30" stroke-width="0.2"/></pattern>',
       '<pattern id="grain" width="3" height="1.2" patternUnits="userSpaceOnUse"><line x1="0" y1="0.6" x2="3" '
       'y2="0.6" stroke="#6a4a20" stroke-width="0.2"/></pattern>',
       '</defs>', '<style>text { font-size: 2.8px; } .title { font-weight: bold; }</style>']

# Fill, hatch and outline each cut. Thin layers (membranes, sheet metal) draw as solid black.
labelled = {}
for element, section in cuts:
    name, category = material_of(element)
    hatch = HATCH.get(category, "none")
    thin = section.area / max(section.length, 1e-9) < 0.004   # about 8 mm thick or less
    fill = "#1a1a1a" if hatch == "solid" and thin else colour_of(name)
    d = path(section)
    svg.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="#111111" stroke-width="0.25"/>')
    if hatch not in ("none", "solid"):
        svg.append(f'<path d="{d}" fill="url(#{hatch})" fill-rule="evenodd" stroke="none"/>')
    labelled[element.Name] = section

# Labels: a leader from a point inside each named element to a column of text on the right.
tx = 320.0
# Top to bottom by where each label points, so the leaders don't cross.
names = sorted((n for n in spec["labels"] if n in labelled),
               key=lambda n: -labelled[n].representative_point().y)
for i, entry in enumerate(names):
    section = labelled[entry]
    p = section.representative_point()
    px, py = at(p.x, p.y)
    ty = 28 + i * (230 / max(len(names), 1))
    text = spec["labels"][entry]
    svg.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="0.6" fill="#c0392b"/>')
    svg.append(f'<polyline points="{px:.2f},{py:.2f} {tx - 6:.2f},{ty:.2f} {tx - 2:.2f},{ty:.2f}" fill="none" '
               'stroke="#c0392b" stroke-width="0.2"/>')
    for k, line in enumerate(text.split("\n")):
        svg.append(f'<text x="{tx}" y="{ty + 1 + k * 3.6:.2f}">{line}</text>')

# Scale bar: four steps, sized to the scale, and the title block.
step = {2: 0.02, 5: 0.05, 10: 0.1, 20: 0.2}[SCALE]
sx, sy = 30.0, 275.0
for i in range(4):
    a = sx + i * step * MM
    svg.append(f'<rect x="{a:.2f}" y="{sy}" width="{step * MM:.2f}" height="1.5" '
               f'fill="{"#1a1a1a" if i % 2 == 0 else "#ffffff"}" stroke="#1a1a1a" stroke-width="0.2"/>')
    svg.append(f'<text x="{a:.2f}" y="{sy - 1.5}" text-anchor="middle">{round(i * step * 1000)}</text>')
svg.append(f'<text x="{sx + 4 * step * MM:.2f}" y="{sy - 1.5}" text-anchor="middle">{round(4 * step * 1000)} mm</text>')
svg.append(f'<text x="{sx}" y="{sy + 6}">SCALE 1:{SCALE} AT A3. SECTION AT x = {X:.3f}, LOOKING WEST; '
           'OUTSIDE ON THE LEFT</text>')
tb = (300.0, 262.0, 412.0, 290.0)
svg.append(f'<rect x="{tb[0]}" y="{tb[1]}" width="{tb[2] - tb[0]}" height="{tb[3] - tb[1]}" fill="none" '
           'stroke="#1a1a1a" stroke-width="0.4"/>')
for k, (text, cls) in enumerate([("RHEINHAFEN QUARTER", "title"), (spec["title"], "title"),
                                 (f"{spec['number']}, drawn from {pathlib.Path(MODEL).name}", ""),
                                 ("Fictional project for a book. Not for construction.", "")]):
    svg.append(f'<text x="{tb[0] + 3}" y="{tb[1] + 6 + k * 6}" class="{cls}">{text}</text>')
svg.append("</svg>")
pathlib.Path(OUT).write_text("\n".join(svg), encoding="utf-8")
print(f"{OUT}: {len(cuts)} elements cut, {len(names)} labelled")
