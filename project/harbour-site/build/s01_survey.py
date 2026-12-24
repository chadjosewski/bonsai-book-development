"""SIT, step 1: the surveyor's site model (BRIEF.md § 3 and § 7, Vermessung Weber).

What a surveyor delivers before design starts: the existing ground as a triangulated terrain,
the quay wall, and the four plane trees, in a model of its own with the project's georeferencing,
so it lines up with the architecture model wherever it's opened. The same survey's points go out
as a CSV file in map coordinates (project/harbour/survey/). Every element's Status is EXISTING.
Chapter 45 links it, checks it and reads the site's levels from it.

Licence: GPL-3.0-or-later.
"""
import csv
import math
import pathlib
import sys

import numpy as np
from scipy.spatial import Delaunay

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.unit

import definitions as D
import kit
import s01_setup

CHECKPOINT = "SIT-01-survey"
POINTS_FILE = HERE.parent.parent / "harbour" / "survey" / "RHQ-VMW-ZZ-ZZ-SU-SIT-0001.csv"

AREA = (-6.0, 104.0, -8.0, 43.0)        # x0, x1, y0, y1: the plot, the street in front and the quay edge
STREET = -3.0                           # the plot's street boundary; the kerb is 2.5 m further out
KERB = -5.5
QUAY = 43.0                             # the quay wall's top edge, the plot's north boundary
QUAY_TOP, QUAY_BOTTOM = -0.82, -6.0     # the quay wall's coping and its foot in the harbour basin
TREES = [(10.0, 38.5, 0.95, 9.3, 14.0, True), (30.0, 38.5, 1.10, 10.2, 15.0, True),
         (64.0, 38.5, 1.40, 12.0, 16.8, True), (82.0, 38.5, 0.85, 8.6, 13.3, True)]   # x, y, girth, crown, height, kept


def ground(x, y):
    """The existing ground, project z: falls 0.80 m from the plot's street boundary to the quay,
    with the small undulations of an old yard. The street and its pavement are 50 mm lower."""
    z = -D.STREET_FALL_TO_QUAY * (y - STREET) / (QUAY - STREET) + 0.035 * math.sin(x / 7.3) * math.cos(y / 5.1)
    if y < STREET:
        z -= 0.05
    if y < KERB:
        z -= 0.12
    return round(z, 3)


def to_map(x, y, z):
    a, b = D.map_x_axis()
    return D.ORIGIN[0] + a * x - b * y, D.ORIGIN[1] + b * x + a * y, D.ORIGIN[2] + z


def survey_points():
    """The surveyor's points: a jittered 5 m grid over the yard, the kerb, the warehouse and shed
    corners at ground level, the quay coping and the trees. Code, project x, y, z."""
    rng = np.random.default_rng(1928)
    points = []
    x0, x1, y0, y1 = AREA
    xb0, yb0 = D.ORIGIN_B
    xb1, yb1 = xb0 + D.FOOTPRINT_B[0], yb0 + D.FOOTPRINT_B[1]
    sx0, sx1, sy0, sy1 = D.SHED
    for gx in np.arange(x0, x1 + 0.1, 5.0):
        for gy in np.arange(y0, y1 - 0.4, 5.0):
            x, y = gx + rng.uniform(-1.2, 1.2), gy + rng.uniform(-1.2, 1.2)
            if xb0 - 0.3 < x < xb1 + 0.3 and yb0 - 0.3 < y < yb1 + 0.3:
                continue
            if sx0 - 0.3 < x < sx1 + 0.3 and sy0 - 0.3 < y < sy1 + 0.3:
                continue
            if x0 <= x <= x1 and y0 <= y <= y1:
                points.append(("GR", x, y, ground(x, y)))
    for x in np.arange(x0, x1 + 0.1, 10.0):
        points.append(("KB", x, KERB, ground(x, KERB + 0.01)))
        points.append(("QW", x, QUAY, QUAY_TOP))
    for x, y in [(xb0, yb0), (xb1, yb0), (xb1, yb1), (xb0, yb1), (sx0, sy1), (sx1, sy1), (sx0, sy0)]:
        points.append(("BLD", x, y, ground(x, y)))
    for x, y, *_ in TREES:
        points.append(("TR", x, y, ground(x, y)))
    for x in (x0, x1):
        for y in (y0, y1 - 0.01):
            points.append(("GR", x, y, ground(x, y)))
    return points


