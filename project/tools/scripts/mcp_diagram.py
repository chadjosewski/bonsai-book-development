"""Draw how the MCP server's pieces connect, with each hop's guardrails (Chapter 88).

    python mcp_diagram.py mcp.svg

Licence: GPL-3.0-or-later.
"""
import sys

BLUE, RED, INK, MUTED, FILL = "#2b59c3", "#c0392b", "#222222", "#555555", "#e8eef9"
W, H = 900, 300
boxes = [("Agent", "an AI model", 20), ("MCP client", "the assistant's host", 190),
         ("mcp_server.py", "outside Blender", 360), ("Bridge", "inside Blender", 530), ("Bonsai's model", "the open IFC", 700)]
links = [("", 160), ("stdio, JSON lines", 330), ("localhost socket", 500), ("main thread", 670)]
guards = {2: ["Tool list: no code execution", "Arguments checked", "against each tool's schema"],
          3: ["Token checked", "Read-only unless started", "With Edits"],
          4: ["IDS after every edit:", "failures removed", "Bonsai's undo"]}

out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="13">',
       f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
       f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{BLUE}"/></marker></defs>']
for i, (name, note, x) in enumerate(boxes):
    stroke = RED if i == 3 else BLUE
    out.append(f'<rect x="{x}" y="40" width="150" height="56" rx="6" fill="{FILL}" stroke="{stroke}" stroke-width="1.4"/>')
    out.append(f'<text x="{x + 75}" y="64" text-anchor="middle" fill="{INK}" font-weight="bold">{name}</text>')
    out.append(f'<text x="{x + 75}" y="82" text-anchor="middle" fill="{MUTED}" font-size="11">{note}</text>')
    for j, line in enumerate(guards.get(i, [])):
        out.append(f'<text x="{x + 75}" y="{140 + 17 * j}" text-anchor="middle" fill="{INK}" font-size="11">{line}</text>')
    if i in guards:
        out.append(f'<line x1="{x + 75}" y1="98" x2="{x + 75}" y2="124" stroke="{MUTED}" stroke-dasharray="3 3"/>')
for label, x in links:
    out.append(f'<line x1="{x + 2}" y1="68" x2="{x + 28}" y2="68" stroke="{BLUE}" stroke-width="1.6" '
               'marker-start="url(#a)" marker-end="url(#a)"/>')
    if label:
        out.append(f'<text x="{x + 15}" y="30" text-anchor="middle" fill="{MUTED}" font-size="11">{label}</text>')
out.append(f'<rect x="530" y="214" width="320" height="64" rx="6" fill="#ffffff" stroke="{MUTED}" stroke-dasharray="4 3"/>')
out.append(f'<text x="690" y="238" text-anchor="middle" fill="{INK}" font-size="12">Blender, started by the user,</text>')
out.append(f'<text x="690" y="256" text-anchor="middle" fill="{INK}" font-size="12">who chooses Start or Start, With Edits</text>')
out.append(f'<line x1="605" y1="190" x2="605" y2="212" stroke="{MUTED}" stroke-dasharray="3 3"/>')
out.append("</svg>")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out))
