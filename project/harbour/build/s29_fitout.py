"""ARC, step 29: the apartments' fit-out on levels 4 and 5 (BRIEF.md § 3), the start of the
construction-stage model.

Up to step 28 each apartment is one space. Here each is divided into its rooms: IW-100 partitions
on lines inside it, built up to the columns, the façade and the partitions already there, with a
DP-100-210 door into every room; a space per room, classified in Uniclass by its kind
and in DIN 277 by its use; and an IfcZone per apartment, keeping the apartment's number and name,
which groups its rooms. Rooms are numbered as the client's IDS asks, storey and two digits: the
first digit is the apartment's, the second the room's, so 04.23 is the third room of apartment 04.02. The apartments' own spaces are removed, since their rooms now cover them, and so is
each apartment's tag on the plans (step 20): it would print "None" and 0.0 m² with nothing to
read. Each room gets the tag instead, with its number, use and area, at its centre; the
apartment's total is the room schedule's (step 33).

Three layouts, drawn for the west apartments and mirrored for the east: the 4-room apartment at
each end (living and kitchen to the south, a bedroom and the bathroom off a hall in the middle, two
bedrooms to the north), the 3-room apartments on the south (two bedrooms and the bathroom off a hall
along the corridor, living to the east of them), and the 2-room apartments on the north (bathroom
and hall by the entrance, a bedroom and an L-shaped living room). Every room with a window gets one
the façade already has; the bathrooms are inside, ventilated by the MVHR units (BRIEF.md § 6).

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell.api.classification
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.util.element
import ifc5d.qto
import shapely
from shapely.geometry import Polygon, box

import definitions as D
import kit
import s06_openings as openings
import s07_interiors as interiors
import s10_standard as standard
import s20_annotation as annotation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402

CHECKPOINT = "ARC-29-fitout"

# Uniclass 2015 (July 2023) for each kind of room.
ROOM_CODES = {"Living and kitchen": ("SL_45_10_45", "Kitchen-dining-living rooms"), "Bedroom": ("SL_45_10_09", "Bedrooms"),
              "Bathroom": ("SL_35_80_08", "Bathrooms"), "Hall": ("SL_90_10_36", "Hallways")}

# The west apartments, in plan: rooms (name, DIN 277 group, outline), partitions (start, end) and
# doors (a point on a partition's line). The east apartments are their mirror images.
LAYOUTS = {
    "4-room apartment west": {
        "rooms": [("Living and kitchen", "NUF 1", box(0, 0, 8, 6)),
                  ("Bedroom 3", "NUF 1", box(0, 6, 3, 10.8)),
                  ("Bathroom", "NUF 7", box(3, 6, 6, 8.4)),
                  ("Hall", "VF 9", Polygon([(3, 8.4), (6, 8.4), (6, 6), (8, 6), (8, 10.8), (3, 10.8)])),
                  ("Bedroom 1", "NUF 1", box(0, 10.8, 4.4, 16.8)),
                  ("Bedroom 2", "NUF 1", box(4.4, 10.8, 8, 16.8))],
        "partitions": [((0, 6), (8, 6)), ((0, 10.8), (8, 10.8)), ((3, 6), (3, 10.8)), ((3, 8.4), (6, 8.4)),
                       ((6, 6), (6, 8.4)), ((4.4, 10.8), (4.4, 16.8))],
        "doors": [(7.0, 6), (3, 9.6), (4.5, 8.4), (3.7, 10.8), (6.5, 10.8)],
        "mirror": ("4-room apartment east", 48.0),
    },
    "3-room apartment west": {
        "rooms": [("Bedroom 1", "NUF 1", box(8, 0, 12.4, 4)),
                  ("Bedroom 2", "NUF 1", box(12.4, 0, 16.4, 4)),
                  ("Bathroom", "NUF 7", box(8, 4, 11, 6)),
                  ("Hall", "VF 9", box(11, 4, 19.2, 6)),
                  ("Living and kitchen", "NUF 1", Polygon([(16.4, 0), (24, 0), (24, 6), (19.2, 6), (19.2, 4), (16.4, 4)]))],
        "partitions": [((8, 4), (19.2, 4)), ((11, 4), (11, 6)), ((12.4, 0), (12.4, 4)), ((16.4, 0), (16.4, 4)),
                       ((19.2, 4), (19.2, 6))],
        "doors": [(11.8, 4), (14.5, 4), (17.6, 4), (11, 5.0)],
        "mirror": ("3-room apartment east", 48.0),
    },
    "2-room apartment west": {
        "rooms": [("Bathroom", "NUF 7", box(8, 10.8, 11, 12.8)),
                  ("Hall", "VF 9", box(11, 10.8, 15, 12.8)),
                  ("Bedroom", "NUF 1", box(8, 12.8, 12.6, 16.8)),
                  ("Living and kitchen", "NUF 1",
                   Polygon([(12.6, 12.8), (15, 12.8), (15, 10.8), (20, 10.8), (20, 16.8), (12.6, 16.8)]))],
        "partitions": [((8, 12.8), (15, 12.8)), ((11, 10.8), (11, 12.8)), ((12.6, 12.8), (12.6, 16.8)),
                       ((15, 10.8), (15, 12.8))],
        "doors": [(11.7, 12.8), (11, 11.8), (15, 11.8)],
        "mirror": ("2-room apartment east", 40.0),
    },
}


def _mirror(layout, axis):
    flip = lambda p: (axis - p[0], p[1])  # noqa: E731
    return {
        "rooms": [(n, g, shapely.transform(r, lambda xy: [[axis - x, y] for x, y in xy])) for n, g, r in layout["rooms"]],
        "partitions": [(flip(a), flip(b)) for a, b in layout["partitions"]],
        "doors": [flip(d) for d in layout["doors"]],
    }


def layouts():
    out = {}
    for name, layout in LAYOUTS.items():
        out[name] = layout
        east, axis = layout["mirror"]
        out[east] = _mirror(layout, axis)
    return out


# First footprint vertex of each room in the issued apartment plans (levels 04 and 05).
# Electrical fittings follow the boundary from this point.
SET_OUT = {
    "11": (0.785, 0.385), "12": (0.385, 10.6), "13": (3.05, 8.35), "14": (6.0, 8.45),
    "15": (0.385, 16.015), "16": (7.95, 16.415), "21": (8.2, 0.385), "22": (16.2, 0.385),
    "23": (8.2, 5.8), "24": (11.05, 4.05), "25": (16.45, 0.385), "31": (35.65, 0.385),
    "32": (32.2, 0.385), "33": (37.05, 4.05), "34": (32.2, 5.8), "35": (24.2, 0.385),
    "41": (47.615, 0.785), "42": (47.615, 6.2), "43": (44.95, 6.05), "44": (41.95, 8.4),
    "45": (47.215, 16.415), "46": (43.55, 16.415), "51": (8.05, 12.75), "52": (11.05, 10.9),
    "53": (12.55, 16.415), "54": (19.95, 16.415), "61": (32.0, 10.9), "62": (25.05, 12.75),
    "63": (32.0, 16.415), "64": (20.0, 10.9),
}


def build(model):
    door_type = next(t for t in model.by_type("IfcDoorType") if t.Name == "DP-100-210")
    uniclass = next(c for c in model.by_type("IfcClassification") if c.Name == "Uniclass")
    din = next(c for c in model.by_type("IfcClassification") if c.Name == "DIN 277")
    maps, rooms = {}, []
    names = [s.name for s in D.STOREYS_A]
    for index, spec in enumerate(D.STOREYS_A):
        if D.PLAN_OF.get(spec.name) != "Apartments":
            continue
        container = kit.storey(model, spec.name)
        above = D.STOREYS_A[index + 1]
        height = spec.height - D.thickness("RS-280" if above.height is None else "SL-250")
        cores = [(core, bay) for core, bay in D.CORE_BAYS.items() if index <= names.index(D.CORE_TOPS[core])]
        floor = interiors._floor(spec.name, cores)
        columns = interiors._columns(model, container)
        existing = shapely.union_all([_plan(w) for w in model.by_type("IfcWall")
                                      if ifcopenshell.util.element.get_container(w) == container
                                      and w.Name and "partition" in w.Name])
        apartments = {s.LongName: s for s in ifcopenshell.util.element.get_decomposition(container)
                      if s.is_a("IfcSpace") and s.LongName in layouts()}
        for long_name, layout in layouts().items():
            apartment = apartments[long_name]
            outline = shapely.union_all([room for _, _, room in layout["rooms"]])
            inside = floor.intersection(outline.buffer(0.2, join_style="mitre")).difference(existing)
            pieces, built = [], shapely.Polygon()
            for i, (start, end) in enumerate(layout["partitions"], start=1):
                new = interiors._partition(model, container, inside.difference(built), columns,
                                           f"{apartment.Name} partition {i}", start, end, 0.0, height)
                pieces += new
                built = shapely.union_all([built] + [line.buffer(D.PARTITION / 2, cap_style="flat") for _, line in new])
            interiors._join_partitions(model, pieces)
            for n, centre in enumerate(layout["doors"], start=1):
                wall = next(w for w, line in pieces if line.distance(shapely.Point(centre)) < 1e-6)
                openings._fill(model, container, wall, door_type, maps, centre, f"{apartment.Name} door {n}")

            walls = shapely.union_all([existing, built, columns])
            zone = ifcopenshell.api.root.create_entity(model, ifc_class="IfcZone", name=apartment.Name)
            zone.LongName = long_name
            members, centres = [], []
            for n, (room_name, group, shape) in enumerate(layout["rooms"], start=1):
                area = shape.intersection(floor).difference(walls)
                area = max(getattr(area, "geoms", [area]), key=lambda g: g.area)
                level, number = apartment.Name.split(".")
                room_id = f"{int(number)}{n}"
                room = interiors._space(model, container, spec, f"{level}.{room_id}", room_name, area, height,
                                        start=SET_OUT[room_id])
                ifcopenshell.api.classification.add_reference(model, products=[room], classification=uniclass,
                                                              identification=ROOM_CODES[room_name.rstrip(" 0123456789")][0],
                                                              name=ROOM_CODES[room_name.rstrip(" 0123456789")][1])
                ifcopenshell.api.classification.add_reference(model, products=[room], classification=din,
                                                              identification=group, name=_din_title(group))
                members.append(room)
                centre = area.representative_point() if not area.centroid.within(area) else area.centroid
                centres.append((centre.x, centre.y))
            ifcopenshell.api.system.assign_system(model, products=members, system=zone)
            _retag(model, apartment, members, centres)
            rooms += members
            ifcopenshell.api.root.remove_product(model, product=apartment)

    _mark_new_doors(model)
    print(f"  {_tag_new_doors(model)} new doors tagged on the plans")
    for rel in model.by_type("IfcRelAssociatesClassification"):     # the apartments' Uniclass code, now unused
        if not rel.RelatedObjects:
            reference = rel.RelatingClassification
            model.remove(rel)
            if reference.is_a("IfcClassificationReference") and not model.get_inverse(reference):
                model.remove(reference)
    results = ifc5d.qto.quantify(model, set(rooms), ifc5d.qto.rules["IFC4QtoBaseQuantities"])
    ifc5d.qto.edit_qtos(model, results)
    return model


def _retag(model, apartment, rooms, centres):
    """Move the apartment's plan tags to its rooms: one tag per room, at its centre, on the same drawing,
    with the same text and style. The apartment's own tags go with it."""
    for rel in list(apartment.ReferencedBy or ()):
        if not rel.is_a("IfcRelAssignsToProduct"):
            continue
        for tag in [o for o in rel.RelatedObjects if o.is_a("IfcAnnotation")]:
            group = next(r.RelatingGroup for r in tag.HasAssignments if r.is_a("IfcRelAssignsToGroup"))
            camera = next(o for r in group.IsGroupedBy for o in r.RelatedObjects
                          if o.is_a("IfcAnnotation") and o.ObjectType == "DRAWING")
            z = float(drawings._matrix(tag)[2][3])
            context = tag.Representation.Representations[0].ContextOfItems
            texts = [i.Literal for r in tag.Representation.Representations for i in r.Items if i.is_a("IfcTextLiteral")]
            properties = ifcopenshell.util.element.get_pset(tag, "EPset_Annotation") or {}
            properties.pop("id", None)
            for room, (x, y) in zip(rooms, centres):
                drawings.add_annotation(model, camera, "TEXT", annotation._at(x, y, z), context,
                                        [drawings.text_literal(model, t) for t in texts], product=room,
                                        properties=properties)
            ifcopenshell.api.root.remove_product(model, product=tag)


