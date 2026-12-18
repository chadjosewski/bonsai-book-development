"""Chapter 105: isometrics and PCF files for chosen lines, from the piping model.

    python isometrics.py MBR-PIP.ifc 300-PG-1003-C1-N 250-PG-2005-B1-N 50-TG-3003-B1-H
    python isometrics.py MBR-PIP-C01.ifc --spools 300-PG-1003-C1-N      (Chapter 105.2)

For each line, follows its elements port to port from the start, and writes:
- <line>.svg: an isometric sketch, plant north up-left, not to scale, every straight run dimensioned
  centre to centre in millimetres, valves and tees drawn as symbols, with a bill of materials;
- <line>.pcf: the same line as a Piping Component File, the plain-text format that isometric
  generators and many plant design tools read: one block per component, with its end points.
With --spools (Chapter 105.2) the line is also split into shop spools, and the sketch marks each spool
and every site joint (a field weld, or for the threaded class G1 a threaded field joint), with a spool list beside the bill of materials and in <line>-spools.csv.

Licence: GPL-3.0-or-later.
"""
import collections
import math
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as E
import ifcopenshell.util.placement
import ifcopenshell.util.system as S

model = ifcopenshell.open(sys.argv[1])
SPOOLS = "--spools" in sys.argv
ENVELOPE = (12.0, 3.0, 3.0)   # what a spool may measure to go on a lorry and through a galvanising bath, in m
COS, SIN = math.cos(math.radians(30)), math.sin(math.radians(30))


# How each class's pieces are joined, for the PCF's SKEYs and the sketch's marks. A1, B1 and C1 are
# butt-welded with flanged valves (pipe-classes.csv); G1, instrument air, is galvanised and threaded,
# with threaded ball valves: its site joints are threaded unions, not welds, and its PCF symbols are
# the screwed ones. A transport split is a site joint of the class's kind.
WELDED = {"valve": "VVFL", "elbow": "ELBW", "tee": "TEBW", "flange": "FLWN", "cap": "CPBW",
          "mark": "FW", "joints": "field welds"}
JOINTS = collections.defaultdict(lambda: WELDED, {
    "G1": {"valve": "VBSC", "elbow": "ELSC", "tee": "TESC", "flange": "FLSC", "cap": "CPSC",
           "mark": "FJ", "joints": "field joints, threaded"}})


def class_code(number, parts):
    """The line's one pipe class code, from its pipe segments. A line with two (a specification break)
    stops here: this demonstration's joint rules and PCF header assume one class per line."""
    codes = {E.get_pset(E.get_type(e), "MBR_PipeClass", "PipeClass") for e, *_ in parts if e.is_a("IfcPipeSegment")}
    if len(codes) != 1 or None in codes:
        raise ValueError(f"{number}: pipe classes {sorted(map(str, codes))}: one expected")
    return codes.pop()


def pipe_class(number, parts):
    """The line's pipe class and rating, from its pipe segments' types: a fitting or valve first in the
    walk has no class of its own, and reading the first part printed "None, None" on six sketches.
    A line whose pipes carry two classes prints both, as a specification break; a line with none
    stops the build, so a blank never reaches a sheet."""
    classes = []
    for e, *_ in parts:
        if e.is_a("IfcPipeSegment"):
            t = E.get_type(e)
            c = (E.get_pset(t, "MBR_PipeClass", "PipeClass"), E.get_pset(t, "MBR_PipeClass", "Rating"))
            if None in c:
                raise ValueError(f"{number}: pipe type {t.Name} has no MBR_PipeClass")
            if c not in classes:
                classes.append(c)
    if not classes:
        raise ValueError(f"{number}: no pipe segments, so no pipe class")
    return " / ".join(f"{c}, {r}" for c, r in classes)


def where(port):
    m = ifcopenshell.util.placement.get_local_placement(port.ObjectPlacement)
    return m[:3, 3], m[:3, 2]


