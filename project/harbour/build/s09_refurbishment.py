"""ARC, step 9: the warehouse's refurbishment, in phases (BRIEF.md § 3, Building B, and § 8).

What goes and what's new, with every element's Status: DEMOLISH for the roof and its trusses,
the shed, the cross walls, the ground slab, the old windows and the first floor east of the
gallery; EXISTING for what's kept; NEW for the steel roof (HEA rafters on a ridge beam, under a
standing-seam roof), the insulated ground slab, the internal insulation, the new steel windows
in the old openings, a steel column under the gallery's new edge, the stair, the lift and the
gallery's guard rail, and the opening for the bridge. The first floor and its structure are split
at the gallery's edge, so each part has one status. Chapter 46 works through it in Bonsai.

Licence: GPL-3.0-or-later.
"""
import math

import ifcopenshell.api.aggregate
import ifcopenshell.api.material
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element

import definitions as D
import kit
import s06_openings as openings
import s07_interiors as interiors

CHECKPOINT = "ARC-09-warehouse-phases"

WINDOWS = {name: openings.WINDOWS["W-135-200"] for name in ("W-ST-160-240", "W-ST-160-200")}
GALLERY_EDGE = D.ORIGIN_B[0] + D.GALLERY_LENGTH          # x = 69, on the third bay line
STAIR = (24, 0.175, 0.28, 1.2)                           # risers, riser, going, width