def _tag_new_doors(model):
    """A plan tag on each marked door that has none, on its storey's plan, as Chapter 62's doors have:
    the fit-out's and the basement's new doors were marked and scheduled, but not tagged, so 54 marks
    on A-601 led to no plan."""
    import ifcopenshell.geom
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    tagged = {r.RelatingProduct for r in model.by_type("IfcRelAssignsToProduct")
              if any(o.is_a("IfcAnnotation") for o in r.RelatedObjects)}
    cameras = [c for c in model.by_type("IfcAnnotation") if c.ObjectType == "DRAWING"
               and (ifcopenshell.util.element.get_pset(c, "EPset_Drawing") or {}).get("TargetView") == "PLAN_VIEW"]
    plan_context = drawings.context(model, "Plan", "PLAN_VIEW")
    added = 0
    for door in model.by_type("IfcDoor"):
        if not door.Tag or door in tagged:
            continue
        storey = ifcopenshell.util.element.get_container(door)
        while storey is not None and not storey.is_a("IfcBuildingStorey"):
            storey = ifcopenshell.util.element.get_aggregate(storey)
        camera = next((c for c in cameras if storey and f" {storey.Name.upper()} PLAN" in c.Name), None)
        if camera is None:
            print(f"  no plan for door {door.Tag}")
            continue
        x, y, _ = annotation._centre(settings, door)
        z = float(drawings._matrix(camera)[2][3]) - annotation.OFFSET
        drawings.add_annotation(model, camera, "TEXT", annotation._at(x, y, z), plan_context,
                                [drawings.text_literal(model, "{{Tag}}")], product=door,
                                properties={**annotation.TAG, "Symbol": "door-tag"})
        added += 1
    return added