def in_order(number):
    """The line's elements from its start to its end, with each one's inlet and outlet ports."""
    elements = [e for e in model.by_type("IfcDistributionFlowElement") if E.get_pset(e, "MBR_Line", "LineNumber") == number]
    ids = {e.id() for e in elements}

    def neighbours(e):
        for port in S.get_ports(e):
            other = S.get_connected_port(port)
            if other and other.Nests[0].RelatingObject.id() in ids:
                yield other.Nests[0].RelatingObject

    def run_ports(e):
        # A tee's branch port is a SOURCE too, named for its tee: the run is the other two.
        return [p for p in S.get_ports(e) if p.FlowDirection in ("SINK", "SOURCE") and not (p.Name or "").startswith("TEE-")]

    # The start: a battery limit or cap with one port, the way out; or the element whose inlet nothing on the line feeds.
    start = next((e for e in elements if [p.FlowDirection for p in run_ports(e)] == ["SOURCE"]), None) or \
        next(e for e in elements if any(p.FlowDirection == "SINK" and (not S.get_connected_port(p) or
             S.get_connected_port(p).Nests[0].RelatingObject.id() not in ids) for p in run_ports(e)))
    order, seen = [start], {start.id()}
    while True:
        nxt = [n for n in neighbours(order[-1]) if n.id() not in seen]
        # follow the run, not a branch: the next element's inlet is connected to this one's outlet
        out = next((p for p in run_ports(order[-1]) if p.FlowDirection == "SOURCE"), None)
        follow = S.get_connected_port(out) if out else None
        if not follow or follow.Nests[0].RelatingObject.id() not in ids or follow.Nests[0].RelatingObject.id() in seen:
            break
        order.append(follow.Nests[0].RelatingObject)
        seen.add(order[-1].id())
    result = []
    for e in order:
        ports = {p.FlowDirection: where(p) for p in run_ports(e)}
        branch = [where(p) for p in S.get_ports(e) if p.FlowDirection == "SOURCEANDSINK" or (p.Name or "").startswith("TEE-")]
        # A battery limit or a cap has one port: its inlet and outlet are the same point.
        result.append((e, ports.get("SINK", ports.get("SOURCE")), ports.get("SOURCE", ports.get("SINK")), branch))
    return result


def spools(parts):
    """The line's shop spools: welded pieces between flanged joints (valves, battery limits), each
    within the transport envelope. Where the next component would take a spool past the envelope, a
    field weld; a pipe longer than the envelope is cut, with field welds, in envelope lengths."""
    pieces = []
    for e, (a, da), (b, db), branch in parts:
        length = np.linalg.norm(b - a)
        if kind(e) == "PIPE" and length > ENVELOPE[0]:
            n = int(np.ceil(length / ENVELOPE[0]))
            for i in range(n):
                p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                pieces.append((e, (p, da), (q, db), []))
        else:
            pieces.append((e, (a, da), (b, db), branch))
    result, welds, current = [], [], []

    def fits(group):
        pts = np.array([p for _, (a, _), (b, _), _ in group for p in (a, b)])
        dims = sorted(pts.max(axis=0) - pts.min(axis=0), reverse=True)
        return all(d <= limit + 1e-6 for d, limit in zip(dims, ENVELOPE))

    for piece in pieces:
        k = kind(piece[0])
        if k in ("VALVE", "FLANGE"):      # a flanged joint: the spool ends; the valve goes loose
            if current:
                result.append(current)
            current = []
            continue
        if current and not fits(current + [piece]):
            welds.append(piece[1][0])
            result.append(current)
            current = []
        current.append(piece)
    if current:
        result.append(current)
    # A short piece of pipe alone between two flanged joints isn't worth a spool of its own: a pup,
    # supplied loose with the valve, as the bill of materials already counts its pipe.
    # It's listed as loose pipe, so the spool list and the PCF's pipe lengths reconcile.
    pup = lambda g: all(kind(e) == "PIPE" for e, *_ in g) and sum(np.linalg.norm(b - a) for _, (a, _), (b, _), _ in g) < 0.3
    return [g for g in result if not pup(g)], welds, [g for g in result if pup(g)]


