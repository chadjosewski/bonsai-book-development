"""ARC, step 5: Building A's envelope (BRIEF.md § 5).

EW-385 ETICS walls on the north façade, on the east and west façades beyond grid B, and on the
whole south façade of levels 4 and 5, from each floor to the underside of the slab above, their
outer face on the grid; the roof parapet; and the south curtain wall on the ground floor and
levels 1-3. The curtain wall is one IfcCurtainWall per storey, aggregating its mullions
(IfcMember, type MU-60x200) and glass (IfcPlate, type GL-40) on the 1.35 m module, made as the Member
and Plate Tools make them. It turns both corners and returns along
the east and west façades to grid B, and at the corners the two planes of glass meet without a
post. Chapter 80 scripts a curtain wall that turns a corner.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.aggregate
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type

import definitions as D
import kit

CHECKPOINT = "ARC-05-envelope"


def build(model):
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for spec in D.TYPES:
        if spec.step == 5:
            kit.make_type(model, spec, made)
    x1, y1 = D.FOOTPRINT_A
    yb = D.GRID_Y[D.CURTAIN_WALL_RETURN_TO]
    storeys = D.STOREYS_A[1:]                         # ground floor to roof
    for spec, above in zip(storeys, storeys[1:]):
        container = kit.storey(model, spec.name)
        height = spec.height - D.thickness("RS-280" if above.height is None else "SL-250")
        if spec.name in D.CURTAIN_WALL_FLOORS:
            # East (from grid B), north, west (to grid B): a U joined at the north corners.
            runs = [((x1, yb), (x1, y1), "east"), ((x1, y1), (0.0, y1), "north"), ((0.0, y1), (0.0, yb), "west")]
        else:
            runs = [((0.0, 0.0), (x1, 0.0), "south"), ((x1, 0.0), (x1, y1), "east"),
                    ((x1, y1), (0.0, y1), "north"), ((0.0, y1), (0.0, 0.0), "west")]
        walls = [kit.wall(model, "EW-385", container, a, b, height, name=f"{spec.name} external wall {side}")
                 for a, b, side in runs]
        closed = len(walls) == 4
        for a, b in zip(walls, walls[1:] + ([walls[0]] if closed else [])):
            kit.join(model, a, b)
        kit.regenerate(model, walls, height)
        if spec.name in D.CURTAIN_WALL_FLOORS:
            # Unitised panels run past the slab edge; the top storey's stop under level 4's slab.
            top = above.elevation - (D.thickness("SL-250") if above.name not in D.CURTAIN_WALL_FLOORS else 0.0)
            _curtain_wall(model, container, spec, top - spec.elevation)

    # The parapet runs round the roof; where the east core rises through it, the north façade
    # carries on up as the core housing's north wall.
    roof = kit.storey(model, "Roof")
    first, second = D.CORE_BAYS["East core"]
    xa, xb = D.GRID_X[first], D.GRID_X[second]
    runs = [((0.0, 0.0), (x1, 0.0), "Parapet south", D.PARAPET),
            ((x1, 0.0), (x1, y1), "Parapet east", D.PARAPET),
            ((x1, y1), (xb, y1), "Parapet north east", D.PARAPET),
            ((xb, y1), (xa, y1), "East core housing wall north", D.CORE_WALL_TOP),
            ((xa, y1), (0.0, y1), "Parapet north west", D.PARAPET),
            ((0.0, y1), (0.0, 0.0), "Parapet west", D.PARAPET)]
    walls = [kit.wall(model, "EW-385", roof, a, b, height, name=name) for a, b, name, height in runs]
    for a, b in zip(walls, walls[1:] + walls[:1]):
        kit.join(model, a, b)
    for wall, (*_, height) in zip(walls, runs):
        kit.regenerate(model, [wall], height)
    return model


def _curtain_wall(model, container, spec, height):
    """One storey of the south curtain wall: west return, south run, east return."""
    x1 = D.FOOTPRINT_A[0]
    yb = D.GRID_Y[D.CURTAIN_WALL_RETURN_TO]
    d, half = D.CURTAIN_WALL_DEPTH, D.CURTAIN_WALL_DEPTH / 2
    wall_type = kit.element_type(model, "CWP-1350")
    curtain_wall = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCurtainWall",
                                                       name=f"{spec.name} curtain wall south")
    ifcopenshell.api.type.assign_type(model, related_objects=[curtain_wall], relating_type=wall_type)
    ifcopenshell.api.spatial.assign_container(model, products=[curtain_wall], relating_structure=container)
    kit.place(model, curtain_wall, 0.0, 0.0, spec.elevation)
    parts = []
    # Each run along its glass line, half the depth inside the grid; the corners at
    # (half, half) and (x1 - half, half) are where two planes of glass meet.
    runs = [("west", (half, yb), (half, half), False, True),
            ("south", (half, half), (x1 - half, half), True, True),
            ("east", (x1 - half, half), (x1 - half, yb), True, False)]
    g, w, h, t = D.GLASS / 2, D.MULLION[0] / 2, D.MULLION[1] / 2, D.MULLION[0]
    for side, start, end, corner_at_start, corner_at_end in runs:
        length = abs(end[0] - start[0]) + abs(end[1] - start[1])
        direction = ((end[0] - start[0]) / length, (end[1] - start[1]) / length)
        returns = side != "south"
        widths = D.curtain_wall_panels(length + (half if corner_at_start else 0) + (half if corner_at_end else 0))
        # Joints set out from the outer corner, so the run's own coordinates start `half` in.
        joints, at = [], -(half if corner_at_start else 0.0)
        for width in widths:
            joints.append((at, at + width))
            at += width
        for i, (a, b) in enumerate(joints):
            a, b = max(a, 0.0), min(b, length)
            # At a glazed corner the return's glass runs through to the outer face and the south
            # glass stops against it; elsewhere glass stops at the mullions' faces.
            first, last = i == 0, i == len(joints) - 1
            if first:
                a = (-g if returns else g) if corner_at_start else 2 * w     # corner, or the end mullion
            else:
                a += w
            if last:
                b = (length + g if returns else length - g) if corner_at_end else length - 2 * w
            else:
                b -= w
            parts.append(_plate(model, container, spec, start, direction, a, b, t, height - t, f"{side} {i + 1}"))
            if i > 0:
                parts.append(_mullion(model, container, spec, start, direction, joints[i][0], t, height - t, f"{side} {i}"))
        if not corner_at_end:                            # the run ends against the ETICS wall
            parts.append(_mullion(model, container, spec, start, direction, length - w, t, height - t, f"{side} end"))
        if not corner_at_start:
            parts.append(_mullion(model, container, spec, start, direction, w, t, height - t, f"{side} start"))
        # Transoms top and bottom: the returns' run through the corner, the south one stops
        # against them.
        a = (-h if returns else h) if corner_at_start else 0.0
        b = (length + h if returns else length - h) if corner_at_end else length
        for z, label in [(0.0, "bottom"), (height - t, "top")]:
            parts.append(_transom(model, container, spec, start, direction, a, b, z, f"{side} {label}"))
    ifcopenshell.api.aggregate.assign_object(model, products=parts, relating_object=curtain_wall)
    pset = ifcopenshell.api.pset.add_pset(model, product=curtain_wall, name="Pset_CurtainWallCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": True})
    return curtain_wall


def _frame(model, container, spec, start, direction, along):
    """A placement on the run: local x along the run, y into the building, at `along`."""
    return (start[0] + direction[0] * along, start[1] + direction[1] * along)


def _span(start, direction, a, b):
    """The span from `a` to `b` along a run, in plan: its lower corner and its length."""
    p, q = _frame(None, None, None, start, direction, a), _frame(None, None, None, start, direction, b)
    return (min(p[0], q[0]), min(p[1], q[1])), abs(b - a)


def _plate(model, container, spec, start, direction, a, b, bottom, top, label):
    """Glass from `a` to `b` along the run, standing on the glass line, as the Plate Tool draws it:
    a flat outline turned upright. South: Rotation X 90, its layer building south from the glass
    line's inner face. East or west: also Rotation Z 90, its layer building east."""
    (x, y), width = _span(start, direction, a, b)
    g = D.GLASS / 2
    if direction[1] == 0:
        origin, rotation = (x, y + g, spec.elevation + bottom), (90, 0, 0)
    else:
        origin, rotation = (x - g, y, spec.elevation + bottom), (90, 0, 90)
    return kit.plate(model, "GL-40", container, origin, rotation, width, top - bottom, name=f"{spec.name} glass {label}")


def _mullion(model, container, spec, start, direction, along, bottom, top, label):
    """An upright MU-60x200, centred on the glass line: 60 mm across the façade, 200 mm deep."""
    x, y = _frame(model, container, spec, start, direction, along)
    rotation = (0, 0, 0) if direction[1] == 0 else (0, 0, 90)
    return kit.member(model, "MU-60x200", container, (x, y, spec.elevation + bottom), rotation, top - bottom,
                      name=f"{spec.name} mullion {label}")


def _transom(model, container, spec, start, direction, a, b, z, label):
    """A horizontal MU-60x200 from `a` to `b` along the run, its underside at `z`."""
    (x, y), length = _span(start, direction, a, b)
    rotation = (0, 90, 0) if direction[1] == 0 else (0, 90, 90)
    return kit.member(model, "MU-60x200", container, (x, y, spec.elevation + z + D.MULLION[0] / 2), rotation, length,
                      name=f"{spec.name} transom {label}")
