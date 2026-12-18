"""SIT, step 2: a laser scan of the warehouse's walls (Chapter 96).

The surveyor scanned the warehouse from outside before the refurbishment. This book can't ship a
real scan, so this step makes one: points on the outer faces of the warehouse walls as modelled in
ARC-08, with 3 mm of noise, and two departures from the model that a real 1928 building would
have. The south wall's face is 45 mm further south than drawn, and the east gable leans out 4 mm
per metre of height. The full scan goes to scan/RHQ-VMW-warehouse-scan.ply, as a surveyor would
deliver it; one point in ten goes into the site model as a point cloud, for reference in Bonsai.

Licence: GPL-3.0-or-later.
"""
import pathlib

import numpy as np

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.geom
import ifcopenshell.util.representation

HERE = pathlib.Path(__file__).resolve().parent
ARCHITECTURE = HERE.parent.parent / "harbour" / "ARC-08-warehouse-existing.ifc"
PLY = HERE.parent / "scan" / "RHQ-VMW-warehouse-scan.ply"
CHECKPOINT = "SIT-02-scan"

DENSITY = 120           # points per square metre of wall face
NOISE = 0.003
SOUTH_OFFSET = 0.045    # the south face, further south than modelled
EAST_LEAN = 0.004       # the east gable, out per metre of height


def wall_faces():
    """The warehouse walls' outer faces, as triangles, with each one's outward direction."""
    model = ifcopenshell.open(ARCHITECTURE)
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    triangles, normals = [], []
    for wall in model.by_type("IfcWall"):
        if not (wall.Name or "").startswith("Warehouse wall"):
            continue
        geometry = ifcopenshell.geom.create_shape(settings, wall).geometry
        verts = np.array(geometry.verts).reshape(-1, 3)
        for face in np.array(geometry.faces).reshape(-1, 3):
            a, b, c = verts[face]
            n = np.cross(b - a, c - a)
            n /= np.linalg.norm(n)
            # Outward faces only: horizontal normals on the warehouse's outer lines (x 57/89, y 0/14).
            if abs(n[2]) > 1e-6:
                continue
            centre = (a + b + c) / 3
            if (n[0] < -0.99 and abs(centre[0] - 57.0) < 1e-6) or (n[0] > 0.99 and abs(centre[0] - 89.0) < 1e-6) \
                    or (n[1] < -0.99 and abs(centre[1]) < 1e-6) or (n[1] > 0.99 and abs(centre[1] - 14.0) < 1e-6):
                triangles.append((a, b, c))
                normals.append(n)
    return np.array(triangles), np.array(normals)


def scan():
    rng = np.random.default_rng(1928)
    triangles, normals = wall_faces()
    points = []
    for (a, b, c), n in zip(triangles, normals):
        area = np.linalg.norm(np.cross(b - a, c - a)) / 2
        count = rng.poisson(area * DENSITY)
        r1, r2 = rng.random(count), rng.random(count)
        flip = r1 + r2 > 1
        r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
        p = a + np.outer(r1, b - a) + np.outer(r2, c - a)
        p += np.outer(rng.normal(0.0, NOISE, count), n)
        if n[1] < -0.99:
            p[:, 1] -= SOUTH_OFFSET
        if n[0] > 0.99:
            p[:, 0] += EAST_LEAN * p[:, 2]
        points.append(p)
    return np.vstack(points)


def write_ply(path, points):
    header = (f"ply\nformat binary_little_endian 1.0\ncomment Rheinhafen Quarter, warehouse exterior scan "
              f"(made by the book's build step), project coordinates in metres\nelement vertex {len(points)}\n"
              "property float x\nproperty float y\nproperty float z\nend_header\n")
    with open(path, "wb") as stream:
        stream.write(header.encode("ascii"))
        stream.write(points.astype("<f4").tobytes())


def build(model):
    points = scan()
    write_ply(PLY, points)
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    cloud = ifcopenshell.api.root.create_entity(model, ifc_class="IfcAnnotation",
                                                name="Laser scan, warehouse exterior, 2026-02 (1 point in 10)")
    cloud.ObjectType = "POINTCLOUD"
    site = model.by_type("IfcSite")[0]
    ifcopenshell.api.spatial.assign_container(model, products=[cloud], relating_structure=site)
    cloud.ObjectPlacement = model.createIfcLocalPlacement(None, model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint((0.0, 0.0, 0.0))))
    sample = np.round(points[::10], 4)
    representation = model.createIfcShapeRepresentation(body, "Body", "PointCloud",
                                                        [model.createIfcCartesianPointList3D(sample.tolist())])
    ifcopenshell.api.geometry.assign_representation(model, product=cloud, representation=representation)
    return model
