"""ARC, step 7: Building A's interiors, balconies and railings (BRIEF.md § 3 and § 5).

On each floor from the ground floor to level 5: IW-100 partitions and the doors in them, laid out
on grid lines and built up to the columns, and the spaces they bound: the shops, lobbies and
back-of-house rooms on the ground floor, the two office tenancies and their shared lobby on
levels 1-3, and six apartments and their corridor on each of levels 4 and 5. Each core gets a
space on every storey it serves. On levels 4 and 5 the south façade gets a precast balcony per
apartment, in front of its living room and clear of its neighbours, the end apartments' wrapping
the corners to grid B, each with a steel balustrade of upright bars; the French windows that open
onto no balcony get a guard rail of the same bars in the opening (bar_railings.py).

Where two partitions meet, the junction is recorded as a join (Chapter 47).

Chapter 47 works through it.

Licence: GPL-3.0-or-later.
"""
import itertools

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box

import ifcopenshell.api.aggregate
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.util.placement

import bar_railings
import definitions as D
import kit
import s06_openings as openings

CHECKPOINT = "ARC-07-interiors"
MIN_PIECE = 0.30                         # shorter lengths of partition aren't built (Chapter 47)

PARTITION_DOOR = ("SINGLE_SWING_LEFT",
                  dict(openings._DOOR, lining_depth=D.PARTITION, lining_thickness=0.05, lining_offset=0.0,
                       lining_to_panel_offset_x=0.025, lining_to_panel_offset_y=0.025,
                       casing_thickness=0.075, casing_depth=0.005),
                  {"panel_depth": 0.04, "panel_width_ratio": 1.0}, False)


PLANTED_BALCONY_SPACES = ["Level 5"]         # Chapter 56 finds and fixes them


def build(model):
    door_type = openings._door_type(model, "DP-100-210", *PARTITION_DOOR)
    maps = {}
    names = [s.name for s in D.STOREYS_A]
    for index, spec in enumerate(D.STOREYS_A):
        if spec.name not in D.PLAN_OF:
            continue
        plan = D.PLANS[D.PLAN_OF[spec.name]]
        container = kit.storey(model, spec.name)
        above = D.STOREYS_A[index + 1]
        height = spec.height - D.thickness("RS-280" if above.height is None else "SL-250")
        cores = [(core, bay) for core, bay in D.CORE_BAYS.items() if index <= names.index(D.CORE_TOPS[core])]
        floor = _floor(spec.name, cores)
        columns = _columns(model, container)

        # Partitions, in lengths between the columns.
        pieces, built = {}, shapely.Polygon()
        for name, start, end, offset in plan["partitions"]:
            pieces[name] = _partition(model, container, floor.difference(built), columns, name, start, end, offset, height)
            built = shapely.union_all([built] + [line.buffer(D.PARTITION / 2, cap_style="flat") for _, line in pieces[name]])
        _join_partitions(model, [piece for p in pieces.values() for piece in p])
        number = 0
        for name, centre in plan["doors"]:
            wall = next(w for w, line in pieces[name] if line.distance(shapely.Point(centre)) < 1e-6)
            number += 1
            openings._fill(model, container, wall, door_type, maps, centre, f"{spec.name} door {number}")

        # Spaces: each rectangle, less the cores, walls, partitions.
        walls = shapely.union_all([line.buffer(D.PARTITION / 2, cap_style="flat") for p in pieces.values() for _, line in p])
        code = f"{index - 1:02d}"
        for n, (long_name, rect, minus) in enumerate(plan["spaces"], start=1):
            area = box(*rect).intersection(floor).difference(walls)
            for other in minus:
                area = area.difference(box(*other))
            area = max(getattr(area, "geoms", [area]), key=lambda g: g.area)
            if spec.name in PLANTED_BALCONY_SPACES and long_name in D.BALCONIES and long_name.startswith("4-room"):
                # The planted problem (BRIEF.md § 11): on Level 5 the end apartments' spaces were drawn to the
                # balcony's outer edge, through the façade, so they measure about 150 m² against 120.
                area = shapely.union_all([box(*rect), shapely.Polygon(D.BALCONIES[long_name])]).difference(walls)
                area = max(getattr(area, "geoms", [area]), key=lambda g: g.area)
            _space(model, container, spec, f"{code}.{n:02d}", long_name, area, height)
        for n, (core, (first, second)) in enumerate(cores, start=len(plan["spaces"]) + 1):
            w = D.CORE_WALL
            inside = box(D.GRID_X[first] + w, D.GRID_Y["C"] + w, D.GRID_X[second] - w, D.GRID_Y["D"] - D.thickness("EW-385"))
            _space(model, container, spec, f"{code}.{n:02d}", core, inside, height)

        if D.PLAN_OF[spec.name] == "Apartments":
            _balconies(model, container, spec)
            _juliet_rails(model, container, spec)
    return model


