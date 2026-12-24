"""ARC, step 9: the warehouse's refurbishment, in phases (BRIEF.md § 3, Building B, and § 8).

What goes and what's new, with every element's Status: DEMOLISH for the roof and its trusses,
the shed, the cross walls, the ground slab, the old windows and timber loading pairs and the first floor east of the
gallery; EXISTING for what's kept; NEW for the steel roof (HEA rafters on a ridge beam, tied below,
under a standing-seam roof), the insulated ground slab, the new steel windows
in the old openings, matching glazed entrances under the original loading arches, a steel column under the gallery's new edge, the stair, the lift and the
gallery's guard rail, and the bridge (BRIEF.md § 3, The bridge): its doorways in both buildings,
its floor and roof, two Warren trusses, their bearings, its glazing and its space. The first floor and its structure are split
at the gallery's edge, so each part has one status. The steel windows follow the original
masonry arches and the inner face of the cleaned brick remains visible.

Licence: GPL-3.0-or-later.
"""
import math

import ifcopenshell.api.aggregate
import ifcopenshell.api.material
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.util.element

import arched_windows
import glazed_doors
import hall_entrances
import roof_ties
import circulation
import definitions as D
import kit
import s07_interiors as interiors

CHECKPOINT = "ARC-09-warehouse-phases"

BRIDGE_SLOPE = math.degrees(math.atan(D.bridge_slope()))   # 1:30, about 1.91°
BRIDGE_PANELS = 4                                           # truss panels, and glass panes a side
BRIDGE_HEADROOM = 2.90                                      # floor to the roof's underside
TRUSS_INSET = 0.15                                          # truss centre lines inside the bridge's sides

