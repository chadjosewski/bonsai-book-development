"""ARC, step 31: the basement's rooms and parking, and Building B's spaces (BRIEF.md § 3).

The basement holds the car park (21 spaces), the plant, the bike store and the stores. Its south
strip, under Building A's street bay, is divided by IW-100 partitions on grid B into five rooms
off the walkway in front of the cores: the bike store, the apartments' stores, the offices'
stores, the water and sprinkler valve room and the district heating substation. The electrical
room is in the north-west of the car park, round the main switchboard that the electrical
model has placed there since its first issue. Each parking bay is a space of its own, PARKING,
2.5 x 5.0 m: nine along the north wall and twelve in three rows of three in front of the cores
and the east and west walls. Rooms and bays are numbered with the storey's code, U1.

Building B gets its spaces: the market hall's double-height part, the hall under the gallery, and
the gallery, numbered B-00 and B-01 so that they don't repeat Building A's numbers.

Both numberings fall outside the design-stage IDS's pattern, two digits, a dot and two digits,
which was written before anyone numbered a basement or a second building. The construction-stage
IDS (ids/RHQ-EIR-construction.ids) widens it, as proposed to the client.

The B1 plan's view is refitted to the whole basement. It was set up at step 18 on Building A's
footprint, like the floors above, and stopped at y = 26.4 m: the basement runs to 32 m, and the
electrical room, its door and nine bays are in that north strip. Its reference annotations are
made again for the new view, and sheet A-100's layout is written again at the new size.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.classification
import ifcopenshell.api.geometry
import ifcopenshell.api.root
import shapely
from shapely.geometry import box

import pathlib
import sys

import definitions as D
import kit
import layouts

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402
import s07_interiors as interiors
import s16_areas

CHECKPOINT = "ARC-31-basement-and-hall"

B1_PARTITIONS = [((0, 6.0), (48, 6.0)), ((8, 0), (8, 6.0)), ((24, 0), (24, 6.0)), ((32, 0), (32, 6.0)),
                 ((40, 0), (40, 6.0)), ((8, 27.0), (16, 27.0)), ((8, 27.0), (8, 32)), ((16, 27.0), (16, 32))]
B1_DOORS = [(4.0, 6.0), (18.0, 6.0), (28.0, 6.0), (36.0, 6.0), (44.0, 6.0), (12.0, 27.0)]
B1_ROOMS = [  # name, Uniclass, DIN 277, outline
    ("Bike store", ("SL_90_50_17", "Cycle storage spaces"), "NUF 7", box(0, 0, 8, 6)),
    ("Apartment stores", ("SL_90_50_84", "Storage rooms"), "NUF 7", box(8, 0, 24, 6)),
    ("Office stores", ("SL_90_50_84", "Storage rooms"), "NUF 4", box(24, 0, 32, 6)),
    ("Water and sprinkler valves", ("SL_55_70", "Water supply spaces"), "TF 8", box(32, 0, 40, 6)),
    ("District heating substation", ("SL_60_40", "Space heating and cooling spaces"), "TF 8", box(40, 0, 48, 6)),
    ("Electrical room", ("SL_70_30", "Electricity distribution and transmission spaces"), "TF 8", box(8, 27, 16, 32)),
]
BAY = (2.5, 5.0)
BAYS = ([(x, 27.0) for x in (0.5, 3.0, 5.5)] + [(16.5 + 2.5 * i, 27.0) for i in range(6)]
        + [(x, 11.0) for x in (0.5, 3.0, 5.5)] + [(16.5 + 2.5 * i, 11.0) for i in range(6)]
        + [(40.5 + 2.5 * i, 11.0) for i in range(3)])


def _space(model, container, spec, name, long_name, area, height, predefined="SPACE"):
    space = interiors._space(model, container, spec, name, long_name, area, height)
    space.PredefinedType = predefined
    return space


B1_VIEW = (24.0, 15.0), (64.0, 40.0)    # centre and size: y -5 to 35, the 0-32 m basement and the grid bubbles at -2
REFERENCES = ("GRID", "SECTION", "ELEVATION")


def refit_b1_plan(model):
    """Refit the B1 plan's view to the basement: move and resize its camera, make its reference
    annotations again for the new bounds, and write sheet A-100's layout at the new size."""
    camera = drawings.camera(model, "A B1 PLAN")
    (x, y), (width, height) = B1_VIEW
    block = camera.Representation.Representations[0].Items[0].TreeRootExpression
    block.XLength, block.YLength = width, height
    block.Position.Location.Coordinates = (-width / 2, -height / 2, block.Position.Location.Coordinates[2])
    matrix = drawings._matrix(camera)
    matrix[0, 3], matrix[1, 3] = x, y
    ifcopenshell.api.geometry.edit_object_placement(model, product=camera, matrix=matrix, is_si=True)
    group = drawings.drawing_group(camera)
    for element in list(group.IsGroupedBy[0].RelatedObjects):
        if element.is_a("IfcAnnotation") and element.ObjectType in REFERENCES:
            ifcopenshell.api.root.remove_product(model, product=element)
    drawings.sync_references(model, camera)
    sheet = next(d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SHEET" and d.Identification == "A-100")
    reference = next(r for r in sheet.HasDocumentReferences if r.Location == f"drawings/{camera.Name}.svg")
    layouts.write(sheet, "KMU-A1", "A1", [("DRAWING", reference, camera, 100.0, 60.0)])


def build(model):
    door_type = next(t for t in model.by_type("IfcDoorType") if t.Name == "DP-100-210")
    uniclass = next(c for c in model.by_type("IfcClassification") if c.Name == "Uniclass")
    din = next(c for c in model.by_type("IfcClassification") if c.Name == "DIN 277")
    made = []

    def classify(space, code, group):
        ifcopenshell.api.classification.add_reference(model, products=[space], classification=uniclass,
                                                      identification=code[0], name=code[1])
        ifcopenshell.api.classification.add_reference(model, products=[space], classification=din,
                                                      identification=group, name=s16_areas.GROUPS[group])
        made.append(space)

    # The basement.
    spec = next(s for s in D.STOREYS_A if s.name == "B1")
    container = kit.storey(model, "B1")
    height = spec.height - D.PODIUM_SLAB
    w = D.BASEMENT_WALL
    cores = shapely.union_all([box(D.GRID_X[a], D.GRID_Y["C"], D.GRID_X[b], D.GRID_Y["D"]) for a, b in D.CORE_BAYS.values()])
    floor = box(w, w, D.BASEMENT[0] - w, D.BASEMENT[1] - w).difference(cores)
    columns = interiors._columns(model, container)
    pieces, built = [], shapely.Polygon()
    for i, (start, end) in enumerate(B1_PARTITIONS, start=1):
        new = interiors._partition(model, container, floor.difference(built), columns, f"partition {i}", start, end,
                                   0.0, height)
        pieces += new
        built = shapely.union_all([built] + [line.buffer(D.PARTITION / 2, cap_style="flat") for _, line in new])
    interiors._join_partitions(model, pieces)
    maps = {}
    for n, centre in enumerate(B1_DOORS, start=1):
        wall = next(wl for wl, line in pieces if line.distance(shapely.Point(centre)) < 1e-6)
        interiors.openings._fill(model, container, wall, door_type, maps, centre, f"B1 door {n + 2}")
    walls = shapely.union_all([built, columns])
    rooms = shapely.Polygon()
    for n, (long_name, code, group, outline) in enumerate(B1_ROOMS, start=1):
        area = outline.intersection(floor).difference(walls)
        rooms = rooms.union(outline)
        classify(_space(model, container, spec, f"U1.{n:02d}", long_name, area, height), code, group)
    car_park = floor.difference(rooms).difference(walls)
    car_park = max(getattr(car_park, "geoms", [car_park]), key=lambda g: g.area)
    classify(_space(model, container, spec, f"U1.{len(B1_ROOMS) + 1:02d}", "Car park", car_park, height,
                    "PARKING"), ("SL_80_45_40", "Indoor vehicle parking spaces"), "NUF 7")
    for n, (x, y) in enumerate(BAYS, start=1):
        bay = box(x, y, x + BAY[0], y + BAY[1])
        classify(_space(model, container, spec, f"U1.{20 + n:02d}", f"Parking bay {n}", bay, 2.2, "PARKING"),
                 ("SL_80_45_40", "Indoor vehicle parking spaces"), "NUF 7")

    # Building B.
    x0, y0 = D.ORIGIN_B
    wall0, wall1 = D.thickness("MW-510"), D.thickness("MW-380")
    gallery_end = x0 + D.GALLERY_LENGTH
    hall = next(s for s in D.STOREYS_B if s.name == "Market hall")
    gallery = next(s for s in D.STOREYS_B if s.name == "Gallery")
    inner = box(x0 + wall0, y0 + wall0, x0 + D.FOOTPRINT_B[0] - wall0, y0 + D.FOOTPRINT_B[1] - wall0)
    hall_container, gallery_container = kit.storey(model, "Market hall", "Building B"), kit.storey(model, "Gallery", "Building B")
    under = inner.intersection(box(x0, y0, gallery_end, y0 + D.FOOTPRINT_B[1]))
    double = inner.difference(box(x0, y0, gallery_end, y0 + D.FOOTPRINT_B[1]))
    market = ("SL_20_50", "Commercial spaces")
    classify(_space(model, hall_container, hall, "B-00.01", "Market hall", double, D.EAVES_B), market, "NUF 4")
    classify(_space(model, hall_container, hall, "B-00.02", "Hall under the gallery", under,
                    gallery.elevation - D.thickness("TF-250")), market, "NUF 4")
    upper = box(x0 + wall1, y0 + wall1, gallery_end, y0 + D.FOOTPRINT_B[1] - wall1)
    classify(_space(model, gallery_container, gallery, "B-01.01", "Gallery café", upper,
                    D.EAVES_B - gallery.elevation), ("SL_20_50", "Commercial spaces"), "NUF 4")

    import ifc5d.qto
    ifc5d.qto.edit_qtos(model, ifc5d.qto.quantify(model, set(made), ifc5d.qto.rules["IFC4QtoBaseQuantities"]))
    import s29_fitout
    s29_fitout._mark_new_doors(model)
    print(f"  {s29_fitout._tag_new_doors(model)} new doors tagged on the plans")
    refit_b1_plan(model)
    return model