def _floor(storey, cores):
    """The floor inside the external walls and the curtain wall, less the cores (with their walls)."""
    x1, y1 = D.FOOTPRINT_A
    e = D.thickness("EW-385")
    if storey in D.CURTAIN_WALL_FLOORS:
        c, yb = D.CURTAIN_WALL_DEPTH, D.GRID_Y[D.CURTAIN_WALL_RETURN_TO]
        floor = Polygon([(c, c), (x1 - c, c), (x1 - c, yb), (x1 - e, yb), (x1 - e, y1 - e), (e, y1 - e), (e, yb), (c, yb)])
    else:
        floor = box(e, e, x1 - e, y1 - e)
    for _, (first, second) in cores:
        floor = floor.difference(box(D.GRID_X[first], D.GRID_Y["C"], D.GRID_X[second], y1))
    return floor


def _columns(model, container):
    found = []
    for rel in container.ContainsElements:
        for e in rel.RelatedElements:
            if e.is_a("IfcColumn"):
                m = ifcopenshell.util.placement.get_local_placement(e.ObjectPlacement)
                a, b = D.COLUMN[0] / 2, D.COLUMN[1] / 2
                found.append(box(m[0, 3] - a, m[1, 3] - b, m[0, 3] + a, m[1, 3] + b))
    return shapely.union_all(found)


def _partition(model, container, floor, columns, name, start, end, offset, height):
    """An IW-100 partition centred `offset` off the line from `start` to `end`, cut to the floor and
    built up to the columns and the partitions already built (the plan lists through walls first):
    one wall per length between them, as each is drawn in Bonsai."""
    start, end = np.array(start, float), np.array(end, float)
    direction = (end - start) / np.linalg.norm(end - start)
    normal = np.array([-direction[1], direction[0]])                  # to the left: the layers' side
    shift = np.array([0.0, offset]) if abs(direction[0]) > 0.5 else np.array([offset, 0.0])
    line = LineString([start + shift, end + shift])
    strip = line.buffer(D.PARTITION / 2, cap_style="flat")
    kept = strip.intersection(floor).difference(columns)
    pieces = []
    for part in getattr(kept, "geoms", [kept]):
        if part.area < 1e-4:
            continue
        # The length of the line this piece covers.
        along = [float(np.dot(np.array(p) - start - shift, direction)) for p in part.exterior.coords]
        a, b = min(along), max(along)
        if b - a < MIN_PIECE:
            continue                    # a sliver between a column and the façade: the façade's closer fills it
        p0 = start + shift + direction * a - normal * D.PARTITION / 2
        p1 = start + shift + direction * b - normal * D.PARTITION / 2
        wall = kit.wall(model, "IW-100", container, tuple(p0), tuple(p1), height,
                        name=f"{container.Name} {name} {len(pieces) + 1}")
        pieces.append((wall, LineString([start + shift + direction * a, start + shift + direction * b])))
    return pieces


