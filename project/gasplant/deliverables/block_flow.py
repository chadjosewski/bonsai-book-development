"""Chapter 102: the plant's block flow diagram, from the piping model.

    python block_flow.py ../MBR-PIP.ifc ../MBR-EQP.ifc MBR-block-flow.svg

One box per item of equipment, grouped by area, and one arrow wherever the piping connects an
outlet nozzle of one item to an inlet nozzle of another, through any number of pipes, tees and
headers, coloured by service. The boxes are placed by hand (BOXES below), in process order from
left to right; the arrows come from the model, so a line added to the piping shows up here.
Drains, instrument air and fuel gas are left off, to keep the main flows readable.

Licence: GPL-3.0-or-later.
"""
import collections
import pathlib
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.util.placement
import ifcopenshell.util.system as S

piping, equipment = ifcopenshell.open(sys.argv[1]), ifcopenshell.open(sys.argv[2])
OUT = sys.argv[3]
W, H = 1320, 540

# Tag: (x, y) centre in the diagram, and its label. Areas in columns, process order left to right.
BOXES = {
    "BL-INLET": (50, 200, "Gathering\nline"),
    "V-101": (160, 200, "V-101\nPig receiver"),
    "V-102": (280, 200, "V-102\nSlug catcher"),
    "V-103": (400, 200, "V-103\nInlet separator"),
    "V-201A": (530, 140, "V-201A\nScrubber"), "V-201B": (530, 260, "V-201B\nScrubber"),
    "K-201A": (650, 140, "K-201A\nCompressor"), "K-201B": (650, 260, "K-201B\nCompressor"),
    "E-201A": (770, 140, "E-201A\nAftercooler"), "E-201B": (770, 260, "E-201B\nAftercooler"),
    "C-301": (900, 200, "C-301\nGlycol contactor"),
    "E-301": (1005, 330, "E-301\nGas/glycol exch."),
    "X-302": (900, 455, "X-302\nTEG regeneration"),
    "FT-401A": (1130, 140, "FT-401A\nMeter run"), "FT-401B": (1130, 260, "FT-401B\nMeter run"),
    "V-501": (1240, 200, "V-501\nPig launcher"),
    "BL-EXPORT": (1240, 60, "Transmission\ngrid"),
    "T-601": (400, 380, "T-601/602\nCondensate"), "T-603": (530, 460, "T-603\nProduced water"),
    "P-601A": (280, 380, "P-601A/B\nLoading"), "P-603": (400, 460, "P-603\nLoading"),
    "V-701": (650, 460, "V-701\nFlare KO drum"), "FL-701": (770, 460, "FL-701\nFlare"),
}
ALIASES = {"T-602": "T-601", "P-601B": "P-601A", "BL-LOAD-1": None, "BL-LOAD-2": None, "BL-LOAD-3": None}
SKIP = {"DR", "IA", "FG", "N"}
COLOURS = {"PG": "#3d6fb6", "CO": "#b8863b", "PW": "#4f9a8f", "TG": "#8a5fb0", "FL": "#c0392b"}
AREAS = [("Inlet", 105, 455, 310), ("Compression", 470, 830, 310), ("Dehydration", 845, 1060, 500),
         ("Metering, export", 1075, 1300, 310)]


def where(port):
    return ifcopenshell.util.placement.get_local_placement(port.ObjectPlacement)[:3, 3]


def box_of(tag):
    tag = ALIASES.get(tag, tag)
    return tag if tag in BOXES else None


# Nozzles by position, and which piping element's open port meets each one.
nozzles = {tuple(np.round(where(p), 3)): p for p in equipment.by_type("IfcDistributionPort")}
graph, at_nozzle = collections.defaultdict(set), collections.defaultdict(list)
for port in piping.by_type("IfcDistributionPort"):
    element = port.Nests[0].RelatingObject
    other = S.get_connected_port(port)
    if other:
        graph[element.id()].add(other.Nests[0].RelatingObject.id())
    elif (nozzle := nozzles.get(tuple(np.round(where(port), 3)))):
        at_nozzle[element.id()].append(nozzle)

