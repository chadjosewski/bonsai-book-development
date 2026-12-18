"""Chapter 106: Cycles against EEVEE on the same detail models, three close-ups and the numbers.

    python engines_figure.py <renders> <renders before the pockets were cut> 106-04-cycles-and-eevee.jpg

Reads details.py's renders, with and without --eevee: views 01, 04 and 05 from the current models,
and view 01 from DET-01 as it was when its brackets overlapped the slab. Prints how far each EEVEE
render is from the Cycles one, and sets a crop from each, Cycles on the left, EEVEE on the right.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

after, before, out_path = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
ROWS = [(before, "01-curtain-wall-at-the-slab", (430, 230, 830, 480), "brackets overlapping the slab"),
        (after, "01-curtain-wall-at-the-slab", (430, 230, 830, 480), "brackets in recesses cut from the slab"),
        (after, "05-brick-outside", (560, 80, 960, 330), "the rafter's pocket under the eaves")]

for folder, name in ((before, "01-curtain-wall-at-the-slab"), (after, "01-curtain-wall-at-the-slab"),
                     (after, "04-eaves-bearing-inside"), (after, "05-brick-outside")):
    cycles = np.asarray(Image.open(folder / f"{name}.png").convert("RGB")).astype(int)
    eevee = np.asarray(Image.open(folder / f"{name}-eevee.png").convert("RGB")).astype(int)
    worst = np.abs(cycles - eevee).max(2)
    print(f"{folder.name:<7}{name:<28} mean difference {np.abs(cycles - eevee).mean():4.1f} levels; "
          f"{(worst > 16).mean() * 100:4.1f} % of pixels by more than 16, {(worst > 48).mean() * 100:3.1f} % by more than 48")

try:
    font = ImageFont.truetype("DejaVuSans.ttf", 32)
except OSError:
    font = ImageFont.load_default(32)
W, H, GAP, HEAD = 950, 594, 30, 50   # two crops side by side, 1930 px: 300 dpi at the text width
sheet = Image.new("RGB", (2 * W + GAP, len(ROWS) * (H + HEAD + GAP)), "white")
text = ImageDraw.Draw(sheet)
for row, (folder, name, box, title) in enumerate(ROWS):
    top = row * (H + HEAD + GAP)
    for column, (suffix, engine) in enumerate((("", "Cycles"), ("-eevee", "EEVEE"))):
        image = Image.open(folder / f"{name}{suffix}.png").convert("RGB")
        k = image.width / 1600                      # the boxes are in a 1600 px render's pixels
        crop = image.crop(tuple(round(v * k) for v in box)).resize((W, H), Image.LANCZOS)
        sheet.paste(crop, (column * (W + GAP), top + HEAD))
        text.text((column * (W + GAP), top + 4), f"{engine}: {title}", font=font, fill=(31, 31, 31))
sheet.save(out_path, quality=90)
print("drew", out_path)
