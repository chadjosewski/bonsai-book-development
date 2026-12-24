"""All the construction drawing sets in one PDF for printing on US Letter (8.5 x 11 in), portrait.

    python scripts/drawings/letter_package.py OUT.pdf [VERSION]

Reads the set PDFs in docs/downloads/drawing-sets/, in the order of SETS. Each sheet is turned a
quarter turn anticlockwise (so you turn the page clockwise to read it, with the binding edge at the
sheet's top) and scaled to the largest size that fits inside 0.5 in margins, above a one-line
footer. The footer names the sheet and says it's reduced and not to scale: an A1 sheet printed
this way is about 30 % of full size, so its scale bars and stated scales no longer hold. A cover
lists the sets with their pages, and the PDF has a bookmark for every set and sheet.

Licence: GPL-3.0-or-later.
"""
import io
import pathlib
import sys

import pypdf
from pypdf import Transformation
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

V2 = pathlib.Path(__file__).resolve().parents[2]
FOLDER = V2 / "docs" / "downloads" / "drawing-sets"
SETS = [  # file, set title
    ("RHQ-A-construction-C01.pdf", "Rheinhafen Quarter – Architecture (KMU Architekten)"),
    ("RHQ-S-construction-C01.pdf", "Rheinhafen Quarter – Structure"),
    ("RHQ-M-construction-C01.pdf", "Rheinhafen Quarter – Mechanical (Haustechnik Süd)"),
    ("RHQ-P-construction-C01.pdf", "Rheinhafen Quarter – Plumbing (Haustechnik Süd)"),
    ("RHQ-E-construction-C01.pdf", "Rheinhafen Quarter – Electrical"),
    ("RHQ-L-construction-C01.pdf", "Rheinhafen Quarter – External works"),
    ("MBR-PL-construction-C01.pdf", "Moorbrück gas plant – Piping layouts (Emsland Anlagenplanung)"),
    ("MBR-ISO-construction-C01.pdf", "Moorbrück gas plant – Piping isometrics"),
]
W, H = letter                       # 612 x 792 pt
MARGIN = 36                         # 0.5 in
FOOTER = 18                         # pt kept for the footer line


def titles(reader):
    """Each page's sheet title, from the set's bookmarks; a page without its own is a continuation."""
    starts = {reader.get_destination_page_number(o): o["/Title"] for o in reader.outline if isinstance(o, dict)}
    names, last = [], ""
    for n in range(len(reader.pages)):
        if n in starts:
            last = starts[n]
            names.append(last)
        else:
            names.append(f"{last} (continued)" if last else f"Sheet {n + 1}")
    return names


def overlay(lines, size=7.5):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica", size)
    for x, y, text, align in lines:
        (c.drawRightString if align == "right" else c.drawString)(x, y, text)
    c.save()
    buffer.seek(0)
    return pypdf.PdfReader(buffer).pages[0]


def cover(version, contents, total):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    y = H - 1.4 * 72
    c.setFont("Helvetica-Bold", 20)
    c.drawString(72, y, "Construction drawings, issue C01")
    c.setFont("Helvetica", 12)
    y -= 26
    c.drawString(72, y, "Bonsai for Blender: In Practice" + (f", version {version}" if version else ""))
    y -= 18
    c.drawString(72, y, "The Rheinhafen Quarter and the Moorbrück gas plant")
    y -= 34
    c.setFont("Helvetica", 9.5)
    for line in ("Every sheet of the book's construction drawing sets, reduced to fit US Letter for printing.",
                 "Each sheet is turned a quarter turn: turn the page clockwise to read it.",
                 "REDUCED: NOT TO SCALE. A1 sheets print at about 30 % of full size, so scale bars and the",
                 "scales in view titles don't apply. Use the full-size set PDFs to measure."):
        c.drawString(72, y, line)
        y -= 14
    y -= 16
    c.setFont("Helvetica-Bold", 11)
    c.drawString(72, y, "Contents")
    c.drawRightString(W - 72, y, "Pages")
    y -= 18
    c.setFont("Helvetica", 10)
    for title, sheets, first, last in contents:
        c.drawString(72, y, title)
        c.drawRightString(W - 72, y, f"{first}–{last}" if last > first else f"{first}")
        y -= 13
        c.setFont("Helvetica", 8)
        c.setFillGray(0.35)
        c.drawString(84, y, f"{sheets} sheets")
        c.setFillGray(0)
        c.setFont("Helvetica", 10)
        y -= 16
    c.setFont("Helvetica", 8)
    c.drawString(72, 54, f"{total} pages including this cover.")
    c.save()
    buffer.seek(0)
    return pypdf.PdfReader(buffer).pages[0]


def main(out, version=""):
    sources = [(pypdf.PdfReader(FOLDER / name), title) for name, title in SETS if (FOLDER / name).exists()]
    total = 1 + sum(len(r.pages) for r, _ in sources)
    writer = pypdf.PdfWriter()
    contents, page_no, placed = [], 2, []
    for reader, title in sources:
        names = titles(reader)
        first = page_no
        for page, name in zip(reader.pages, names):
            w, h = float(page.mediabox.width), float(page.mediabox.height)
            # after a quarter turn anticlockwise the sheet is h wide and w tall
            box_w, box_h = W - 2 * MARGIN, H - 2 * MARGIN - FOOTER
            s = min(box_w / h, box_h / w)
            x0 = MARGIN + (box_w - s * h) / 2
            y0 = MARGIN + FOOTER + (box_h - s * w) / 2
            blank = writer.add_blank_page(W, H)
            blank.merge_transformed_page(page, Transformation().rotate(90).scale(s).translate(x0 + s * h, y0))
            mm = 25.4 / 72
            note = f"{name}  ·  reduced from {w * mm:.0f} × {h * mm:.0f} mm to {s:.0%}: NOT TO SCALE"
            blank.merge_page(overlay([(MARGIN, MARGIN, note, "left"),
                                      (W - MARGIN, MARGIN, f"{page_no} / {total}", "right")]))
            placed.append((title, name, page_no))
            page_no += 1
        contents.append((title, len(reader.pages), first, page_no - 1))
    writer.insert_page(cover(version, contents, total), 0)
    parent = None
    for title, name, number in placed:
        if parent is None or parent[0] != title:
            parent = (title, writer.add_outline_item(title, number - 1))
        if not name.endswith("(continued)"):
            writer.add_outline_item(name, number - 1, parent=parent[1])
    writer.add_metadata({"/Title": "Construction drawings C01, US Letter print package",
                         "/Author": "Chad Josewski"})
    with open(out, "wb") as f:
        writer.write(f)
    print(f"{total} pages to {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
