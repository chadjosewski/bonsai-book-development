"""SIT, step 3: the external works (BRIEF.md § 3, external works; V2-PLAN phase 6).

The landscape architect's construction issue, in the site model beside the survey:

- Paving: the frontage along Hafenstraße, the forecourt between the buildings (the fire brigade's
  and the market hall's deliveries), the yard over the basement's podium and its strip down the
  west side, the yard behind the warehouse, the quay walk north of the ramps, the driveway from the
  alley to the ramps, and the path and parking bays east of the warehouse. Each is a slab with its
  own build-up, its top surface the designed levels.
- Levels: the paving meets every building's doors and the ramps' top at ±0.00 and falls 1:50 away
  from the buildings, from the ramp cut's walls and from the plot's side boundaries, so the water
  runs north and off the quay walk's edge into the planted strip. The frontage falls to the street
  at 1:60. Computed this way, the surface leaves two hollows, the forecourt between the two
  buildings and the narrow path down Building A's west side: a channel drain runs along each one's
  valley to a gully, which drains to the public sewer in Hafenstraße.
- Kerbs: flush edge restraints between surfaces of different build-up, so the water runs across
  them; precast wheel stops at the parking bays.
- The planted strip on the quay edge, at the existing ground's levels: the four plane trees stand in
  it, and nothing is dug or filled inside their root protection areas.
- The five surface parking bays east of the warehouse, one of them accessible, as spaces.
- Eight more cycle stands in the yard north of Building A, the library's Velo 2, beside the
  eight in front of the warehouse that the architecture model has had since ARC-11.

IFC4 has no paving, kerb or planting classes (IFC 4.3 adds IfcPavement, IfcKerb and VEGETATION):
here paving is IfcSlab USERDEFINED PAVING, kerbs IfcBuildingElementProxy USERDEFINED KERB and the
planting IfcGeographicElement USERDEFINED PLANTING, the usual IFC4 stand-ins.

Licence: GPL-3.0-or-later.
"""
import math
import pathlib
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, box

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.type

import consult as C
import definitions as D
import kit
import s01_survey as S

CHECKPOINT = "SIT-03-external-works"
LIBRARY = HERE.parent.parent / "harbour" / "library" / "manufacturer" / "RAD-Velo2.ifc"

FALL = 1 / 50                       # away from walls
FRONTAGE_FALL = 1 / 60              # to the street
EAST = D.PLOT[0] - D.WEST_MARGIN    # the east boundary, on the alley
QUAY_EDGE = 35.0                    # the paving stops here; the planted strip runs on to the quay wall

BUILDING_A = box(0.0, 0.0, *D.FOOTPRINT_A)
BUILDING_B = box(D.ORIGIN_B[0], D.ORIGIN_B[1], D.ORIGIN_B[0] + D.FOOTPRINT_B[0], D.FOOTPRINT_B[1])
RAMP_X = 67.08                      # the ramps' top, where the driveway starts
RAMP_CUT = box(D.FOOTPRINT_A[0], 20.6, RAMP_X, 32.0)   # the open cut's walls, outside faces
WALLS = shapely.union_all([BUILDING_A.exterior, BUILDING_B.exterior, RAMP_CUT.exterior,
                           LineString([(-D.WEST_MARGIN, 0.0), (-D.WEST_MARGIN, QUAY_EDGE)]),
                           LineString([(EAST, 0.0), (EAST, QUAY_EDGE)]),
                           LineString([(-D.WEST_MARGIN, 0.0), (EAST, 0.0)])])

