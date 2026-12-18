"""Sheet layouts as Bonsai writes them: an SVG per sheet in layouts/, holding the title block and
one image per drawing or schedule, placed in millimetres on the paper (Chapters 62-63).

Licence: GPL-3.0-or-later.
"""
import pathlib

import ifcopenshell.util.element

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEW_TITLE_WIDTH = 140.0   # the book's view title, wider than Bonsai's 50 mm (drawing_sets.VIEW_TITLE)
PAPER = {"A1": (841.0, 594.0), "A2": (594.0, 420.0), "A3": (420.0, 297.0)}
HEADER = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:ns1="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" '
          'xmlns:xlink="http://www.w3.org/1999/xlink" id="root" version="1.1" width="{w}mm" height="{h}mm" '
          'viewBox="0 0 {w} {h}">\n')


def paper_size(drawing):
    """A drawing's size on paper in mm: its camera's width and height at its scale."""
    block = drawing.Representation.Representations[0].Items[0].TreeRootExpression
    scale = ifcopenshell.util.element.get_pset(drawing, "EPset_Drawing", "Scale")
    denominator = float(scale.split("/")[1])
    return 1000.0 * block.XLength / denominator, 1000.0 * block.YLength / denominator


def write(sheet, titleblock, paper, items):
    """items: ("DRAWING", reference, camera, x, y) or ("SCHEDULE", reference, schedule, x, y, width, height),
    the reference being the sheet's document reference that places it; x, y the top left in mm."""
    w, h = PAPER[paper]
    parts = [HEADER.format(w=w, h=h),
             f'    <g data-type="titleblock" ns1:insensitive="true">\n'
             f'        <image xlink:href="titleblocks/{titleblock}.svg" x="0" y="0" width="{w:g}" height="{h:g}" />\n'
             f'    </g>\n']
    for kind, reference, element, x, y, *size in items:
        if kind == "DRAWING":
            dw, dh = paper_size(element)
            parts.append(f'<g data-type="drawing" data-id="{reference.id()}" data-drawing="{element.GlobalId}">'
                         f'<image data-type="foreground" xlink:href="../drawings/{element.Name}.svg" x="{x:g}" y="{y:g}" '
                         f'width="{dw:g}" height="{dh:g}" /><image data-type="view-title" xlink:href="assets/view-title.svg" '
                         f'x="{x:g}" y="{y + dh + 3:g}" width="{VIEW_TITLE_WIDTH:g}" height="10.0" /></g>')
        else:
            dw, dh = size
            parts.append(f'<g data-id="{reference.id()}" data-type="schedule" data-document="{element.id()}">'
                         f'<image data-type="content" xlink:href="../schedules/{element.Name}.svg" x="{x:g}" y="{y:g}" '
                         f'width="{dw:g}" height="{dh:g}" /><image data-type="view-title" xlink:href="assets/view-title.svg" '
                         f'x="{x:g}" y="{y + dh + 3:g}" width="{VIEW_TITLE_WIDTH:g}" height="10.0" /></g>')
    parts.append("</svg>\n")
    import sys
    sys.path.insert(0, str(ROOT.parent / "build"))
    import drawing_sets
    drawing_sets.write_view_title(ROOT)
    path = ROOT / "layouts" / f"{sheet.Identification} - {sheet.Name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(parts), encoding="utf-8")
