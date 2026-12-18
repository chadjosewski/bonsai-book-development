"""Route every line in lines.csv through the plant: from its start to its end, as a polyline of
straight legs, with the components along it. No IFC here: the piping step turns the routes into
segments, bends, tees and valves, and the structure step reads them for the pipe supports.

Route kinds (lines.csv, column Route):
  direct@Z[:xy|:yx]  leave the start, go to elevation Z, run along x then y (or y then x), and come
                     down or up to the end.
  rack-lower, rack-upper
                     leave the start, rise or fall to just under the tier, cross to the line's own
                     lane, rise onto the tier, run along the rack, and leave it the same way.

Licence: GPL-3.0-or-later.
"""
from dataclasses import dataclass, field

import numpy as np

import definitions as D

APPROACH = 0.6          # the least straight length out of a nozzle, a tee or a valve
LANE_GAP = 0.25         # clear space between pipes on the rack
CROSS_BELOW = 0.85      # lines cross to their lane this far below their tier


def od(dn):
    return D.OD[dn] / 1000


def bend_radius(dn):
    return 1.5 * od(dn)           # long-radius bends


def valve_length(dn):
    return round(1.5 * od(dn) + 0.2, 3)


@dataclass
class End:
    kind: str                     # nozzle, tee, cv, psv, cap, bl
    ref: str
    point: np.ndarray             # where the line's first or last component meets it
    outward: np.ndarray           # pointing from that point along the line


@dataclass
class Inline:
    kind: str                     # valve: gate, ball, check, gate-cl300; tee; inst
    name: str
    at: str                       # start, end, or x=…
    branch: tuple = None          # for a tee: its branch direction
    position: np.ndarray = None   # filled in by route()
    axis: np.ndarray = None


@dataclass
class Route:
    line: D.Line
    points: list
    start: End
    end: End
    inline: list = field(default_factory=list)
    tier: str = None
    lane: float = None
    faults: list = field(default_factory=list)


def _unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def tee_points(routes):
    return {i.name: (i.position, np.array(i.branch, float), r) for r in routes for i in r.inline if i.kind == "tee"}


def _parse_inline(text):
    items, faults = [], []
    for token in filter(None, (t.strip() for t in text.split(";"))):
        if token.startswith("tee:"):
            name, rest = token[4:].split("@")
            at, branch = rest.split(":")
            items.append(Inline("tee", name, at, {"UP": D.UP, "DOWN": D.DOWN, "N": D.N, "S": D.S, "E": D.E,
                                                  "W": D.W}[branch]))
        elif token.startswith("inst:"):
            items.append(Inline("inst", token[5:], "mid"))
        elif token.startswith("unconnected@"):
            faults.append(token)
        else:
            kind, at = token.split("@")
            items.append(Inline(kind, kind, at))
    return items, faults


def _approach(dn, inline, where):
    """How far the line runs straight out of an end: room for its valves there and a bend."""
    valves = [i for i in inline if i.at == where and i.kind not in ("tee", "inst")]
    return max(APPROACH, sum(valve_length(dn) for _ in valves) + bend_radius(dn) + 0.15)


def _simplify(points):
    """Drop repeated points and points in the middle of a straight run (also where a run doubles back)."""
    pts = [np.array(p, float) for p in points]
    changed = True
    while changed:
        changed = False
        out = [pts[0]]
        for p in pts[1:]:
            if np.linalg.norm(p - out[-1]) > 1e-6:
                out.append(p)
        pts = out
        for i in range(1, len(pts) - 1):
            a, b = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
            if np.linalg.norm(np.cross(a, b)) < 1e-9:
                del pts[i]
                changed = True
                break
    return pts


def _manhattan(a, b, z, order):
    """From a to b at elevation z, along x then y (or y then x)."""
    pts = [a, np.array([a[0], a[1], z])]
    if order == "xy":
        pts += [np.array([b[0], a[1], z]), np.array([b[0], b[1], z])]
    else:
        pts += [np.array([a[0], b[1], z]), np.array([b[0], b[1], z])]
    return pts + [b]


def route_all():
    lines = D.lines()
    lanes = {"lower": [], "upper": []}
    routes = []
    pending = {}
    for line in lines:
        inline, faults = _parse_inline(line.valves)
        r = Route(line, [], None, None, inline, faults=faults)
        if line.via.startswith("rack-"):
            r.tier = line.via.split("-")[1]
            taken = lanes[r.tier]
            y = D.RACK_Y[0] + 0.5 + od(line.dn) / 2 if not taken else taken[-1][0] + taken[-1][1] / 2 + LANE_GAP + od(line.dn) / 2
            taken.append((y, od(line.dn)))
            r.lane = y
        routes.append(r)
        pending[line.number] = r
    # Headers first (their tees are where branches start or end), then the rest.
    order = sorted(routes, key=lambda r: 0 if any(i.kind == "tee" for i in r.inline) else 1)
    tees = {}
    for r in order:
        _route(r, tees)
        for i in r.inline:
            if i.kind == "tee":
                tees[i.name] = (i.position, np.array(i.branch, float), r)
    return routes


