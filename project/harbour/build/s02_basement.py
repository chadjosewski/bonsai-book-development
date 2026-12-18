"""ARC, step 2: the basement (BRIEF.md §§ 3, 4).

A waterproof concrete box under Building A and the yard, 48.0 × 32.0 m: the RF-400 raft with
its top at B1, BW-300 walls all round with their outer face on the outline, the SL-250 ground
floor slab and yard podium on top, and the B1 columns: on the grid outside the cores, edge
columns flush with the basement walls, plus the podium's row under the yard; and the car park's
two ramps (design/b1-ramp.md), each three flights aggregated into an IfcRamp, through an opening
in the east wall into an open cut. Chapter 48 works through the same in Bonsai.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.aggregate
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import definitions as D
import kit

CHECKPOINT = "ARC-02-basement"


def build(model):
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for spec in D.TYPES:
        if spec.step == 2:
            kit.make_type(model, spec, made)
    b1 = kit.storey(model, "B1")
    ground = kit.storey(model, "Ground floor")
    length, depth = D.BASEMENT
    outline = [(0.0, 0.0), (length, 0.0), (length, depth), (0.0, depth)]

    kit.slab(model, "RF-400", b1, outline, name="B1 raft")
    # The walls stop at the underside of the slabs above, as Extend To Underside leaves them.
    wall_height = ground.Elevation - b1.Elevation - D.thickness("SL-250")
    walls = [kit.wall(model, "BW-300", b1, outline[i], outline[(i + 1) % 4], wall_height,
                      name=f"B1 basement wall {side}")
             for i, side in enumerate(["south", "east", "north", "west"])]
    kit.close_loop(model, walls, wall_height)

    # Ground floor slab over Building A and the podium over the yard, both hanging below ±0.00.
    kit.slab(model, "SL-250", ground, [(0.0, 0.0), (length, 0.0), (length, D.FOOTPRINT_A[1]), (0.0, D.FOOTPRINT_A[1])],
             name="Ground floor slab")
    kit.slab(model, "SL-250", ground, [(0.0, D.FOOTPRINT_A[1]), (length, D.FOOTPRINT_A[1]), (length, depth), (0.0, depth)],
             name="Yard podium")

    height = ground.Elevation - b1.Elevation - D.thickness("SL-250")
    for x_tag, x in D.GRID_X.items():
        rows = [(y_tag, y) for y_tag, y in D.GRID_Y.items()] + [("", D.BASEMENT_COLUMN_ROW)]
        for y_tag, y in rows:
            tag = f"{x_tag}/{y_tag}" if y_tag else f"{x_tag}/{D.BASEMENT_COLUMN_ROW:g}"
            if tag in D.core_intersections():
                continue
            if not y_tag and x >= D.RAMP_WALL_X0:      # the wall between the ramps carries the podium here
                continue
            cx, cy = _basement_position(x_tag, x, y_tag, y)
            kit.column(model, "CO-400", b1, cx, cy, height, name=f"B1 column {tag}")
    _ramps(model, b1, walls[1], height)
    return model


def _ramps(model, b1, east_wall, height):
    """Two ramps side by side, each a sag, a main flight and a crest flight aggregated into an
    IfcRamp; the wall between them; the open cut's walls; the opening in the east wall."""
    profile = D.ramp_profile()
    length = D.BASEMENT[0]
    parts = [("sag", D.RAMP_GRADIENT / 2), ("main", D.RAMP_GRADIENT), ("crest", D.RAMP_GRADIENT / 2)]
    for name, (south, north), predefined in [("Inbound ramp", D.RAMP_IN, "STRAIGHT_RUN_RAMP"),
                                             ("Outbound ramp", D.RAMP_OUT, "STRAIGHT_RUN_RAMP")]:
        ramp = ifcopenshell.api.root.create_entity(model, ifc_class="IfcRamp", name=name, predefined_type=predefined)
        ifcopenshell.api.spatial.assign_container(model, products=[ramp], relating_structure=b1)
        kit.place(model, ramp, profile[0][0], north, profile[0][1])
        flights = []
        for (part, gradient), (x0, z0), (x1, _) in zip(parts, profile, profile[1:]):
            flights.append(kit.ramp_flight(model, "RP-250", b1, (x0, north, z0), x1 - x0, north - south, gradient,
                                           name=f"{name} {part}"))
        ifcopenshell.api.aggregate.assign_object(model, products=flights, relating_object=ramp)

    top = profile[-1][0]
    z_wall = -D.PODIUM_SLAB - D.RAMP_CLEAR               # the ramps' level at the east wall
    base = z_wall - D.thickness("RP-250") - 0.15         # the open cut's walls stand on footings below the ramps
    cut_height = D.RAMP_GUARD - base
    w = D.thickness("BW-300")
    kit.wall(model, "BW-300", b1, (D.RAMP_WALL_X0, D.RAMP_DIVIDER[0]), (length, D.RAMP_DIVIDER[0]), height,
             name="B1 ramp wall")
    kit.wall(model, "BW-300", b1, (length, D.RAMP_DIVIDER[0]), (top, D.RAMP_DIVIDER[0]), cut_height, z=base,
             name="Ramp cut wall middle")
    kit.wall(model, "BW-300", b1, (top, D.BASEMENT[1]), (length, D.BASEMENT[1]), cut_height, z=base,
             name="Ramp cut wall north")
    kit.wall(model, "BW-300", b1, (length, D.RAMP_OUT[0] - w), (top, D.RAMP_OUT[0] - w), cut_height, z=base,
             name="Ramp cut wall south")
    kit.void(model, east_wall, [(length - w - 0.05, D.RAMP_OUT[0]), (length + 0.05, D.RAMP_OUT[0]),
                                (length + 0.05, D.RAMP_IN[1]), (length - w - 0.05, D.RAMP_IN[1])],
             z_wall - D.thickness("RP-250"), -D.PODIUM_SLAB + 0.01, name="Ramp opening")


def _basement_position(x_tag, x, y_tag, y):
    """Edge columns stand flush with the basement wall's inner face; grid D is inside the basement."""
    inset = D.thickness("BW-300") + D.COLUMN[0] / 2
    if x_tag == "1":
        x += inset
    elif x_tag == "7":
        x -= inset
    if y_tag == "A":
        y += inset
    return x, y