# name, (x0, y0, x1, y1), build-up (name, thickness), surfaces, Uniclass system
B_X1 = D.ORIGIN_B[0] + D.FOOTPRINT_B[0]
AREAS = [
    ("Frontage", (-D.WEST_MARGIN, -D.BUILDING_LINE_SETBACK, EAST, 0.0), "Granite slabs on mortar", 0.28),
    ("Forecourt", (D.FOOTPRINT_A[0], 0.0, D.ORIGIN_B[0], 20.6), "Concrete blocks, heavy duty", 0.50),
    ("West path", (-D.WEST_MARGIN, 0.0, 0.0, D.FOOTPRINT_A[1]), "Concrete slabs on grit", 0.30),
    ("Podium yard", (-D.WEST_MARGIN, D.FOOTPRINT_A[1], D.FOOTPRINT_A[0], QUAY_EDGE), "Concrete slabs on pedestals", 0.30),
    ("Yard behind the warehouse", (D.ORIGIN_B[0], D.FOOTPRINT_B[1], EAST, 20.6), "Concrete blocks, heavy duty", 0.50),
    ("Driveway", (RAMP_X, 20.6, EAST, 32.0), "Asphalt", 0.55),
    ("Quay walk", (D.FOOTPRINT_A[0], 32.0, EAST, QUAY_EDGE), "Concrete slabs on grit", 0.30),
    ("East path", (B_X1, 0.0, B_X1 + 2.5, D.FOOTPRINT_B[1]), "Concrete slabs on grit", 0.30),
    ("Parking bays", (B_X1 + 2.5, 0.0, EAST, D.FOOTPRINT_B[1]), "Asphalt", 0.55),
]
# The kerbs between surfaces, flush: (name, start, end).
KERBS = [
    ("Kerb at the planted strip", (-D.WEST_MARGIN, QUAY_EDGE), (EAST, QUAY_EDGE)),
    ("Kerb at the frontage", (-D.WEST_MARGIN, 0.0), (EAST, 0.0)),
    ("Kerb south of the driveway", (RAMP_X, 20.6), (EAST, 20.6)),
    ("Kerb north of the driveway", (RAMP_X, 32.0), (EAST, 32.0)),
    ("Kerb west of the parking bays", (B_X1 + 2.5, 0.0), (B_X1 + 2.5, D.FOOTPRINT_B[1])),
    ("Kerb north of the parking bays", (B_X1, D.FOOTPRINT_B[1]), (EAST, D.FOOTPRINT_B[1])),
]
BAYS = [3.5, 2.5, 2.5, 2.5, 2.5]    # widths, south to north; the first is the accessible bay
STANDS = [(4.0 + 1.0 * i, 18.6) for i in range(8)]     # in the yard, clear of the service doors, 1.0 m apart
# The valleys the levels leave (check_levels.py finds them): name, x, from y, to y, the gully's y.
VALLEYS = [("Forecourt", (D.FOOTPRINT_A[0] + D.ORIGIN_B[0]) / 2, 3.4, 17.2, 15.6),
           ("West path", -D.WEST_MARGIN / 2, 0.75, D.FOOTPRINT_A[1], 1.4)]
SEWER_Y = -5.0                      # the public surface water sewer, under the street
GRID = 1.0                          # the surfaces' mesh spacing


def level(x, y):
    """The designed paving level at (x, y), project z."""
    if y < 0.0:
        return round(y * FRONTAGE_FALL, 4)
    return round(-FALL * WALLS.distance(shapely.Point(x, y)), 4)


def surface_solid(x0, y0, x1, y1, top, thickness):
    """A closed triangulated solid over a rectangle: its top follows top(x, y), its bottom is that
    less the thickness."""
    xs = np.linspace(x0, x1, max(2, math.ceil((x1 - x0) / GRID) + 1))
    ys = np.linspace(y0, y1, max(2, math.ceil((y1 - y0) / GRID) + 1))
    nx, ny = len(xs), len(ys)
    tops = [(x, y, top(x, y)) for y in ys for x in xs]
    verts = tops + [(x, y, z - thickness) for x, y, z in tops]
    n = len(tops)
    at = lambda i, j: j * nx + i
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            faces += [[a, b, c], [a, c, d], [n + a, n + c, n + b], [n + a, n + d, n + c]]
    ring = [at(i, 0) for i in range(nx)] + [at(nx - 1, j) for j in range(1, ny)] \
        + [at(i, ny - 1) for i in range(nx - 2, -1, -1)] + [at(0, j) for j in range(ny - 2, 0, -1)]
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        faces += [[a, n + a, n + b], [a, n + b, b]]
    return verts, faces


def element(model, ifc_class, name, site, verts, faces, predefined_type="USERDEFINED", object_type=None):
    product = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name, predefined_type=predefined_type)
    if object_type:
        product.ObjectType = object_type
    ifcopenshell.api.spatial.assign_container(model, products=[product], relating_structure=site)
    kit.place(model, product)
    ifcopenshell.api.geometry.assign_representation(model, product=product, representation=S.mesh(model, verts, faces))
    return product


