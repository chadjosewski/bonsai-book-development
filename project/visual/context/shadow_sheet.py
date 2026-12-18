"""Chapter 82: lay the shadow study's nine renders out as one sheet, dates down, times across.

    python shadow_sheet.py renders/ shadow-study.json 82-04-shadow-study.jpg

Licence: GPL-3.0-or-later.
"""
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

renders, views, out = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3]
W, H, LEFT, TOP = 560, 392, 190, 46
dates = sorted({v["when"][:10] for v in views["views"]}, key=lambda d: d[5:])
times = sorted({v["when"][11:16] for v in views["views"]})
font = ImageFont.truetype("DejaVuSans.ttf", 22)
sheet = Image.new("RGB", (LEFT + W * len(times), TOP + H * len(dates)), "white")
draw = ImageDraw.Draw(sheet)
labels = {"03-21": "21 March", "06-21": "21 June", "12-21": "21 December"}
for row, date in enumerate(dates):
    draw.text((10, TOP + row * H + H // 2 - 12), labels.get(date[5:], date), fill="#1f1f1f", font=font)
    for col, t in enumerate(times):
        view = next(v for v in views["views"] if v["when"].startswith(f"{date}T{t}"))
        image = Image.open(renders / f"{view['name']}.png").convert("RGB").resize((W - 6, H - 6))
        sheet.paste(image, (LEFT + col * W + 3, TOP + row * H + 3))
for col, t in enumerate(times):
    draw.text((LEFT + col * W + W // 2 - 30, 10), t, fill="#1f1f1f", font=font)
sheet.save(out, quality=88)
print(out, sheet.size)