def _join_partitions(model, pieces):
    """Record where two partitions meet, as Chapter 47 has the reader do: a T (one's end on the
    other's side) as the through wall's ATPATH and the butting wall's end, as Shift+E records it; a
    corner (two ends) as end to end, as Shift+T does. The geometry is already cut to suit, so it
    isn't regenerated."""
    reach = D.PARTITION / 2 + 0.005
    for (a, la), (b, lb) in itertools.combinations(pieces, 2):
        if la.distance(lb) > reach:
            continue
        a_end = next((e for e, p in (("ATSTART", la.coords[0]), ("ATEND", la.coords[-1]))
                      if shapely.Point(p).distance(lb) <= reach), None)
        b_end = next((e for e, p in (("ATSTART", lb.coords[0]), ("ATEND", lb.coords[-1]))
                      if shapely.Point(p).distance(la) <= reach), None)
        if a_end and b_end:
            ifcopenshell.api.geometry.connect_path(model, relating_element=a, related_element=b,
                                                   relating_connection=a_end, related_connection=b_end)
        elif a_end or b_end:
            through, butting, end = (b, a, a_end) if a_end else (a, b, b_end)
            ifcopenshell.api.geometry.connect_path(model, relating_element=through, related_element=butting,
                                                   relating_connection="ATPATH", related_connection=end)


def _space(model, container, spec, name, long_name, area, height, start=None):
    space = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSpace", name=name, predefined_type="SPACE")
    space.LongName = long_name
    ifcopenshell.api.aggregate.assign_object(model, products=[space], relating_object=container)
    kit.place(model, space, 0.0, 0.0, spec.elevation)
    outline = shapely.geometry.polygon.orient(area.simplify(1e-6), 1.0)
    points = [(round(x, 6), round(y, 6)) for x, y in list(outline.exterior.coords)[:-1]]
    if start is not None:
        # GEOS may rotate a ring. Keep the setting-out corner used by the electrical plan.
        first = points.index(start)
        points = points[first:] + points[:first]
    body = kit.extrusion(model, points, height)
    ifcopenshell.api.geometry.assign_representation(model, product=space, representation=body)
    pset = ifcopenshell.api.pset.add_pset(model, product=space, name="Pset_SpaceCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": False})
    return space


# ---------------------------------------------------------------- balconies and railings

def _balconies(model, container, spec):
    top = spec.elevation - D.BALCONY_DROP
    for apartment, outline in D.BALCONIES.items():
        name = f"{spec.name} balcony {apartment.replace(' apartment', '')}"
        kit.slab(model, "BS-200", container, outline, name=name, z=top)
        bar_railings.railing(model, container, f"{name} balustrade", top, D.balcony_railing(apartment), D.GUARD_RAIL,
                             "BALUSTRADE")


def _juliet_rails(model, container, spec):
    """A guard rail in each French window that opens onto no balcony: on the north façade, in
    the bedroom bays of the south façade, and on the east and west façades beyond the corner
    balconies, just outside the frame."""
    x1, y1 = D.FOOTPRINT_A
    inset = D.WINDOW_SETBACK - 0.05                            # the rail's centre line, behind the outer face
    width = D.TYPES_BY_NAME["W-135-240"].size[0] - 0.02
    sill = D.TYPES_BY_NAME["W-135-240"].sill
    count = 0
    for side, type_name, c in D.window_positions(spec.name):
        if type_name != "W-135-240" or D.on_balcony(spec.name, side, c):
            continue
        h = width / 2
        path = {"north": [(c - h, y1 - inset), (c + h, y1 - inset)],
                "south": [(c - h, inset), (c + h, inset)],
                "east": [(x1 - inset, c - h), (x1 - inset, c + h)],
                "west": [(inset, c - h), (inset, c + h)]}[side]
        count += 1
        bar_railings.railing(model, container, f"{spec.name} guard rail {side} {count}", spec.elevation + sill, path,
                             D.GUARD_RAIL - sill, "GUARDRAIL")
