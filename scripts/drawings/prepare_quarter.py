"""Prepare standalone teaching copies of the Quarter's C01 sheets (Chapter 77.2).

    python scripts/drawings/prepare_quarter.py project/harbour-mec/sheets build/M

Keep the native sheets and model timestamps. Use the existing level lines and
their labels to set out the key in the sheet margin. Leave the drawing clip,
view scale and coordinates intact. The result is safe to run through again.
Licence: GPL-3.0-or-later.
"""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

WARNING = "TEACHING EXAMPLE  /  FICTIONAL PROJECT  /  NOT FOR CONSTRUCTION"
LEVELS = ("Roof", "Level 5", "Level 4", "Level 3", "Level 2", "Level 1", "Gallery",
          "Ground floor", "Market hall", "B1")


def view_labels(view, left):
    """Read the level line endpoints in sheet coordinates and the associated native labels."""
    offset = re.fullmatch(r"translate\(([^,]+),\s*([^)]+)\)", view.get("transform"))
    ox, oy = map(float, offset.groups())
    labels = {}
    for path, text in zip(view, list(view)[1:]):
        if "PredefinedType-SECTIONLEVEL" not in path.get("class", "").split():
            continue
        _, right_x, y, _, left_x, _ = path.get("d").split()
        name, rl = [t.text.strip() for t in text.findall("./{*}tspan")]
        if name in labels or not re.fullmatch(r"RL [-+]\d+\.\d{3}", rl):
            raise ValueError(f"Ambiguous level in section: {name}, {rl}")
        labels[name] = (ox + float(left_x if left else right_x), oy + float(y), rl[3:])
    if labels.get("Market hall") != labels.get("Ground floor"):
        raise ValueError("The two ground levels no longer share a datum")
    return labels


def level_key(root, number):
    groups = root.findall('./{*}g[@data-type="drawing"]')
    paired = number in ("A-201", "A-202", "A-501")
    if len(groups) != (2 if paired else 1):
        raise ValueError(f"{number}: check the arrangement of views")
    compact = number in ("A-401", "A-402", "A-501")
    size = 3.5 if compact else 4.5
    parts = [f'<g id="quarter-levels" font-family="DejaVu Sans, sans-serif" font-size="{size}" fill="#163c50">']
    for index, group in enumerate(groups):
        # Two views side by side need the two outside margins. A-201 is stacked.
        left = index == 0 and number in ("A-202", "A-501")
        labels = view_labels(group[0], left)
        expected = set(LEVELS)
        if number in ("A-401", "A-402"):
            expected = {"Ground floor", "Market hall", "Level 1", "Gallery", "Level 2"}
        elif number == "A-501":
            expected = {"Level 4"} if left else {"Ground floor", "Market hall"}
        if set(labels) != expected:
            raise ValueError(f"{number}: check level references in view {index + 1}")
        for name in LEVELS:
            if name == "Market hall" or name not in labels:
                continue
            x, y, rl = labels[name]
            # Separate the bridge levels on both 1:100 and 1:200 views.
            end = y + {"Level 1": -4, "Gallery": 4}.get(name, 0)
            if compact:
                ground = "Ground (A)" if number == "A-501" else "Ground / hall"
                label = {"Ground floor": ground, "Gallery": "Gallery (B)",
                         "Level 1": "Level 1 (A)", "Level 2": "Level 2 (A)"}.get(name, name)
                near, far = 12, 60
            else:
                label = {"Ground floor": "Ground / market hall", "Gallery": "Gallery (B)"}.get(name, name)
                near, far = 16, 107
            start, stop = (x - far, x - near) if left else (x + near, x + far)
            if not 20 < start < stop < 831 or not 20 < end < 490:
                raise ValueError(f"{number}: check margins before placing {name}")
            sign = -1 if left else 1
            parts.append(f'<path d="M{x:.2f} {y:.2f} l{sign*6} 0 L{x+sign*(near-5):.2f} {end:.2f} h{sign*3}" '
                         'stroke="#456573" stroke-width=".35" fill="none"/>')
            parts.append(f'<text x="{start:.2f}" y="{end+1.5:.2f}">{label}</text>')
            parts.append(f'<text x="{stop:.2f}" y="{end+1.5:.2f}" text-anchor="end">{rl} m</text>')
    return "\n".join(parts + ["</g>"])


def prepare(number, svg):
    if WARNING not in svg or f">{number}</text>" not in svg:
        raise ValueError(f"{number}: rebuild the native sheet with the Quarter teaching title block")
    svg, count = re.subn(r'(<text class="date"[^>]*>\d{4}-\d\d-\d\d)(?:T00:00:00)?</text>',
                         r'\1</text>', svg)
    if count != 1:
        raise ValueError(f"{number}: check revision timestamp")
    if re.fullmatch(r"[MPE]-11[12]|A-(?:[234]0[12]|501)", number):
        # Preserve Bonsai's namespace prefixes, links, styles and clip IDs verbatim.
        svg = re.sub(r'<g id="quarter-levels".*?</g>\n?', '', svg, flags=re.S)
        key = level_key(ET.fromstring(svg), number)
        svg = svg.replace("</svg>", key + "\n</svg>")
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error("Use a separate output folder for teaching copies")
    paths = sorted(args.source.glob("[ASMPEL]-[0-9][0-9][0-9]*.svg"))
    if not paths:
        parser.error("No Quarter sheets found")
    args.output.mkdir(exist_ok=True, parents=True)
    seen = set()
    for path in paths:
        number = path.stem.split(" - ")[0]
        if number in seen:
            parser.error(f"Duplicate sheet {number}")
        seen.add(number)
        svg = prepare(number, path.read_text(encoding="utf-8"))
        (args.output / f"{number}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(f"{len(paths)} teaching sheets prepared in {args.output}")


if __name__ == "__main__":
    main()
