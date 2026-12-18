"""ARC, step 3: Building A's floors and frame (BRIEF.md §§ 3, 4).

SL-250 floor slabs on levels 1-5 and the RS-280 roof slab, over the whole footprint (the cores'
openings come with the cores); on every storey from the ground floor up, CO-400 columns at the
grid intersections outside the cores, from the floor to the underside of the slab above, edge
columns inside the façade; none at 4/A and 4/B on the ground floor, where the double-width shop
is; and the two TB-600x900 transfer beams under level 1 that carry those columns' loads.

The structural engineer's model (STR) has the same frame as load-bearing elements; the
architect keeps it here to plan around.

Licence: GPL-3.0-or-later.
"""
import definitions as D
import kit

CHECKPOINT = "ARC-03-frame"


def build(model):
    footprint = [(0.0, 0.0), (D.FOOTPRINT_A[0], 0.0), D.FOOTPRINT_A, (0.0, D.FOOTPRINT_A[1])]
    # Where the curtain wall wraps the south-west and south-east corners, the slabs stop at its
    # inner face, so the unitised panels pass in front of the slab edges.
    d, x1, y1 = D.CURTAIN_WALL_DEPTH, D.FOOTPRINT_A[0], D.FOOTPRINT_A[1]
    behind_curtain_wall = [(d, d), (x1 - d, d), (x1 - d, D.GRID_Y[D.CURTAIN_WALL_RETURN_TO]),
                           (x1, D.GRID_Y[D.CURTAIN_WALL_RETURN_TO]), (x1, y1), (0.0, y1),
                           (0.0, D.GRID_Y[D.CURTAIN_WALL_RETURN_TO]), (d, D.GRID_Y[D.CURTAIN_WALL_RETURN_TO])]
    storeys = D.STOREYS_A[1:]                      # ground floor to roof; the basement is step 2's
    for spec in storeys[1:]:
        roof = spec.height is None
        outline = behind_curtain_wall if spec.name in D.CURTAIN_WALL_FLOORS else footprint
        kit.slab(model, "RS-280" if roof else "SL-250", kit.storey(model, spec.name), outline,
                 name=f"{spec.name} {'roof slab' if roof else 'slab'}")

    wall = D.thickness("EW-385")
    for spec, above in zip(storeys, storeys[1:]):
        container = kit.storey(model, spec.name)
        slab_above = D.thickness("RS-280" if above.height is None else "SL-250")
        height = spec.height - slab_above
        for tag in D.columns_a():
            if spec.name == "Ground floor" and tag in D.NO_COLUMNS_AT:
                continue
            x, y = D.column_position(tag, wall)
            kit.column(model, "CO-400", container, x, y, height, name=f"{spec.name} column {tag}")

    # The transfer beams hang under level 1 along grids A and B, from grid 3 to grid 5, their
    # top at the slab's underside. On grid A the beam lines up with the edge columns.
    ground = kit.storey(model, "Ground floor")
    level_1 = kit.storey(model, "Level 1")
    top = level_1.Elevation - D.thickness("SL-250")
    for line, first, last in D.TRANSFER_BEAMS:
        y = D.column_position(f"{first}/{line}", wall)[1]
        half = D.COLUMN[0] / 2                  # between the faces of the columns it frames into
        kit.beam(model, "TB-600x900", ground, (D.GRID_X[first] + half, y), (D.GRID_X[last] - half, y), top,
                 name=f"Transfer beam {line} {first}-{last}")
    return model
