"""ARC, step 8: the warehouse as the survey found it (BRIEF.md § 3, Building B).

The 1928 warehouse before the refurbishment: brick walls 510 mm on the ground floor and 380 mm
above, the gables clipped under the roof; the timber first floor on steel beams and a middle
row of cast-iron columns; two brick cross walls; the concrete ground slab; seven timber trusses
under a clay-tiled roof; the arched windows and two boarded loading pairs; and the lean-to shed against the north wall.
Every element's Status is EXISTING. Chapter 45 works through it in Bonsai, and Chapter 46
marks what's demolished and adds what's new.

Licence: GPL-3.0-or-later.
"""
import math

import ifcopenshell.api.aggregate
import ifcopenshell.api.material
import ifcopenshell.api.root
import ifcopenshell.api.spatial

import arched_windows
import hall_entrances
import definitions as D
import kit
import s06_openings as openings

CHECKPOINT = "ARC-08-warehouse-existing"

WINDOWS = ("W-EX-160-280", "W-EX-160-300")


def build(model):
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for name, (category, description) in kit.MATERIALS_EXISTING.items():
        if name not in made:
            made[name] = ifcopenshell.api.material.add_material(model, name=name, category=category)
            made[name].Description = description
    for spec in D.TYPES:
        if spec.step == 8:
            kit.make_type(model, spec, made)
    arched_windows.expose_brick(model, made["Brick"])
    types = arched_windows.window_types(model, WINDOWS, existing=True)

    hall, gallery = kit.storey(model, "Market hall", "Building B"), kit.storey(model, "Gallery", "Building B")
    x0, y0 = D.ORIGIN_B
    x1, y1 = x0 + D.FOOTPRINT_B[0], y0 + D.FOOTPRINT_B[1]
    eaves, ridge = D.EAVES_B, D.RIDGE_B
    pitch = math.radians(D.roof_pitch_b())
    t_ground, t_first = D.WAREHOUSE_WALLS["Ground floor"], D.WAREHOUSE_WALLS["First floor"]
    first = gallery.Elevation
    existing = []

    # Brick walls: anticlockwise, outer faces on the footprint, layers inside.
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    sides = ["south", "east", "north", "west"]
    ground = [kit.wall(model, "MW-510", hall, a, b, first, name=f"Warehouse wall {side} ground floor")
              for a, b, side in zip(corners, corners[1:] + corners[:1], sides)]
    kit.close_loop(model, ground, first)
    upper_heights = {"south": eaves - first, "north": eaves - first, "east": ridge - first, "west": ridge - first}
    upper = [kit.wall(model, "MW-380", gallery, a, b, upper_heights[side], name=f"Warehouse wall {side} first floor")
             for a, b, side in zip(corners, corners[1:] + corners[:1], sides)]
    for i, wall in enumerate(upper):
        kit.join(model, wall, upper[(i + 1) % 4])
    for wall, side in zip(upper, sides):
        kit.regenerate(model, [wall], upper_heights[side])
    existing += ground + upper

    # The roof: two planes of clay tiles, their undersides through the eaves line on the outer
    # face, over seven trusses at the bay lines.
    overhang = 0.3
    slope = (D.FOOTPRINT_B[1] / 2 + overhang) / math.cos(pitch)
    z_edge = eaves - overhang * math.tan(pitch)
    degrees = D.roof_pitch_b()
    south_roof = kit.tilted_slab(model, "RT-60", gallery, (x0 - overhang, y0 - overhang, z_edge), (degrees, 0, 0),
                                 D.FOOTPRINT_B[0] + 2 * overhang, slope, name="Warehouse roof south")
    north_roof = kit.tilted_slab(model, "RT-60", gallery, (x1 + overhang, y1 + overhang, z_edge), (degrees, 0, 180),
                                 D.FOOTPRINT_B[0] + 2 * overhang, slope, name="Warehouse roof north")
    roof = ifcopenshell.api.root.create_entity(model, ifc_class="IfcRoof", name="Warehouse roof",
                                               predefined_type="GABLE_ROOF")
    ifcopenshell.api.spatial.assign_container(model, products=[roof], relating_structure=gallery)
    kit.place(model, roof, x0, y0, eaves)
    ifcopenshell.api.aggregate.assign_object(model, products=[south_roof, north_roof], relating_object=roof)
    existing += [roof, south_roof, north_roof]

    # The gables stop under the roof: clipped by both planes of its underside.
    south_plane = ((x0, y0, eaves), (0.0, -math.sin(pitch), math.cos(pitch)))
    north_plane = ((x0, y1, eaves), (0.0, math.sin(pitch), math.cos(pitch)))
    for wall in (upper[1], upper[3]):
        kit.clip_top(model, wall, [south_plane, north_plane], under=south_roof)
        kit.clip_top(model, wall, [], under=north_roof)

    # Trusses: two rafters and a tie, under the roof's underside, at each bay line.
    half = D.FOOTPRINT_B[1] / 2
    rafter = math.hypot(half, ridge - eaves)
    drop = 0.125 / math.cos(pitch)                       # the rafters' axes, half their depth below
    for k in range(1, int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY)):
        x = x0 + k * D.WAREHOUSE_BAY
        parts = [
            kit.member(model, "TM-100x250", gallery, (x, y0, eaves - drop), (degrees - 90, 0, 0), rafter,
                       name=f"Warehouse truss {k} rafter south", predefined_type="MEMBER"),
            kit.member(model, "TM-100x250", gallery, (x, y1, eaves - drop), (90 - degrees, 0, 0), rafter,
                       name=f"Warehouse truss {k} rafter north", predefined_type="MEMBER"),
            kit.member(model, "TM-100x250", gallery, (x, y0 + t_first, eaves - 0.125), (-90, 0, 0),
                       D.FOOTPRINT_B[1] - 2 * t_first, name=f"Warehouse truss {k} tie", predefined_type="MEMBER"),
        ]
        truss = ifcopenshell.api.root.create_entity(model, ifc_class="IfcElementAssembly", name=f"Warehouse truss {k}",
                                                    predefined_type="TRUSS")
        ifcopenshell.api.spatial.assign_container(model, products=[truss], relating_structure=gallery)
        kit.place(model, truss, x, y0, eaves)
        ifcopenshell.api.aggregate.assign_object(model, products=parts, relating_object=truss)
        existing += parts

    # Floors: the concrete ground slab and the timber first floor, inside the ground floor walls.
    inside = [(x0 + t_ground, y0 + t_ground), (x1 - t_ground, y0 + t_ground),
              (x1 - t_ground, y1 - t_ground), (x0 + t_ground, y1 - t_ground)]
    existing.append(kit.slab(model, "GS-150", hall, inside, name="Warehouse ground slab"))
    existing.append(kit.slab(model, "TF-250", gallery, inside, name="Warehouse first floor"))

    # Under the first floor: steel beams across the bay lines onto a middle row of cast-iron
    # columns, except where the two cross walls carry them.
    top_of_beams = first - D.thickness("TF-250")
    column_height = top_of_beams - 0.30
    for k in range(1, int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY)):
        x = x0 + k * D.WAREHOUSE_BAY
        existing.append(kit.beam(model, "SB-150x300", hall, (x, y0 + t_ground), (x, y1 - t_ground), top_of_beams,
                                 name=f"Warehouse beam {k}"))
        if x not in D.INTERNAL_WALLS_B:
            existing.append(kit.column(model, "CI-200", hall, x, (y0 + y1) / 2, column_height,
                                       name=f"Warehouse column {k}"))
    for n, x in enumerate(D.INTERNAL_WALLS_B, start=1):
        wall = kit.wall(model, "MW-240", hall, (x + 0.12, y0 + t_ground), (x + 0.12, y1 - t_ground), column_height,
                        name=f"Warehouse cross wall {n}")
        kit.regenerate(model, [wall], column_height)
        existing.append(wall)

    # Keep the original bay numbers. Bay 7 has loading doors below and windows above.
    # Each gable has two ground-floor windows and one upper window.
    maps = {}
    centres = [x0 + D.WAREHOUSE_BAY / 2 + k * D.WAREHOUSE_BAY for k in range(int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY))]
    walls = {(w.Name.split()[2], "ground" if "ground" in w.Name else "first"): w for w in ground + upper}
    for floor, container, type_name, gable in [("ground", hall, "W-EX-160-280", [3.5, 10.5]),
                                               ("first", gallery, "W-EX-160-300", [7.0])]:
        n = 0
        for side, points in [("south", [(c, y0) for c in centres]), ("north", [(c, y1) for c in centres]),
                             ("east", [(x1, y0 + g) for g in gable]), ("west", [(x0, y0 + g) for g in gable])]:
            for point in points:
                n += 1
                if floor == "ground" and side in ("north", "south") and point[0] == hall_entrances.CENTRE:
                    continue
                existing.append(openings._fill(model, container, walls[(side, floor)], types[type_name], maps, point,
                                               f"Warehouse window {floor} floor {n}"))

    existing += hall_entrances.add_loading_doors(model, hall, walls)

    # The lean-to shed: brick walls on three sides, its roof falling north, a doorway in the east wall.
    sx0, sx1, sy0, sy1 = D.SHED
    high, low = D.SHED_HEIGHTS
    fall = math.atan((high - low) / (sy1 - sy0))
    shed_roof = kit.tilted_slab(model, "CS-20", hall, (sx0 - 0.2, sy0, high), (-math.degrees(fall), 0, 0),
                                sx1 - sx0 + 0.4, (sy1 - sy0 + 0.2) / math.cos(fall), name="Shed roof")
    shed = [kit.wall(model, "MW-240", hall, (sx1, sy0), (sx1, sy1), high, name="Shed wall east"),
            kit.wall(model, "MW-240", hall, (sx1, sy1), (sx0, sy1), low, name="Shed wall north"),
            kit.wall(model, "MW-240", hall, (sx0, sy1), (sx0, sy0), high, name="Shed wall west")]
    kit.join(model, shed[0], shed[1])
    kit.join(model, shed[1], shed[2])
    for wall, height in zip(shed, (high, low, high)):
        kit.regenerate(model, [wall], height)
    roof_plane = ((sx0, sy0, high), (0.0, math.sin(fall), math.cos(fall)))
    kit.clip_top(model, shed[0], [roof_plane], under=shed_roof)
    kit.clip_top(model, shed[2], [roof_plane], under=shed_roof)
    kit.void(model, shed[0], [(sx1 - 0.3, sy0 + 1.25), (sx1 + 0.05, sy0 + 1.25), (sx1 + 0.05, sy0 + 4.25),
                              (sx1 - 0.3, sy0 + 4.25)], 0.0, 3.0, name="Shed doorway")
    existing += shed + [shed_roof]

    kit.status(model, existing, "EXISTING")
    return model
