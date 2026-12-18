"""Plan footprints of a model's elements: each element's geometry, seen from above, as a polygon.

Shared by Chapter 103's spacing check and Chapter 105's plot plan, so both measure the same
shapes. A footprint is the union of the element's triangles seen from above: its exact silhouette in
plan, nozzles and all.

Licence: GPL-3.0-or-later.
"""
import numpy as np
import shapely
import shapely.geometry

import ifcopenshell
import ifcopenshell.geom

SETTINGS = ifcopenshell.geom.settings()
SETTINGS.set("use-world-coords", True)


def footprints(model, elements=None):
    """{element: (polygon, lowest z, highest z)} for every element with a body."""
    result = {}
    for element in elements if elements is not None else model.by_type("IfcElement"):
        if not element.Representation:
            continue
        # One shape at a time: the iterator shares geometry between elements of one type, and its
        # world coordinates aren't reliable for those, so each element is built on its own.
        shape = ifcopenshell.geom.create_shape(SETTINGS, element)
        verts = np.array(shape.geometry.verts).reshape(-1, 3)
        faces = np.array(shape.geometry.faces).reshape(-1, 3)
        triangles = [shapely.geometry.Polygon(verts[f, :2]) for f in faces]
        outline = shapely.union_all([tri.buffer(0.001) for tri in triangles if tri.area > 1e-6])
        if not outline.is_empty:
            result[element] = (outline.buffer(-0.001).simplify(0.005), float(verts[:, 2].min()), float(verts[:, 2].max()))
    return result
