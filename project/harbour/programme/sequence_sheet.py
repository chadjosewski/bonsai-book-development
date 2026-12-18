"""Chapter 78: set sequence_stills.py's four renders on one sheet, with their dates and a key.

    python sequence_sheet.py <renders folder> 78-03-sequence.jpg

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

folder, out = pathlib.Path(sys.argv[1]), sys.argv[2]
DATES = [("2027-05-03", "3 May 2027: the basement dug, the warehouse stripped"),
         ("2027-07-12", "12 July: Building A's ground floor up, B's new roof on"),
         ("2027-09-13", "13 September: the frame at Level 4, the envelope going on"),
         ("2027-11-15", "15 November: the shell complete, fit-out starting")]
KEY = [("Built", (158, 158, 158)), ("Being built", (242, 140, 51)), ("Existing", (199, 184, 158)),
       ("To be demolished", (217, 51, 51))]
try:
    font = ImageFont.truetype("DejaVuSans.ttf", 24)
except OSError:
    font = ImageFont.load_default(24)
W, H, GAP, HEAD = 950, 633, 20, 38   # 1920 px wide: 300 dpi at the PDF's text width
sheet = Image.new("RGB", (2 * W + GAP, 2 * (H + HEAD) + GAP + 80), "white")
draw = ImageDraw.Draw(sheet)
for i, (date, title) in enumerate(DATES):
    x, y = (i % 2) * (W + GAP), (i // 2) * (H + HEAD + GAP)
    still = Image.open(folder / f"sequence-{date}.png").convert("RGBA").resize((W, H), Image.LANCZOS)
    ground = Image.new("RGBA", (W, H), (246, 246, 244, 255))
    sheet.paste(Image.alpha_composite(ground, still).convert("RGB"), (x, y + HEAD))
    draw.text((x, y + 4), title, font=font, fill=(31, 31, 31))
x, y = 0, 2 * (H + HEAD + GAP) + 10
for name, colour in KEY:
    draw.rectangle((x, y + 4, x + 26, y + 30), fill=colour)
    draw.text((x + 36, y + 3), name, font=font, fill=(31, 31, 31))
    x += 60 + int(draw.textlength(name, font=font))
sheet.save(out, quality=88)
print("drew", out)
