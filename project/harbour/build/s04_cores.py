"""ARC, step 4: the two cores (BRIEF.md § 3).

Each core fills one bay north of the corridor, between grid C and the north façade, from the
basement to the highest storey it serves: CW-250 walls (a closed box in the basement, three
walls against the façade above), a lift shaft against the façade, a dog-leg stair per storey
(two flights and a half landing, aggregated into an IfcStair) and the openings it needs in the
slabs: the stairwell where the stair arrives, the shaft through every floor it passes. The east
core rises through the roof into a housing for the stair and the lift. Chapter 49 (cores, lifts
and vertical circulation) builds the same in Bonsai.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.aggregate
import ifcopenshell.api.root
import ifcopenshell.api.spatial

import definitions as D
import kit

CHECKPOINT = "ARC-04-cores"


def build(model):
    # The landings' type, which Chapter 50 makes: a slab type whose predefined type is LANDING.
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for spec in D.TYPES:
        if spec.step == 4:
            kit.make_type(model, spec, made)
    names = [s.name for s in D.STOREYS_A]
    façade = D.thickness("EW-385")
    w = D.CORE_WALL
    for core, (first, second) in D.CORE_BAYS.items():
        short = core.split()[0]                                  # "West", "East"
        xa, xb = D.GRID_X[first], D.GRID_X[second]
        ya = D.GRID_Y["C"]
        y_inner = D.GRID_Y["D"] - façade                          # the façade's inner face
        x0, x1, y0 = xa + w, xb - w, ya + w                       # the core's inside
        top = names.index(D.CORE_TOPS[core])
        storeys = D.STOREYS_A[:top + 1]
        for index, spec in enumerate(storeys):
            container = kit.storey(model, spec.name)
            roof = spec.height is None
            above = None if roof else storeys[index + 1] if index + 1 < len(storeys) else D.STOREYS_A[top + 1]
            if roof:
                height = D.CORE_WALL_TOP
            else:
                height = spec.height - D.thickness("RS-280" if above.height is None else "SL-250")

            # Core walls, drawn clockwise from the core's south-west corner with their layers
            # flipped to the inside (DirectionSense NEGATIVE), as Chapter 50 draws them from
            # the grid intersection. In the basement the core is a closed box; above, its north
            # side is the façade, which rises through the roof as the housing's north wall (step 5).
            closed = spec.name == "B1"
            y_top = y_inner + w if closed else y_inner
            corners = [(xa, ya), (xa, y_top), (xb, y_top), (xb, ya)]
            sides = ["west", "north", "east"] if closed else ["west", "east"]
            if closed:
                corners.append((xa, ya))
                sides.append("south")
                segments = list(zip(corners, corners[1:]))
            else:
                # Above ground there's no north wall: the west wall, then the east wall and the
                # south wall as one polyline from the east wall's north end.
                corners = [(xa, ya), (xa, y_top), (xb, y_top), (xb, ya), (xa, ya)]
                segments = [(corners[0], corners[1]), (corners[2], corners[3]), (corners[3], corners[4])]
                sides = ["west", "east", "south"]
            walls = [kit.wall(model, "CW-250", container, a, b, height, name=f"{short} core wall {side}",
                              direction_sense="NEGATIVE") for (a, b), side in zip(segments, sides)]
            pairs = list(zip(walls, walls[1:] + [walls[0]])) if closed else [(walls[1], walls[2]), (walls[2], walls[0])]
            for a, b in pairs:
                kit.join(model, a, b)
            kit.regenerate(model, walls, height)

            # The lift shaft in the north-east corner of the core.
            sx, sy = x1 - D.LIFT_SHAFT, y_inner - D.LIFT_SHAFT
            kit.wall(model, "CW-250", container, (x1, sy), (sx - w, sy), height, name=f"{short} lift shaft wall south")
            kit.wall(model, "CW-250", container, (sx, sy), (sx, y_inner), height, name=f"{short} lift shaft wall west")

            if not roof and index + 1 < len(storeys):
                _stair(model, container, spec, short, x0, y0, y_inner)

        # Openings: the stairwell in each slab a stair arrives at, the shaft through every slab.
        run = y_inner - y0
        for index, spec in enumerate(storeys[1:], start=1):
            below = storeys[index - 1]
            *_, going, landing = D.stair_geometry(below.height, run)
            host = _slab(model, spec)
            # From the arriving flight's last going to the façade, half landing included.
            south = y0 + landing - going
            kit.void(model, host, [(x0, south), (x0 + D.STAIR_WIDTH, south),
                                   (x0 + D.STAIR_WIDTH, y_inner), (x0, y_inner)],
                     spec.elevation - 0.5, spec.elevation + 0.1, name=f"{short} core stairwell")
            kit.void(model, host, [(x1 - D.LIFT_SHAFT, y_inner - D.LIFT_SHAFT), (x1, y_inner - D.LIFT_SHAFT),
                                   (x1, y_inner), (x1 - D.LIFT_SHAFT, y_inner)],
                     spec.elevation - 0.5, spec.elevation + 0.1, name=f"{short} core lift shaft")
        if storeys[-1].height is None:                       # the east core's housing on the roof
            roof = storeys[-1]
            kit.slab(model, "RS-280", kit.storey(model, roof.name),
                     [(xa, ya), (xb, ya), (xb, D.GRID_Y["D"]), (xa, D.GRID_Y["D"])],
                     name=f"{short} core housing roof", z=roof.elevation + D.CORE_WALL_TOP + D.thickness("RS-280"))

        lift = ifcopenshell.api.root.create_entity(model, ifc_class="IfcTransportElement", name=f"{short} core lift",
                                                   predefined_type="ELEVATOR")
        ifcopenshell.api.spatial.assign_container(model, products=[lift], relating_structure=kit.storey(model, "B1"))
        # A 2.1 × 1.6 × 2.3 m car standing in the shaft at the bottom stop, its origin at its
        # centre: Chapter 50 makes it from a cube.
        kit.place(model, lift, x1 - D.LIFT_SHAFT / 2, y_inner - D.LIFT_SHAFT + 1.25, D.STOREYS_A[0].elevation + 1.15)
        body = kit.extrusion(model, [(-1.05, -0.8), (1.05, -0.8), (1.05, 0.8), (-1.05, 0.8)], 2.3,
                             position=model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, -1.15)), None, None))
        ifcopenshell.api.geometry.assign_representation(model, product=lift, representation=body)
        # Contained in B1, its bottom stop; referenced in every other storey it serves.
        for served in storeys[1:]:
            ifcopenshell.api.spatial.reference_structure(model, products=[lift], relating_structure=kit.storey(model, served.name))
    return model


def _slab(model, spec):
    name = f"{spec.name} roof slab" if spec.height is None else (
        "Ground floor slab" if spec.name == "Ground floor" else f"{spec.name} slab")
    return kit.by_name(model, "IfcSlab", name)


def _stair(model, container, spec, short, x0, y0, y_inner):
    """A dog-leg stair from this storey to the next: up northwards on the west, a half landing
    against the façade, back southwards on the east."""
    import ifcopenshell.api.geometry
    risers, riser, going, landing = D.stair_geometry(spec.height, y_inner - y0)
    half = risers // 2
    stair = ifcopenshell.api.root.create_entity(model, ifc_class="IfcStair", name=f"{short} core stair {spec.name}",
                                                predefined_type="HALF_TURN_STAIR")
    ifcopenshell.api.spatial.assign_container(model, products=[stair], relating_structure=container)
    # Bonsai's Add Aggregate puts the stair at the 3D cursor; Chapter 50 snaps it to the first
    # flight's origin, its right-hand corner at the foot.
    kit.place(model, stair, x0 + D.FLIGHT_WIDTH, y0 + landing - going, spec.elevation)
    # Each flight ends with a going level with the landing or floor it arrives at (Chapter 50),
    # so the first starts one going before the floor landing ends.
    up = kit.flight(model, container, f"{short} core flight {spec.name} 1", x0, y0 + landing - going, +1,
                    D.FLIGHT_WIDTH, half, riser, going)
    down = kit.flight(model, container, f"{short} core flight {spec.name} 2", x0 + D.STAIR_WIDTH, y_inner - landing, -1,
                      D.FLIGHT_WIDTH, half, riser, going, z=spec.elevation + half * riser)
    rest = kit.slab(model, "LD-250", container, [(x0, y_inner - landing), (x0 + D.STAIR_WIDTH, y_inner - landing),
                                                (x0 + D.STAIR_WIDTH, y_inner), (x0, y_inner)],
                    name=f"{short} core half landing {spec.name}", z=spec.elevation + half * riser)
    ifcopenshell.api.aggregate.assign_object(model, products=[up, down, rest], relating_object=stair)
