"""Chapter 101: compare a render with its concept image, as numbers an agent can act on.

    python match.py CONCEPT.png RENDER.png

For each horizontal band of the frame (top: roof; middle: walls and gallery; bottom: floor)
it reports brightness (mean of Rec. 709 luma, 0-255) and warmth (mean red minus mean blue),
then the differences. It measures light and colour only; it says nothing about geometry,
which the look isn't allowed to change.
Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np
from PIL import Image

BANDS = {"top": (0.0, 0.35), "middle": (0.35, 0.7), "bottom": (0.7, 1.0)}


def measure(path, size=(600, 400)):
    image = np.asarray(Image.open(path).convert("RGB").resize(size), dtype=float)
    result = {}
    for band, (a, b) in BANDS.items():
        part = image[int(a * size[1]):int(b * size[1])]
        r, g, bl = part[..., 0], part[..., 1], part[..., 2]
        result[band] = (float((0.2126 * r + 0.7152 * g + 0.0722 * bl).mean()), float((r - bl).mean()))
    return result


def compare(concept, render):
    c, r = measure(concept), measure(render)
    lines = [f"{'band':<8}{'brightness':>22}{'warmth':>22}", f"{'':<8}{'concept render  diff':>22}{'concept render  diff':>22}"]
    for band in BANDS:
        (cb, cw), (rb, rw) = c[band], r[band]
        lines.append(f"{band:<8}{cb:7.0f}{rb:7.0f}{rb - cb:+7.0f} {cw:7.0f}{rw:7.0f}{rw - cw:+7.0f}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(compare(*sys.argv[1:3]))