def spool_rows(number, groups, loose=()):
    """One row per spool, then one per loose piece of pipe. CentrelineExtents_m is the spread of the
    pieces' centreline end points along each axis, largest first: an approximate test against the
    transport envelope, which leaves out the pipe's outside diameter, the fittings' bodies, branch
    stubs and packing. A straight spool has two zero extents. Check the real size on the model
    before booking the lorry."""
    rows = []
    for n, group in enumerate(list(groups) + list(loose), start=1):
        is_loose = n > len(groups)
        pipe = sum(np.linalg.norm(b - a) for e, (a, _), (b, _), _ in group if kind(e) == "PIPE")
        fittings = sum(1 for e, *_ in group if kind(e) != "PIPE")
        pts = np.array([p for _, (a, _), (b, _), _ in group for p in (a, b)])
        size = sorted(pts.max(axis=0) - pts.min(axis=0), reverse=True)
        rows.append({"Line": number, "Spool": f"L{n - len(groups)}" if is_loose else f"S{n}",
                     "Kind": "loose pipe" if is_loose else "spool", "PipeLength_m": f"{pipe:.2f}", "Fittings": fittings,
                     "CentrelineExtents_m": " x ".join(f"{v:.1f}" for v in size)})
    return rows


def kind(e):
    if e.is_a("IfcPipeSegment"):
        return "PIPE"
    if e.is_a("IfcValve"):
        return "VALVE"
    t = E.get_predefined_type(e)
    return {"BEND": "ELBOW", "JUNCTION": "TEE", "OBSTRUCTION": "CAP", "BATTERYLIMIT": "FLANGE"}.get(t, "PIPE")


def bore(e):
    return int(E.get_pset(e, "MBR_Line", "NominalDiameter")[2:])


def corner(inlet, outlet):
    (a, da), (b, db) = inlet, outlet
    # the inlet faces back along the incoming run; the corner is where the two runs meet
    t = np.dot(b - a, db) if abs(np.dot(-da, db)) < 0.5 else 0
    d_in = -da
    # solve a + d_in*s = b - db*u for s
    s = np.dot(b - a, d_in) if abs(np.dot(d_in, db)) < 1e-6 else 0
    return a + d_in * s


def pcf(number, parts):
    out = ["ISOGEN-FILES ISOGEN.FLS", "UNITS-BORE MM", "UNITS-CO-ORDS MM", "UNITS-WEIGHT KGS", "UNITS-BOLT-DIA MM",
           "UNITS-BOLT-LENGTH MM", f"PIPELINE-REFERENCE {number}",
           f"    PIPING-SPEC {class_code(number, parts)}"]
    joint = JOINTS[class_code(number, parts)]
    mm = lambda p: " ".join(f"{v * 1000:.1f}" for v in p)
    for e, (a, da), (b, db), branch in parts:
        k, d = kind(e), bore(e)
        out.append(k)
        if k == "CAP":                 # a cap has one end
            out.append(f"    END-POINT {mm(a)} {d}")
            out.append(f"    SKEY {joint['cap']}")
            continue
        out.append(f"    END-POINT {mm(a)} {d}")
        out.append(f"    END-POINT {mm(b)} {d}")
        if k == "ELBOW":
            out.append(f"    CENTRE-POINT {mm(corner((a, da), (b, db)))}")
            out.append(f"    SKEY {joint['elbow']}")
        elif k == "TEE":
            out.append(f"    CENTRE-POINT {mm((a + b) / 2)}")
            out.append(f"    BRANCH1-POINT {mm(branch[0][0])} {d}")
            out.append(f"    SKEY {joint['tee']}")
        elif k == "VALVE":
            out.append(f"    SKEY {joint['valve']}")
            out.append(f"    ITEM-DESCRIPTION {E.get_type(e).Name if E.get_type(e) else e.Name}")
        elif k == "FLANGE":
            out.append(f"    SKEY {joint['flange']}")
    with open(f"{number}.pcf", "w", encoding="utf-8", newline="\r\n") as stream:
        stream.write("\n".join(out) + "\n")


