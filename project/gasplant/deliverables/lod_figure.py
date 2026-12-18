"""Chapter 107: the figure for "Detail by size on screen".

    python lod_figure.py renders/02-compression-and-the-rack-detailed.png \
        renders/02-compression-and-the-rack-lod40.png 107-03-detail-by-size.jpg

Rings every pixel that changed by more than 16 levels in any channel, boxes the busiest
160 × 120 px, and sets that box from both renders side by side, enlarged.

Licence: GPL-3.0-or-later.
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

full_path, light_path, out_path = sys.argv[1:4]
full = np.asarray(Image.open(full_path).convert("RGB"))
light = np.asarray(Image.open(light_path).convert("RGB"))
changed = (np.abs(full.astype(int) - light.astype(int)).max(2) > 16).astype(np.uint8)
print(f"{changed.sum()} of {changed.size:,} pixels changed by more than 16 levels")

w, h = 160, 120
busy = cv2.boxFilter(changed.astype(np.float32), -1, (w, h), normalize=False)
y, x = np.unravel_index(np.argmax(busy), busy.shape)
near = changed[max(0, y - h):y + h, max(0, x - w):x + w]
ys, xs = np.where(near)
x0 = int(xs.mean()) + max(0, x - w) - w // 2
y0 = int(ys.mean()) + max(0, y - h) - h // 2

try:
    font = ImageFont.truetype("DejaVuSans.ttf", 22)
except OSError:
    font = ImageFont.load_default(22)
whole = Image.fromarray(light).copy()
draw = ImageDraw.Draw(whole)
for py, px in zip(*np.where(changed)):
    draw.ellipse((px - 6, py - 6, px + 6, py + 6), outline=(236, 70, 71), width=2)
draw.rectangle((x0, y0, x0 + w, y0 + h), outline=(37, 125, 224), width=3)
whole = whole.resize((800, 450), Image.LANCZOS)


def zoom(image):
    return Image.fromarray(np.ascontiguousarray(image[y0:y0 + h, x0:x0 + w])).resize((600, 450), Image.NEAREST)


sheet = Image.new("RGB", (2040, 490), "white")
text = ImageDraw.Draw(sheet)
for image, left, title in ((whole, 0, "Light below 40 px; changed pixels ringed"),
                           (zoom(full), 820, "Full detail, blue box (×3.75)"),
                           (zoom(light), 1440, "Light below 40 px (×3.75)")):
    sheet.paste(image, (left, 40))
    text.text((left, 6), title, font=font, fill=(31, 31, 31))
sheet.save(out_path, quality=90)
print("drew", out_path)
