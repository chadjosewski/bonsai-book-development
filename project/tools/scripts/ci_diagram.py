"""Draw where each test runs, from a commit to a release (Chapter 90).

    python ci_diagram.py ci.svg

Licence: GPL-3.0-or-later.
"""
import sys

BLUE, INK, MUTED, FILL = "#257de0", "#1f1f1f", "#6b6b6b", "#e8f0fb"
W, H = 910, 360
# (title, where, lines, x, y, width)
stages = [
    ("Commit", "your clone", ["a change to project/tools", "or the standard"], 20, 60, 150),
    ("pre-push hook", "your clone, if turned on", ["tool and recipe tests, -x", "about 20 s; skipped when", "nothing tested changed"], 220, 60, 190),
    ("CI: test", "GitHub, Ubuntu and Windows", ["the hook's tests and the training's,", "check_issue.py on ARC-28,", "as it would be issued"], 460, 60, 200),
    ("CI: package", "GitHub, Ubuntu", ["build_extension.py:", "the zip and index.json,", "kept for 14 days"], 710, 60, 180),
    ("Release", "on a corner-curtain-wall-v* tag", ["tag must match", "the manifest's version;", "zip attached to the release"], 710, 250, 180),
    ("Test machine", "Blender with Bonsai", ["operator, panel, undo;", "installed extension,", "an agent session: then tag"], 460, 250, 200),
]
arrows = [((170, 100), (220, 100), "push"), ((410, 100), (460, 100), ""), ((660, 100), (710, 100), "passes"),
          ((800, 144), (800, 206), "on a tag"), ((660, 292), (710, 292), "")]

out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="13">',
       f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
       f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{BLUE}"/></marker></defs>']
for title, where, lines, x, y, w in stages:
    dashed = ' stroke-dasharray="5 3"' if title in ("pre-push hook", "Test machine") else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="84" rx="6" fill="{FILL}" stroke="{BLUE}" stroke-width="1.4"{dashed}/>')
    out.append(f'<text x="{x + w / 2}" y="{y - 22}" text-anchor="middle" fill="{INK}" font-weight="bold">{title}</text>')
    out.append(f'<text x="{x + w / 2}" y="{y - 7}" text-anchor="middle" fill="{MUTED}" font-size="11">{where}</text>')
    for j, line in enumerate(lines):
        out.append(f'<text x="{x + w / 2}" y="{y + 26 + 18 * j}" text-anchor="middle" fill="{INK}" font-size="12">{line}</text>')
for (x1, y1), (x2, y2), label in arrows:
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2 - 2}" y2="{y2}" stroke="{BLUE}" stroke-width="1.6" marker-end="url(#a)"/>')
    if label:
        if x1 == x2:
            out.append(f'<text x="{x1 + 8}" y="{(y1 + y2) / 2 + 4}" fill="{MUTED}" font-size="11">{label}</text>')
        else:
            out.append(f'<text x="{(x1 + x2) / 2}" y="{y1 - 8}" text-anchor="middle" fill="{MUTED}" font-size="11">{label}</text>')
out.append(f'<text x="20" y="280" fill="{INK}" font-size="12">Solid: runs on every push or tag.</text>')
out.append(f'<text x="20" y="298" fill="{INK}" font-size="12">Dashed: runs where someone runs it;</text>')
out.append(f'<text x="20" y="316" fill="{INK}" font-size="12">CI is the gate.</text>')
out.append("</svg>")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out))