def build(model):
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for name, (category, description) in kit.MATERIALS_NEW.items():
        made[name] = ifcopenshell.api.material.add_material(model, name=name, category=category)
        made[name].Description = description
    for spec in D.TYPES:
        if spec.step == 9:
            kit.make_type(model, spec, made)
    types = {name: openings._window_type(model, name, *spec) for name, spec in WINDOWS.items()}

    hall, gallery = kit.storey(model, "Market hall", "Building B"), kit.storey(model, "Gallery", "Building B")
    x0, y0 = D.ORIGIN_B
    x1, y1 = x0 + D.FOOTPRINT_B[0], y0 + D.FOOTPRINT_B[1]
    t5, t3 = D.WAREHOUSE_WALLS["Ground floor"], D.WAREHOUSE_WALLS["First floor"]
    named = lambda cls, name: kit.by_name(model, cls, name)
    demolish, new = [], []

    # ---- What goes.
    roof = named("IfcRoof", "Warehouse roof")
    demolish += [roof] + [p for p in ifcopenshell.util.element.get_decomposition(roof)]
    for truss in [a for a in model.by_type("IfcElementAssembly") if (a.Name or "").startswith("Warehouse truss")]:
        demolish += ifcopenshell.util.element.get_decomposition(truss)
    demolish += [e for e in model.by_type("IfcWall") if (e.Name or "").startswith(("Shed wall", "Warehouse cross wall"))]
    demolish += [named("IfcSlab", "Shed roof"), named("IfcSlab", "Warehouse ground slab")]
    demolish += [w for w in model.by_type("IfcWindow") if (w.Name or "").startswith("Warehouse window")]
    for k in range(1, int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY)):
        x = x0 + k * D.WAREHOUSE_BAY
        if x > GALLERY_EDGE:
            demolish.append(named("IfcBeam", f"Warehouse beam {k}"))
            column = [c for c in model.by_type("IfcColumn") if c.Name == f"Warehouse column {k}"]
            demolish += column

    # The first floor is one slab in the survey; split it at the gallery's edge, so the kept part
    # and the part that goes can each have a status.
    old = named("IfcSlab", "Warehouse first floor")
    ifcopenshell.api.root.remove_product(model, product=old)
    kept = kit.slab(model, "TF-250", gallery, [(x0 + t5, y0 + t5), (GALLERY_EDGE, y0 + t5), (GALLERY_EDGE, y1 - t5),
                                                (x0 + t5, y1 - t5)], name="Warehouse first floor, gallery")
    gone = kit.slab(model, "TF-250", gallery, [(GALLERY_EDGE, y0 + t5), (x1 - t5, y0 + t5), (x1 - t5, y1 - t5),
                                                (GALLERY_EDGE, y1 - t5)], name="Warehouse first floor, east")
    kit.status(model, [kept], "EXISTING")
    demolish.append(gone)

    # ---- What's new.
    # The ground slab, insulated, its top at ±0.00.
    inside = [(x0 + t5, y0 + t5), (x1 - t5, y0 + t5), (x1 - t5, y1 - t5), (x0 + t5, y1 - t5)]
    new.append(kit.slab(model, "GN-350", hall, inside, name="Market hall floor"))

    # The roof: HEA 200 rafters on each bay line, from the eaves to a ridge beam, under a
    # standing-seam roof in the old roof's place.
    eaves, ridge = D.EAVES_B, D.RIDGE_B
    pitch = math.radians(D.roof_pitch_b())
    degrees = D.roof_pitch_b()
    drop = 0.095 / math.cos(pitch)
    ridge_beam = kit.member(model, "HEA-300", gallery, (x0 + t3, (y0 + y1) / 2, ridge - 0.145 - 0.19 / math.cos(pitch)),
                            (0, 90, 0), D.FOOTPRINT_B[0] - 2 * t3, name="Warehouse ridge beam", predefined_type="BEAM",
                            ifc_class="IfcBeam")
    new.append(ridge_beam)
    rafter = math.hypot(D.FOOTPRINT_B[1] / 2, ridge - eaves)
    for k in range(1, int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY)):
        x = x0 + k * D.WAREHOUSE_BAY
        new += [kit.member(model, "HEA-200", gallery, (x, y0, eaves - drop), (degrees - 90, 0, 0), rafter,
                           name=f"Warehouse rafter {k} south", predefined_type="RAFTER"),
                kit.member(model, "HEA-200", gallery, (x, y1, eaves - drop), (90 - degrees, 0, 0), rafter,
                           name=f"Warehouse rafter {k} north", predefined_type="RAFTER")]
    overhang = 0.3
    slope = (D.FOOTPRINT_B[1] / 2 + overhang) / math.cos(pitch)
    z_edge = eaves - overhang * math.tan(pitch)
    planes = [kit.tilted_slab(model, "RM-300", gallery, (x0 - overhang, y0 - overhang, z_edge), (degrees, 0, 0),
                              D.FOOTPRINT_B[0] + 2 * overhang, slope, name="Market hall roof south"),
              kit.tilted_slab(model, "RM-300", gallery, (x1 + overhang, y1 + overhang, z_edge), (degrees, 0, 180),
                              D.FOOTPRINT_B[0] + 2 * overhang, slope, name="Market hall roof north")]
    new_roof = ifcopenshell.api.root.create_entity(model, ifc_class="IfcRoof", name="Market hall roof",
                                                   predefined_type="GABLE_ROOF")
    ifcopenshell.api.spatial.assign_container(model, products=[new_roof], relating_structure=gallery)
    kit.place(model, new_roof, x0, y0, eaves)
    ifcopenshell.api.aggregate.assign_object(model, products=planes, relating_object=new_roof)
    new += [new_roof] + planes
    for side in ("east", "west"):
        wall = named("IfcWall", f"Warehouse wall {side} first floor")
        for plane in planes:
            ifcopenshell.api.geometry.connect_element(model, relating_element=plane, related_element=wall,
                                                      description="TOP")

    # A steel column under the gallery's edge, where the cross wall carried the beam.
    new.append(kit.column(model, "SC-200", hall, GALLERY_EDGE, (y0 + y1) / 2, hall.Elevation + gallery.Elevation
                          - D.thickness("TF-250") - 0.30, name="Market hall column, gallery edge"))

    # Internal insulation on the brick: one covering per wall and storey, on its inside face.
    d = D.thickness("IN-80")
    linings = {}
    for container, t, top, label in [(hall, t5, gallery.Elevation - D.thickness("TF-250"), "ground floor"),
                                     (gallery, t3, eaves, "first floor")]:
        z = container.Elevation if container == hall else gallery.Elevation
        height = top - z
        a, b = (x0 + t, y0 + t), (x1 - t, y1 - t)
        for side, outline in [("south", [(a[0], a[1]), (b[0], a[1]), (b[0], a[1] + d), (a[0], a[1] + d)]),
                              ("north", [(a[0], b[1] - d), (b[0], b[1] - d), (b[0], b[1]), (a[0], b[1])]),
                              ("west", [(a[0], a[1] + d), (a[0] + d, a[1] + d), (a[0] + d, b[1] - d), (a[0], b[1] - d)]),
                              ("east", [(b[0] - d, a[1] + d), (b[0], a[1] + d), (b[0], b[1] - d), (b[0] - d, b[1] - d)])]:
            covering = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCovering",
                                                           name=f"Internal insulation {side} {label}",
                                                           predefined_type="INSULATION")
            ifcopenshell.api.type.assign_type(model, related_objects=[covering],
                                              relating_type=kit.element_type(model, "IN-80"))
            ifcopenshell.api.spatial.assign_container(model, products=[covering], relating_structure=container)
            kit.place(model, covering, 0.0, 0.0, z)
            ifcopenshell.api.geometry.assign_representation(model, product=covering,
                                                            representation=kit.extrusion(model, outline, height))
            new.append(covering)
            linings[(side, label.split()[0])] = (covering, t)

    # New steel windows in the old openings.
    maps = {}
    centres = [x0 + D.WAREHOUSE_BAY / 2 + k * D.WAREHOUSE_BAY for k in range(int(D.FOOTPRINT_B[0] / D.WAREHOUSE_BAY))]
    # The west gable's first-floor window isn't replaced: the bridge's doorway takes its place
    # (found by rendering the hall in Chapter 101, where the window stood inside the doorway).
    for floor, container, type_name, east, west in [("ground", hall, "W-ST-160-240", [3.5, 10.5], [3.5, 10.5]),
                                                    ("first", gallery, "W-ST-160-200", [7.0], [])]:
        n = 0
        for side, points in [("south", [(c, y0) for c in centres]), ("north", [(c, y1) for c in centres]),
                             ("east", [(x1, y0 + g) for g in east]), ("west", [(x0, y0 + g) for g in west])]:
            wall = named("IfcWall", f"Warehouse wall {side} {floor} floor")
            for point in points:
                n += 1
                new.append(openings._fill(model, container, wall, types[type_name], maps, point,
                                          f"Market hall window {floor} floor {n}"))
                # The lining needs the same hole, or it covers the window from inside (found by
                # rendering the hall in Chapter 101).
                lining, t = linings[(side, floor)]
                width, height = D.TYPES_BY_NAME[type_name].size[:2]
                sill = container.Elevation + D.TYPES_BY_NAME[type_name].sill
                u, v = point
                if side in ("south", "north"):
                    inner = y0 + t if side == "south" else y1 - t - d
                    outline = [(u - width / 2, inner - 0.05), (u + width / 2, inner - 0.05),
                               (u + width / 2, inner + d + 0.05), (u - width / 2, inner + d + 0.05)]
                else:
                    inner = x0 + t if side == "west" else x1 - t - d
                    outline = [(inner - 0.05, v - width / 2), (inner + d + 0.05, v - width / 2),
                               (inner + d + 0.05, v + width / 2), (inner - 0.05, v + width / 2)]
                kit.void(model, lining, outline, sill, sill + height, name=f"Market hall window {floor} floor {n} lining opening")

    # The bridge's doorway in the west gable, at the gallery's level.
    west = named("IfcWall", "Warehouse wall west first floor")
    y = D.BRIDGE_Y
    half = D.BRIDGE_WIDTH / 2
    kit.void(model, west, [(x0 - 0.05, y - half), (x0 + t3 + 0.05, y - half), (x0 + t3 + 0.05, y + half),
                           (x0 - 0.05, y + half)], gallery.Elevation, gallery.Elevation + 2.6, name="Bridge opening")
    lining, _ = linings[("west", "first")]
    kit.void(model, lining, [(x0 + t3 - 0.05, y - half), (x0 + t3 + d + 0.05, y - half), (x0 + t3 + d + 0.05, y + half),
                             (x0 + t3 - 0.05, y + half)], gallery.Elevation, gallery.Elevation + 2.6,
             name="Bridge opening, lining")

    # The stair along the north wall, down eastwards from the gallery's edge, and the lift at the
    # edge on the south side.
    risers, riser, going, width = STAIR
    stair = kit.flight(model, hall, "Market hall stair", GALLERY_EDGE + risers * going, y1 - t5 - width, (-1.0, 0.0),
                       width, risers, riser, going)
    new.append(stair)
    lift = ifcopenshell.api.root.create_entity(model, ifc_class="IfcTransportElement", name="Market hall lift",
                                               predefined_type="ELEVATOR")
    ifcopenshell.api.spatial.assign_container(model, products=[lift], relating_structure=hall)
    kit.place(model, lift, GALLERY_EDGE + 0.9, y0 + t5 + 1.25, 1.15)
    body = kit.extrusion(model, [(-0.7, -0.8), (0.7, -0.8), (0.7, 0.8), (-0.7, 0.8)], 2.3,
                         position=model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, -1.15)), None, None))
    ifcopenshell.api.geometry.assign_representation(model, product=lift, representation=body)
    ifcopenshell.api.spatial.reference_structure(model, products=[lift], relating_structure=gallery)
    new.append(lift)
    rail = interiors._railing(model, gallery, "Gallery guard rail", gallery.Elevation,
                              [(GALLERY_EDGE - 0.05, y0 + t5 + 2.3), (GALLERY_EDGE - 0.05, y1 - t5 - width)], D.GUARD_RAIL)
    new.append(rail)

    kit.status(model, demolish, "DEMOLISH")
    kit.status(model, new, "NEW")
    return model