def _mark_new_doors(model):
    """Marks for the new doors, continuing each storey's numbering: existing marks don't change."""
    import re
    import ifcopenshell.util.placement
    top = {}
    for door in model.by_type("IfcDoor"):
        if door.Tag:
            prefix, number = door.Tag.rsplit("-D", 1)
            top[prefix] = max(top.get(prefix, 0), int(number))
    new = [d for d in model.by_type("IfcDoor") if not d.Tag and standard.status(d) != "DEMOLISH"]
    key = lambda d: tuple(ifcopenshell.util.placement.get_local_placement(d.ObjectPlacement)[[1, 0], 3].round(2))  # noqa: E731
    for door in sorted(new, key=lambda d: (standard.mark(d), *key(d), d.Name)):
        prefix = standard.mark(door)
        top[prefix] = top.get(prefix, 0) + 1
        door.Tag = f"{prefix}-D{top[prefix]:03d}"


def _plan(wall):
    """A wall's footprint in plan, from its geometry."""
    import numpy as np
    import ifcopenshell.geom
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    verts = np.array(ifcopenshell.geom.create_shape(settings, wall).geometry.verts).reshape(-1, 3)
    return shapely.MultiPoint(verts[:, :2]).convex_hull


def _din_title(group):
    import s16_areas
    return s16_areas.GROUPS[group]