def iso(p):
    x, y, z = p
    return np.array([(x - y) * COS, -((x + y) * SIN + z)])


def svg(number, parts):
    # The line as a chain of points: straight runs between corners, centre to centre.
    pts = [parts[0][1][0]]
    marks = []
    for e, (a, da), (b, db), branch in parts:
        k = kind(e)
        if k == "ELBOW":
            pts.append(corner((a, da), (b, db)))
        elif k == "VALVE":
            marks.append(("valve", (a + b) / 2, db))
        elif k == "TEE":
            marks.append(("tee", (a + b) / 2, branch[0][0] - (a + b) / 2))
    pts.append(parts[-1][2][0])
    flat = [iso(p) for p in pts]
    lo, hi = np.min(flat, axis=0), np.max(flat, axis=0)
    # Fit the sketch into the drawing area left of the bill of materials, centred.
    box, origin = np.array([560.0, 440.0]), np.array([40.0, 80.0])
    scale = min(box[0] / max(hi[0] - lo[0], 1e-3), box[1] / max(hi[1] - lo[1], 1e-3))
    offset = origin + (box - (hi - lo) * scale) / 2
    to_svg = lambda q: offset + (q - lo) * scale
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 560" font-family="Helvetica, Arial, sans-serif" font-size="11">',
         '<style>text.h { stroke: #ffffff; stroke-width: 4px; fill: #ffffff; }</style>',
         '<rect width="1000" height="560" fill="#ffffff"/>',
         '<line x1="630" y1="60" x2="630" y2="540" stroke="#cccccc"/>',
         f'<text x="20" y="22" font-size="14" font-weight="bold">{number}</text>',
         '<text x="20" y="38" fill="#555">Isometric sketch, not to scale. Dimensions in mm, centre to centre.</text>']
    path = " ".join(f"{to_svg(q)[0]:.1f},{to_svg(q)[1]:.1f}" for q in flat)
    s.append(f'<polyline points="{path}" fill="none" stroke="#1a1a1a" stroke-width="2.2"/>')
    for p, q in zip(pts, pts[1:]):
        length = np.linalg.norm(q - p) * 1000
        if length < 1:
            continue
        a, b = to_svg(iso(p)), to_svg(iso(q))
        u = (b - a) / (np.linalg.norm(b - a) or 1)
        n = np.array([u[1], -u[0]]) if u[1] <= 0 or abs(u[0]) < 0.2 else np.array([-u[1], u[0]])  # to the upper side
        if abs(u[0]) < 0.2:
            n = np.array([1.0, 0.0])  # beside a vertical run, to its right
        m = (a + b) / 2 + n * 10
        anchor = "start" if n[0] > 0.3 else "end" if n[0] < -0.3 else "middle"
        s.append(f'<text class="d" x="{m[0]:.1f}" y="{m[1] + 4:.1f}" text-anchor="{anchor}" fill="#2b59c3">{length:.0f}</text>')
    for kind_, p, axis in marks:
        c = to_svg(iso(p))
        if kind_ == "valve":
            u = to_svg(iso(p + axis * 0.4)) - c
            u = u / (np.linalg.norm(u) or 1) * 9
            n = np.array([-u[1], u[0]])
            pts_ = [c - u + n, c + u - n, c + u + n, c - u - n]
            s.append('<polygon points="' + " ".join(f"{v[0]:.1f},{v[1]:.1f}" for v in pts_) + '" fill="#ffffff" stroke="#1a1a1a" stroke-width="1.5"/>')
        else:
            b = to_svg(iso(p + axis / (np.linalg.norm(axis) or 1) * 1.5))
            s.append(f'<line x1="{c[0]:.1f}" y1="{c[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#1a1a1a" stroke-width="1.5" stroke-dasharray="4 3"/>')
            s.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="4" fill="#1a1a1a"/>')
    # START and END, set off beyond the line's last run so they never sit on it
    for label, q, before in (("START", pts[0], pts[1]), ("END", pts[-1], pts[-2])):
        c, b = to_svg(iso(q)), to_svg(iso(before))
        u = (c - b) / (np.linalg.norm(c - b) or 1)
        t = c + u * 20
        anchor = "start" if u[0] > 0.3 else "end" if u[0] < -0.3 else "middle"
        if anchor == "end" and t[0] < 70:      # no room on the left: above the end, reading right
            anchor, t = "start", c + np.array([8.0, -12.0])
        elif anchor == "start" and t[0] > 570:  # none on the right, before the bill of materials
            anchor, t = "end", c + np.array([-8.0, -12.0])
        s.append(f'<text class="l" x="{t[0]:.1f}" y="{t[1] + 4:.1f}" text-anchor="{anchor}" font-weight="bold">{label}</text>')
        s.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="3" fill="#ffffff" stroke="#1a1a1a" stroke-width="1.5"/>')
    # North arrow: plant north, drawn in the iso view
    o, nq = np.array([940.0, 110.0]), iso((0, 1, 0)) - iso((0, 0, 0))
    nq = nq / np.linalg.norm(nq) * 40
    tip, side = o + nq, np.array([-nq[1], nq[0]]) / 40 * 5
    head = [tip, tip - nq / 40 * 10 + side, tip - nq / 40 * 10 - side]
    s.append(f'<line x1="{o[0]}" y1="{o[1]}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}" stroke="#1a1a1a" stroke-width="2"/>')
    s.append('<polygon points="' + " ".join(f"{v[0]:.1f},{v[1]:.1f}" for v in head) + '" fill="#1a1a1a"/>')
    s.append(f'<text x="{tip[0] - 4:.1f}" y="{tip[1] - 6:.1f}" text-anchor="end" font-weight="bold">N</text>')
    if SPOOLS:
        groups, welds, loose = spools(parts)
        joint = JOINTS[class_code(number, parts)]
        def below(a, b):                    # the side of a run away from its dimension, as a unit vector
            u = (b - a) / (np.linalg.norm(b - a) or 1)
            n = np.array([u[1], -u[0]]) if u[1] <= 0 or abs(u[0]) < 0.2 else np.array([-u[1], u[0]])
            return -np.array([1.0, 0.0]) if abs(u[0]) < 0.2 else -n

        runs = list(zip(pts, pts[1:]))
        for q in welds:                     # a field weld: a short bar across the line and FW, away from the dimension
            c = to_svg(iso(q))
            p_, r_ = min(runs, key=lambda pr: np.linalg.norm(np.cross(pr[1] - pr[0], q - pr[0])) / (np.linalg.norm(pr[1] - pr[0]) or 1)
                        + (0 if min(np.dot(q - pr[0], pr[1] - pr[0]), np.dot(q - pr[1], pr[0] - pr[1])) >= -1e-6 else 1e3))
            a_, b_ = to_svg(iso(p_)), to_svg(iso(r_))
            u = (b_ - a_) / (np.linalg.norm(b_ - a_) or 1)
            v = np.array([-u[1], u[0]]) * 7
            t = c + below(a_, b_) * 16
            s.append(f'<line x1="{c[0] - v[0]:.1f}" y1="{c[1] - v[1]:.1f}" x2="{c[0] + v[0]:.1f}" y2="{c[1] + v[1]:.1f}" stroke="#c0392b" stroke-width="2"/>')
            s.append(f'<text class="l" x="{t[0]:.1f}" y="{t[1] + 4:.1f}" text-anchor="middle" fill="#c0392b" font-size="10" font-weight="bold">{joint["mark"]}</text>')
        for n, group in enumerate(groups, start=1):   # each spool's mark beside its longest piece, away from the dimension
            e, (a, _), (b, _), _ = max(group, key=lambda g: np.linalg.norm(g[2][0] - g[1][0]))
            a_, b_ = to_svg(iso(a)), to_svg(iso(b))
            c = a_ + (b_ - a_) * 0.3
            t = c + below(a_, b_) * 26
            s.append(f'<line x1="{c[0]:.1f}" y1="{c[1]:.1f}" x2="{t[0]:.1f}" y2="{t[1]:.1f}" stroke="#555" stroke-width="0.8"/>')
            s.append(f'<ellipse cx="{t[0]:.1f}" cy="{t[1]:.1f}" rx="11" ry="8" fill="#ffffff" stroke="#1a1a1a" stroke-width="1"/>')
            s.append(f'<text x="{t[0]:.1f}" y="{t[1] + 3.5:.1f}" text-anchor="middle" font-size="9" font-weight="bold">S{n}</text>')
    # Bill of materials
    bom = collections.Counter()
    pipe = collections.Counter()
    for e, (a, _), (b, _), _ in parts:
        t = E.get_type(e)
        if e.is_a("IfcPipeSegment"):
            pipe[t.Name] += np.linalg.norm(b - a)
        else:
            bom[t.Name if t else e.Name] += 1
    rows = [(n, f"{l:.1f} m") for n, l in pipe.items()] + sorted((n, str(c)) for n, c in bom.items())
    y = 200
    s.append(f'<text x="650" y="{y}" font-weight="bold">Bill of materials</text>')
    for n, q in rows:
        y += 16
        s.append(f'<text x="650" y="{y}">{n}</text><text x="975" y="{y}" text-anchor="end">{q}</text>')
    y += 30
    s.append(f'<text x="650" y="{y}" font-weight="bold">Pipe class</text><text x="975" y="{y}" text-anchor="end">'
             f'{pipe_class(number, parts)}</text>')
    if SPOOLS:
        rows_ = spool_rows(number, groups, loose)
        shop = [r for r in rows_ if r["Kind"] == "spool"]
        y += 30
        s.append(f'<text x="650" y="{y}" font-weight="bold">Spools</text><text x="975" y="{y}" text-anchor="end">{len(shop)}, {len(welds)} {joint["joints"]}</text>')
        for i, row in enumerate(shop):     # three to a row: mark and pipe length
            if i % 3 == 0:
                y += 16
            s.append(f'<text x="{650 + (i % 3) * 110}" y="{y}">{row["Spool"]}: {float(row["PipeLength_m"]):.1f} m</text>')
        if loose_m := sum(float(r["PipeLength_m"]) for r in rows_ if r["Kind"] == "loose pipe"):
            y += 16
            s.append(f'<text x="650" y="{y}">Loose pipe, with the valves</text><text x="975" y="{y}" text-anchor="end">{loose_m:.1f} m</text>')
        with open(f"{number}-spools.csv", "w", encoding="utf-8", newline="") as stream:
            import csv
            writer = csv.DictWriter(stream, fieldnames=list(rows_[0]))
            writer.writeheader()
            writer.writerows(rows_)
    s.append("</svg>")
    # A white halo under every label on the drawing, as a copy drawn first: renderers that don't
    # support paint-order (CairoSVG, for one) still draw it.
    s = [line.replace('<text class="d"', '<text class="h"').replace('<text class="l"', '<text class="h"') + "\n" + line
         if '<text class="d"' in line or '<text class="l"' in line else line for line in s]
    with open(f"{number}.svg", "w", encoding="utf-8") as stream:
        stream.write("\n".join(s))


for number in (a for a in sys.argv[2:] if not a.startswith("--")):
    parts = in_order(number)
    pcf(number, parts)
    svg(number, parts)
    print(f"{number}: {len(parts)} components")