def write_points(points):
    POINTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(POINTS_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Point", "Code", "Easting", "Northing", "Height", "Remark"])
        remarks = {"GR": "ground", "KB": "kerb, top", "QW": "quay wall, coping", "BLD": "building corner, ground",
                   "TR": "tree, trunk centre"}
        for i, (code, x, y, z) in enumerate(points, start=1001):
            e, n, h = to_map(x, y, z)
            remark = remarks[code]
            if code == "TR":
                tree = next(t for t in TREES if abs(t[0] - x) < 1e-6 and abs(t[1] - y) < 1e-6)
                remark += f", Platanus x hispanica, girth {tree[2]:.2f} m, crown {tree[3]:.1f} m, height {tree[4]:.1f} m"
            w.writerow([i, code, f"{e:.3f}", f"{n:.3f}", f"{h:.3f}", remark])


def mesh(model, vertices, faces):
    body = kit.context(model, "Body", "MODEL_VIEW")
    item = model.createIfcTriangulatedFaceSet(
        model.createIfcCartesianPointList3D([[float(c) for c in v] for v in vertices]), None, True,
        [[int(i) + 1 for i in f] for f in faces], None)
    return model.createIfcShapeRepresentation(body, "Body", "Tessellation", [item])


def tree_mesh(model, girth, crown, height):
    """A trunk and a crown, low-poly, around the trunk's foot."""
    r = girth / (2 * math.pi)
    verts, faces, n = [], [], 8
    for i in range(n):
        a = 2 * math.pi * i / n
        # The trunk runs up into the crown, whose underside is 0.8 of its width below the top.
        verts += [(r * math.cos(a), r * math.sin(a), 0.0), (r * math.cos(a), r * math.sin(a), height - 0.7 * crown)]
    for i in range(n):
        j = (i + 1) % n
        faces += [(2 * i, 2 * j, 2 * j + 1), (2 * i, 2 * j + 1, 2 * i + 1)]
    base = len(verts)
    c, rc, cz = crown / 2, crown / 2, height - 0.4 * crown      # the crown is 0.8 as deep as it is wide
    rings, seg = 4, 10
    verts.append((0.0, 0.0, cz + rc * 0.8))
    for k in range(1, rings):
        phi = math.pi * k / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((rc * math.sin(phi) * math.cos(a), rc * math.sin(phi) * math.sin(a), cz + rc * 0.8 * math.cos(phi)))
    verts.append((0.0, 0.0, cz - rc * 0.8))
    top, bottom = base, len(verts) - 1
    ring = lambda k, i: base + 1 + (k - 1) * seg + i % seg
    for i in range(seg):
        faces.append((top, ring(1, i), ring(1, i + 1)))
        for k in range(1, rings - 1):
            faces += [(ring(k, i), ring(k + 1, i), ring(k + 1, i + 1)), (ring(k, i), ring(k + 1, i + 1), ring(k, i + 1))]
        faces.append((ring(rings - 1, i), bottom, ring(rings - 1, i + 1)))
    return verts, faces


def build(model=None):
    model = ifcopenshell.api.project.create_file(version=D.SCHEMA)
    model.header.file_description.description = (f"ViewDefinition [{D.MVD}]",)
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name=D.PROJECT)
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={
        "LongName": "Rheinhafen Quarter, Karlsruhe: site survey", "Phase": "Survey"})
    ifcopenshell.api.unit.assign_unit(model, units=[
        ifcopenshell.api.unit.add_si_unit(model, unit_type="LENGTHUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="AREAUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="VOLUMEUNIT")])
    kit.contexts(model)
    s01_setup._georeference(model)
    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Rheinhafen Quarter")
    site.RefElevation = D.ORIGIN[2]
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    kit.place(model, site)

    points = survey_points()
    write_points(points)
    xy = np.array([(x, y) for _, x, y, _ in points])
    z = np.array([p[3] for p in points])
    tri = Delaunay(xy)
    terrain = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGeographicElement", name="Existing ground",
                                                  predefined_type="TERRAIN")
    ifcopenshell.api.spatial.assign_container(model, products=[terrain], relating_structure=site)
    kit.place(model, terrain)
    ifcopenshell.api.geometry.assign_representation(model, product=terrain, representation=mesh(
        model, np.c_[xy, z], tri.simplices))
    elements = [terrain]

    for i, (x, y, girth, crown, height, kept) in enumerate(TREES, start=1):
        tree = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGeographicElement", name=f"Plane tree {i}",
                                                   predefined_type="USERDEFINED")
        tree.ObjectType = "TREE"
        ifcopenshell.api.spatial.assign_container(model, products=[tree], relating_structure=site)
        kit.place(model, tree, x, y, ground(x, y))
        ifcopenshell.api.geometry.assign_representation(model, product=tree, representation=mesh(
            model, *tree_mesh(model, girth, crown, height)))
        pset = ifcopenshell.api.pset.add_pset(model, product=tree, name="VMW_Tree")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "Species": "Platanus x hispanica", "Girth": girth, "CrownDiameter": crown, "Height": height,
            "Protected": True, "Kept": kept})
        elements.append(tree)

    quay = ifcopenshell.api.root.create_entity(model, ifc_class="IfcWall", name="Quay wall", predefined_type="RETAININGWALL")
    ifcopenshell.api.spatial.assign_container(model, products=[quay], relating_structure=site)
    kit.place(model, quay, AREA[0], QUAY, QUAY_BOTTOM)
    ifcopenshell.api.geometry.assign_representation(model, product=quay, representation=kit.extrusion(
        model, [(0.0, 0.0), (AREA[1] - AREA[0], 0.0), (AREA[1] - AREA[0], 1.2), (0.0, 1.2)], QUAY_TOP - QUAY_BOTTOM))
    kit.status(model, [quay], "EXISTING")
    return model