def build(model):
    site = model.by_type("IfcSite")[0]
    ifcopenshell.api.attribute.edit_attributes(model, product=model.by_type("IfcProject")[0],
                                               attributes={"Phase": "Construction"})
    new = []
    materials = {}

    def material(name):
        if name not in materials:
            materials[name] = ifcopenshell.api.material.add_material(model, name=name, category="paving")
        return materials[name]

    # 1. Paving.
    for name, (x0, y0, x1, y1), build_up, thickness in AREAS:
        slab = element(model, "IfcSlab", name, site, *surface_solid(x0, y0, x1, y1, level, thickness),
                       object_type="PAVING")
        ifcopenshell.api.material.assign_material(model, products=[slab], material=material(build_up))
        pset = ifcopenshell.api.pset.add_pset(model, product=slab, name="Pset_SlabCommon")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": True, "LoadBearing": False})
        pset = ifcopenshell.api.pset.add_pset(model, product=slab, name="RHQ_ExternalWorks")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "BuildUp": build_up, "Depth": thickness, "Area": round((x1 - x0) * (y1 - y0), 2),
            "Fall": "1:60 to the street" if y1 <= 0 else "1:50 away from walls and boundaries"})
        new.append(slab)

    # 2. Kerbs, flush with the paving on both sides.
    for name, start, end in KERBS:
        (sx, sy), (ex, ey) = start, end
        w = 0.075
        if sy == ey:
            outline = (min(sx, ex), sy - w, max(sx, ex), sy + w)
        else:
            outline = (sx - w, min(sy, ey), sx + w, max(sy, ey))
        kerb = element(model, "IfcBuildingElementProxy", name, site,
                       *surface_solid(*outline, lambda x, y: level(x, min(max(y, -0.01), QUAY_EDGE)), 0.30),
                       object_type="KERB")
        ifcopenshell.api.material.assign_material(model, products=[kerb], material=material("Granite kerb, 150 mm"))
        new.append(kerb)

    # 3. The parking bays, with a wheel stop each.
    y = 0.25
    for n, width in enumerate(BAYS, start=1):
        bay = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSpace", name=f"P.{n:02d}",
                                                  predefined_type="PARKING")
        bay.LongName = "Accessible parking bay" if n == 1 else "Parking bay"
        ifcopenshell.api.aggregate.assign_object(model, products=[bay], relating_object=site)
        x0 = B_X1 + 2.5
        kit.place(model, bay, x0, y, level(x0 + 2.5, y + width / 2))
        ifcopenshell.api.geometry.assign_representation(model, product=bay, representation=kit.extrusion(
            model, [(0.0, 0.0), (5.0, 0.0), (5.0, width), (0.0, width)], 2.5))
        stop = element(model, "IfcBuildingElementProxy", f"P.{n:02d} wheel stop", site,
                       *surface_solid(x0 + 0.6, y + width / 2 - 0.9, x0 + 0.75, y + width / 2 + 0.9,
                                      lambda x, yy: level(x, yy) + 0.10, 0.10), object_type="KERB")
        ifcopenshell.api.material.assign_material(model, products=[stop], material=material("Precast concrete"))
        new += [bay, stop]
        y += width

    # 4. The planted strip, at the existing ground's levels, a 300 mm layer of topsoil.
    planting = element(model, "IfcGeographicElement", "Planted strip on the quay", site,
                       *surface_solid(-D.WEST_MARGIN, QUAY_EDGE + 0.075, EAST, S.QUAY, S.ground, 0.30),
                       object_type="PLANTING")
    pset = ifcopenshell.api.pset.add_pset(model, product=planting, name="RHQ_ExternalWorks")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
        "BuildUp": "Topsoil 300 mm on the existing ground, no level changes within the trees' root protection areas",
        "Planting": "Native shrubs and grasses; takes the yard's run-off", "Area": round((EAST + D.WEST_MARGIN) * (S.QUAY - QUAY_EDGE - 0.075), 2)})
    new.append(planting)

    # 5. The hollows' drainage: a channel drain along each valley, a gully at its low point, and a
    #    pipe to the public surface water sewer under Hafenstraße.
    drainage = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionSystem")
    drainage.Name, drainage.PredefinedType = "Surface water", "STORMWATER"
    channel = C.element_type(model, "IfcPipeSegmentType", "CH-100", "GUTTER")
    gully = C.element_type(model, "IfcWasteTerminalType", "GULLY-300", "GULLYSUMP")
    pipe = C.element_type(model, "IfcPipeSegmentType", "SW-DN150", "RIGIDSEGMENT")
    for name, x, y0, y1, low_y in VALLEYS:
        low = level(x, low_y)
        parts = [C.segment(model, "IfcPipeSegment", channel, site, (x, y0, low - 0.15), (x, y1, low - 0.15),
                           (0.15, 0.15), f"{name} channel drain"),
                 C.box(model, "IfcWasteTerminal", gully, site, (x, low_y, low - 0.9), (0.45, 0.45, 0.9), f"{name} gully"),
                 C.segment(model, "IfcPipeSegment", pipe, site, (x, low_y, -1.2), (x, SEWER_Y, -1.2 - 0.01 * (low_y - SEWER_Y)),
                           (0.16,), f"{name} drain to the street sewer")]
        ifcopenshell.api.system.assign_system(model, products=parts, system=drainage)
        new += parts

    # 6. Cycle stands in the yard, from the library.
    source = ifcopenshell.open(str(LIBRARY))
    stand_type = ifcopenshell.api.project.append_asset(model, library=source,
                                                       element=source.by_type("IfcFurnitureType")[0])
    for n, (x, y) in enumerate(STANDS, start=1):
        stand = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurniture", name=f"Yard cycle stand {n}",
                                                    predefined_type="USERDEFINED")
        stand.ObjectType = "BICYCLE_STAND"
        ifcopenshell.api.spatial.assign_container(model, products=[stand], relating_structure=site)
        kit.place(model, stand, x, y, level(x, y), (0.0, 1.0))
        ifcopenshell.api.type.assign_type(model, related_objects=[stand], relating_type=stand_type)
        new.append(stand)

    kit.status(model, new, "NEW")
    return model
