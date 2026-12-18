"""Print a set's sheets to one PDF, an A1 page per sheet, in sheet order (Chapter 77.2).

    python scripts/drawings/sheets_to_pdf.py SHEETS_FOLDER OUT.pdf

The sheets are the SVGs Bonsai's Create Sheets writes, with their drawings and title block inside
them, so each prints on its own. This does what Bonsai's SVG to PDF Command does with a program
such as Inkscape (Chapter 32), with CairoSVG instead, and binds the pages with pypdf.

Licence: GPL-3.0-or-later.
"""
import io
import pathlib
import sys

import cairosvg
import pypdf

folder, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
writer = pypdf.PdfWriter()
for sheet in sorted(folder.glob("*.svg")):
    page = io.BytesIO()
    cairosvg.svg2pdf(url=str(sheet), write_to=page)
    page.seek(0)
    writer.add_page(pypdf.PdfReader(page).pages[0])
    writer.add_outline_item(sheet.stem, len(writer.pages) - 1)
with open(out, "wb") as f:
    writer.write(f)
print(f"{len(writer.pages)} sheets to {out}")