WINDOWS = ("W-ST-160-280", "W-ST-160-300")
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
    types = arched_windows.window_types(model, WINDOWS, existing=False)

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
    floor = kit.slab(model, "GN-350", hall, inside, name="Market hall floor")
    new.append(floor)

    # The roof: HEA 200 rafters on each bay line, from the eaves to a ridge beam, under a
    # standing-seam roof in the old roof's place.
    eaves, ridge = D.EAVES_B, D.RIDGE_B
    pitch = math.radians(D.roof_pitch_b())
    degrees = D.roof_pitch_b()
    drop = 0.095 / math.cos(pitch)
    ridge_beam = kit.member(model, "HEA-300", gallery, (x0 + t3, (y0 + y1) / 2, ridge - 0.145 - 0.19 / math.cos(pitch)),
                            (90, 0, 90), D.FOOTPRINT_B[0] - 2 * t3, name="Warehouse ridge beam", predefined_type="BEAM",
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

    west = named("IfcWall", "Warehouse wall west first floor")
    new += arched_windows.replace_windows(model, types, west)
    loading = [d for d in model.by_type("IfcDoor") if (d.Name or "").startswith("Warehouse loading door ")]
    demolish += loading
    new += hall_entrances.glaze(model, hall, loading)

    new += _bridge(model, hall, gallery, west, x0)
    new += circulation.hall(model, hall, gallery, GALLERY_EDGE, y0 + t5, y1 - t5, STAIR, floor)
    new += roof_ties.ties(model, gallery, x0, y0, math.tan(pitch), eaves - 2 * drop, ridge - 0.29 - 0.19 / math.cos(pitch))

    kit.status(model, demolish, "DEMOLISH")
    kit.status(model, new, "NEW")
    return model


def _bridge_pair(model, level1, gallery, east, west):
    """Chapter 18's custom pair. A glazed body, a door swing and one elevation cut per wall."""
    import s06_openings as openings

    kind = glazed_doors.pair_type(model, "D-220-260", "Bridge glass", "Bridge frames", (.08, .10, .12), external=False)
    maps = {}
    return [openings._fill(model, level1, east, kind, maps, D.BRIDGE_START[:2], "Bridge door, Building A"),
            openings._fill(model, gallery, west, kind, maps, D.BRIDGE_END[:2], "Bridge door, warehouse")]


def _bridge(model, hall, gallery, west, x0):
    """Skew in plan, with square ends against each wall.

    The 9 m gap and 300 mm drop are measured east. The centreline runs
    9.108 m in plan. Use its true pitch for steel and an east-west tilt
    for the deck, so both thresholds stay level across their width.
    """
    import ifcopenshell.api.feature
    import shapely
    level1 = kit.storey(model, "Level 1")
    (xa, y, za), (xb, _, zb) = D.BRIDGE_START, D.BRIDGE_END
    half = D.BRIDGE_WIDTH / 2
    y_south, y_north = y - half, y + half
    run = xb - xa
    shift = D.BRIDGE_SHIFT
    yaw = math.degrees(math.atan2(shift, run))
    pitch = math.degrees(math.atan2(za - zb, D.BRIDGE_RUN))
    slope = BRIDGE_SLOPE
    along = math.hypot(run, za - zb)
    axis = math.hypot(D.BRIDGE_RUN, za - zb)

    def offset(x):
        return shift * (x - xa) / run

    def floor(x):
        return za - (x - xa) * D.bridge_slope()

    # The Level 1 corridor window gives way to the apartment block's door.
    window = next(w for w in model.by_type("IfcWindow") if w.Name == "Level 1 window east 1")
    old = [r.RelatingOpeningElement for r in window.FillsVoids]
    ifcopenshell.api.root.remove_product(model, product=window)
    for opening in old:
        ifcopenshell.api.feature.remove_feature(model, feature=opening)
    east = next(w for w in model.by_type("IfcWall") if w.Name == "Level 1 external wall east")
    made = _bridge_pair(model, level1, gallery, east, west)

    # Floor and roof, laid on the slope.
    made.append(kit.tilted_slab(model, "BF-200", level1, (xa, y_south, za), (0.0, slope, 0.0), along, D.BRIDGE_WIDTH,
                                name="Bridge floor", direction_sense="NEGATIVE", shift=shift))
    made.append(kit.tilted_slab(model, "BR-200", level1, (xa, y_south, za + BRIDGE_HEADROOM), (0.0, slope, 0.0),
                                along, D.BRIDGE_WIDTH, name="Bridge roof", shift=shift))

    # The trusses. Chords on the slope; bottom chord under the floor, top chord under the roof.
    chord_depth = D.TYPES_BY_NAME["HEB-200"].size[1]
    below = D.thickness("BF-200") + chord_depth / 2              # floor top to the bottom chord's centre
    above = BRIDGE_HEADROOM - chord_depth / 2                    # floor top to the top chord's centre
    frame = x0 + 0.75                                            # the warehouse's bearing beam, inside the wall
    for side, ty in (("south", y_south + TRUSS_INSET), ("north", y_north - TRUSS_INSET)):
        bottom_length = (frame - xa) * axis / run
        made.append(kit.member(model, "HEB-200", level1, (xa, ty, za - below), (0.0, 90.0 + pitch, yaw), bottom_length,
                               name=f"Bridge truss {side} bottom chord", predefined_type="BEAM", ifc_class="IfcBeam"))
        made.append(kit.member(model, "HEB-200", level1, (xa, ty, za + above), (0.0, 90.0 + pitch, yaw), axis,
                               name=f"Bridge truss {side} top chord", predefined_type="BEAM", ifc_class="IfcBeam"))
        nodes = [xa + 0.1 + k * (run - 0.2) / BRIDGE_PANELS for k in range(BRIDGE_PANELS + 1)]
        for k, (x1, x2) in enumerate(zip(nodes, nodes[1:]), start=1):
            # Warren: up from the bottom chord, down to it, in turn
            (p, q) = ((x1, floor(x1) - below), (x2, floor(x2) + above)) if k % 2 else \
                     ((x1, floor(x1) + above), (x2, floor(x2) - below))
            start = p if p[1] < q[1] else q
            end = q if start is p else p
            dx, dz = (end[0] - start[0]) * D.BRIDGE_RUN / run, end[1] - start[1]
            made.append(kit.member(model, "SHS-120", level1, (start[0], ty + offset(start[0]), start[1]),
                                   (0.0, math.degrees(math.atan2(dx, dz)), yaw), math.hypot(dx, dz),
                                   name=f"Bridge truss {side} diagonal {k}", predefined_type="MEMBER"))
        for label, x in (("west", nodes[0]), ("east", nodes[-1])):
            made.append(kit.member(model, "SHS-120", level1, (x, ty + offset(x), floor(x) - below), (0.0, 0.0, yaw),
                                   below + above, name=f"Bridge truss {side} post {label}", predefined_type="MEMBER"))

    # Bearings: a bracket on Building A's face; in the warehouse a beam on two new columns, the bottom
    # chords through pockets in the west wall under the doorway.
    bearing_top = za - below - chord_depth / 2
    made.append(kit.beam(model, "HEB-200", level1, (xa + 0.10, y_south - 0.30), (xa + 0.10, y_north + 0.30),
                         bearing_top, name="Bridge bracket, Building A"))
    warehouse_top = zb - below - chord_depth / 2 - (frame - xb) * D.bridge_slope()
    end_s, end_n = y_south + offset(frame), y_north + offset(frame)
    made.append(kit.beam(model, "HEB-200", hall, (frame, end_s - 0.30), (frame, end_n + 0.30), warehouse_top,
                         name="Bridge bearing beam, warehouse"))
    for side, cy in (("south", end_s - 0.20), ("north", end_n + 0.20)):
        made.append(kit.column(model, "SC-200", hall, frame, cy, warehouse_top - chord_depth - hall.Elevation,
                               name=f"Bridge column {side}, warehouse"))
    wall = next(w for w in model.by_type("IfcWall") if w.Name == "Warehouse wall west ground floor")
    for side, ty in (("south", y_south + TRUSS_INSET), ("north", y_north - TRUSS_INSET)):
        pocket = [(x, ty + offset(x) + dy) for x, dy in
                  [(x0 - .05, -.15), (frame - .1, -.15), (frame - .1, .15), (x0 - .05, .15)]]
        top = zb - D.thickness("BF-200") + 0.02
        kit.void(model, wall, pocket, top - 0.30, top, name=f"Bridge chord pocket {side}")

    # Glazing: four panes a side, from the floor to the roof, leaning with the fall.
    pane = D.BRIDGE_RUN / BRIDGE_PANELS
    for side, face in (("south", y_south + D.thickness("GL-40")), ("north", y_north)):
        for k in range(BRIDGE_PANELS):
            x = xa + k * run / BRIDGE_PANELS
            made.append(kit.plate(model, "GL-40", level1, (x, face + offset(x), floor(x)), (90.0, 0.0, yaw), pane,
                                  BRIDGE_HEADROOM, name=f"Bridge glazing {side} {k + 1}", fall=(za-zb)/BRIDGE_PANELS))

    # The space: its floor's plan, as high as the lower end's headroom.
    outline = shapely.Polygon([(xa, y_south + .05), (xb, y_south + shift + .05),
                               (xb, y_north + shift - .05), (xa, y_north - .05)])
    interiors._space(model, level1, next(s for s in D.STOREYS_A if s.name == "Level 1"), "01.07", "Bridge",
                     outline, BRIDGE_HEADROOM - (za - zb))
    return made