def _end(ref, line, inline, where, tees, route):
    """Resolve a line's start or end to a point and the direction the line leaves it."""
    kind, _, name = ref.partition(":") if ":" in ref else ("nozzle", None, ref)
    if kind == "nozzle":
        n = D.nozzle(name)
        return End("nozzle", name, np.array(n.at, float), np.array(n.direction, float))
    if kind == "bl":
        point, inward = D.BATTERY_LIMITS[name]
        return End("bl", name, np.array(point, float), np.array(inward, float))
    if kind == "cap":
        point, facing = D.CAPS[name]
        z = D.TIERS[route.tier] + od(line.dn) / 2 if point[2] is None else point[2]
        y = route.lane if point[1] is None else point[1]
        return End("cap", name, np.array([point[0], y, z]), -np.array(facing, float))
    if kind == "cv":
        centre, flow, _ = D.CONTROL_VALVES[name]
        half = valve_length(line.dn) / 2
        flow = np.array(flow, float)
        if where == "end":    # the line arrives at the valve's inlet
            return End("cv", name, np.array(centre) - flow * half, -flow)
        return End("cv", name, np.array(centre) + flow * half, flow)
    if kind == "tee":
        position, branch, header = tees[name]
        reach = 0.5 * od(header.line.dn) + 0.15
        return End("tee", name, position + branch * reach, branch)
    if kind == "psv":
        nz = D.nozzle(D.RELIEF_VALVES[name])
        return End("psv", name, None, None)   # resolved once the direction to the target is known
    raise ValueError(ref)


def _psv(name, towards):
    nz = D.nozzle(D.RELIEF_VALVES[name])
    d = np.array(towards, float) - np.array(nz.at, float)
    d[2] = 0
    axis = np.array([np.sign(d[0]), 0, 0]) if abs(d[0]) > abs(d[1]) else np.array([0, np.sign(d[1]), 0])
    outlet = np.array(nz.at, float) + np.array([0, 0, 0.4]) + axis * 0.25
    return outlet, axis


def _route(r: Route, tees):
    line = r.line
    start = _end(line.start, line, r.inline, "start", tees, r)
    end = _end(line.end, line, r.inline, "end", tees, r)
    if start.kind == "psv":
        target = end.point if end.point is not None else start.point
        start.point, start.outward = _psv(start.ref, target)
    a_len = _approach(line.dn, r.inline, "start")
    b_len = _approach(line.dn, r.inline, "end")
    a = start.point + start.outward * a_len
    b = end.point + end.outward * b_len
    if line.via.startswith("direct@"):
        spec = line.via[len("direct@"):]
        z, _, order = spec.partition(":")
        pts = _manhattan(a, b, float(z), order or "xy")
    else:
        tier_z = D.TIERS[r.tier] + od(line.dn) / 2
        cross = D.TIERS[r.tier] - CROSS_BELOW
        y = r.lane
        pts = [a, [a[0], a[1], cross], [a[0], y, cross], [a[0], y, tier_z], [b[0], y, tier_z], [b[0], y, cross],
               [b[0], b[1], cross], b]
        if start.kind == "cap":
            pts = [a, [b[0], y, tier_z], [b[0], y, cross], [b[0], b[1], cross], b]
        if end.kind == "cap":
            pts = [a, [a[0], a[1], cross], [a[0], y, cross], [a[0], y, tier_z], b]
    r.points = _simplify([start.point] + [np.array(p, float) for p in pts] + [end.point])
    r.start, r.end = start, end
    # Place what's along the line: valves at the ends, tees where the run passes x = …, instruments mid-way.
    legs = list(zip(r.points, r.points[1:]))
    offset = {"start": 0.1, "end": 0.1}
    for i in r.inline:
        if i.at in ("start", "end"):
            p, q = legs[0] if i.at == "start" else (legs[-1][1], legs[-1][0])
            axis = _unit(q - p)
            length = valve_length(line.dn)
            i.position = p + axis * (offset[i.at] + length / 2)
            i.axis = axis if i.at == "start" else -axis
            offset[i.at] += length
        elif i.at.startswith("x="):
            x = float(i.at[2:])
            for p, q in legs:
                if abs(p[1] - q[1]) < 1e-6 and abs(p[2] - q[2]) < 1e-6 and min(p[0], q[0]) < x < max(p[0], q[0]):
                    i.position, i.axis = np.array([x, p[1], p[2]]), _unit(q - p)
                    break
            else:
                raise ValueError(f"{line.number}: no run along x passes x = {x} for {i.name}")
        elif i.at == "mid":
            p, q = max(legs, key=lambda l: np.linalg.norm(l[1] - l[0]))
            i.position, i.axis = (p + q) / 2, _unit(q - p)


def check(routes):
    """Every leg long enough for its bends and what's on it; returns a list of problems."""
    problems = []
    for r in routes:
        R = bend_radius(r.line.dn)
        legs = list(zip(r.points, r.points[1:]))
        for k, (p, q) in enumerate(legs):
            need = (R if k > 0 else 0) + (R if k < len(legs) - 1 else 0)
            for where_, first in (("start", k == 0), ("end", k == len(legs) - 1)):
                if first:
                    need += sum(valve_length(r.line.dn) for i in r.inline if i.at == where_ and i.kind not in ("tee", "inst")) + (0.1 if any(i.at == where_ and i.kind not in ("tee", "inst") for i in r.inline) else 0)
            for i in r.inline:   # a tee needs its own length clear of the bends
                if i.kind == "tee" and i.position is not None:
                    t = np.dot(i.position - p, _unit(q - p))
                    if np.linalg.norm(i.position - (p + _unit(q - p) * t)) < 1e-6 and 0 <= t <= np.linalg.norm(q - p):
                        half = 0.5 * od(r.line.dn) + 0.15
                        if (k > 0 and t - half < R) or (k < len(legs) - 1 and np.linalg.norm(q - p) - t - half < R):
                            problems.append(f"{r.line.number}: {i.name} overlaps a bend")
            if np.linalg.norm(q - p) < need + 0.02:
                problems.append(f"{r.line.number}: leg {k} is {np.linalg.norm(q - p):.2f} m, needs {need:.2f}")
    return problems


if __name__ == "__main__":
    routes = route_all()
    for p in check(routes):
        print(p)
    print(len(routes), "lines")
