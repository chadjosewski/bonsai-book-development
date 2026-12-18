"""Draw the small CDE's states and gates (Chapter 99).

    python cde_diagram.py cde.svg

Licence: GPL-3.0-or-later.
"""
import sys

BLUE, RED, INK, MUTED, FILL, GREY = "#2b59c3", "#c0392b", "#222222", "#555555", "#e8eef9", "#f2f2f2"
W, H = 900, 330
states = [("Work in progress", "each party's own", 20, GREY), ("Shared", "S1 · P01, P02 …", 270, FILL),
          ("Published", "A1 · C01, C02 …", 520, FILL)]
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="13">',
       f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
       f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{BLUE}"/></marker>'
       '<marker id="g" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
       f'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>']
for name, note, x, fill in states:
    out.append(f'<rect x="{x}" y="40" width="170" height="60" rx="6" fill="{fill}" stroke="{BLUE}" stroke-width="1.4"/>')
    out.append(f'<text x="{x + 85}" y="65" text-anchor="middle" fill="{INK}" font-weight="bold">{name}</text>')
    out.append(f'<text x="{x + 85}" y="84" text-anchor="middle" fill="{MUTED}" font-size="11">{note}</text>')
# Archive
out.append(f'<rect x="395" y="250" width="170" height="56" rx="6" fill="{GREY}" stroke="{MUTED}" stroke-width="1.2"/>')
out.append(f'<text x="480" y="274" text-anchor="middle" fill="{INK}" font-weight="bold">Archived</text>')
out.append(f'<text x="480" y="292" text-anchor="middle" fill="{MUTED}" font-size="11">every superseded copy</text>')
for x in (355, 605):
    out.append(f'<line x1="{x}" y1="102" x2="{x + 100 if x == 355 else x - 70}" y2="248" stroke="{MUTED}" '
               'stroke-dasharray="4 3" marker-end="url(#g)"/>')
# Gates
gates = [(190, 270, "share", ["by its originator only,", "if it passes the register's", "checks for the stage"]),
         (440, 520, "publish", ["by the lead appointed", "party only; the same", "file, its SHA-256 kept"])]
for x1, x2, verb, lines in gates:
    out.append(f'<line x1="{x1 + 2}" y1="70" x2="{x2 - 2}" y2="70" stroke="{BLUE}" stroke-width="1.6" marker-end="url(#a)"/>')
    out.append(f'<text x="{(x1 + x2) / 2}" y="60" text-anchor="middle" fill="{RED}" font-weight="bold" font-size="12">{verb}</text>')
    for j, line in enumerate(lines):
        out.append(f'<text x="{(x1 + x2) / 2 + (0 if verb == "share" else 0)}" y="{128 + 16 * j}" text-anchor="middle" '
                   f'fill="{INK}" font-size="11">{line}</text>')
out.append(f'<text x="750" y="66" fill="{MUTED}" font-size="11">every move</text>')
out.append(f'<text x="750" y="82" fill="{MUTED}" font-size="11">recorded in cde.json</text>')
out.append("</svg>")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out))