# Walk each connected network of piping once, and join its outlets to its inlets.
arrows, seen = {}, set()
for first in list(at_nozzle):
    if first in seen:
        continue
    network, todo = set(), [first]
    while todo:
        n = todo.pop()
        if n not in network:
            network.add(n)
            todo += graph[n] - network
    seen |= network
    ends = [(nozzle, piping.by_id(n)) for n in network for nozzle in at_nozzle.get(n, [])]
    for out, element in ends:
        if out.FlowDirection != "SOURCE":
            continue
        service = E.get_pset(element, "MBR_Line", "LineNumber").split("-")[1]
        for into, _ in ends:
            a, b = box_of(out.Name.split("/")[0]), box_of(into.Name.split("/")[0])
            if into.FlowDirection == "SINK" and a and b and a != b and service not in SKIP:
                arrows.setdefault((a, b), service)
# The battery limits are pipe ends, not nozzles: the gathering line in, the export line out.
arrows[("BL-INLET", "V-101")] = "PG"
arrows[("V-501", "BL-EXPORT")] = "PG"

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" '
       'font-size="11">', f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
       '<defs>' + "".join(f'<marker id="a-{s}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                          f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
                          for s, c in COLOURS.items()) + '</defs>']
for name, x0, x1, y1 in AREAS:
    svg.append(f'<rect x="{x0}" y="90" width="{x1 - x0}" height="{y1 - 90}" fill="#f4f2ec" stroke="none"/>')
    svg.append(f'<text x="{x0 + 12}" y="104" fill="#777777">{name.upper()}</text>')
svg.append('<rect x="225" y="340" width="605" height="160" fill="#f4f2ec" stroke="none"/>')
svg.append('<text x="237" y="356" fill="#777777">LIQUIDS AND RELIEF</text>')


def edge(x, y, tx, ty):
    """Where the line from a box's centre towards (tx, ty) leaves the box (100 × 40)."""
    dx, dy = tx - x, ty - y
    scale = min(50 / abs(dx) if dx else 1e9, 20 / abs(dy) if dy else 1e9)
    return x + dx * scale, y + dy * scale


for (a, b), service in arrows.items():
    (xa, ya, _), (xb, yb, _) = BOXES[a], BOXES[b]
    x0, y0 = edge(xa, ya, xb, yb)
    x1, y1 = edge(xb, yb, xa, ya)
    if (b, a) in arrows:   # flow both ways between two items: draw the two arrows side by side
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        nx, ny = -(y1 - y0) / length * 5, (x1 - x0) / length * 5
        x0, y0, x1, y1 = x0 + nx, y0 + ny, x1 + nx, y1 + ny
    colour = COLOURS.get(service, "#555555")
    svg.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{colour}" stroke-width="1.8" '
               f'marker-end="url(#a-{service})"/>')
for tag, (x, y, label) in BOXES.items():
    boundary = tag.startswith("BL-")
    svg.append(f'<rect x="{x - 50}" y="{y - 20}" width="100" height="40" rx="{20 if boundary else 3}" '
               f'fill="{"#ffffff" if boundary else "#fbe9d6"}" stroke="#3a2a1a" stroke-width="1"'
               f'{" stroke-dasharray=\"4 3\"" if boundary else ""}/>')
    first, second = label.split("\n")
    svg.append(f'<text x="{x}" y="{y - 3}" text-anchor="middle" font-weight="bold">{first}</text>')
    svg.append(f'<text x="{x}" y="{y + 11}" text-anchor="middle" font-size="10">{second}</text>')
for i, (service, colour) in enumerate(COLOURS.items()):
    name = {"PG": "Process gas", "CO": "Condensate", "PW": "Produced water", "TG": "TEG", "FL": "Flare"}[service]
    x = 30 + i * 140
    svg.append(f'<line x1="{x}" y1="30" x2="{x + 30}" y2="30" stroke="{colour}" stroke-width="2.5"/>')
    svg.append(f'<text x="{x + 38}" y="34">{name}</text>')
svg.append("</svg>")
pathlib.Path(OUT).write_text("\n".join(svg), encoding="utf-8")
print(f"{OUT}: {len(arrows)} arrows")
