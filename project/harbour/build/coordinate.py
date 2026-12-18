"""Shared help for the construction-stage coordination steps (V2-PLAN phase 6): the boxes other
models' elements occupy, and moving a small element to the nearest place clear of them.

A coordination step reads the other disciplines' current issues, as a consultant reads them from
the CDE, and works to their boxes: axis-aligned bounding boxes per element, which overstate a round
pipe a little and are quick. The clash run that checks the result (Chapter 68's IfcClash) works to
the true shapes.

Licence: GPL-3.0-or-later.
"""
import multiprocessing

import numpy as np

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.placement


def boxes(path, keep=lambda element: True):
    """{element name: (min xyz, max xyz)} for every element with a body in the model at path."""
    model = ifcopenshell.open(str(path)) if not isinstance(path, ifcopenshell.file) else path
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    elements = [e for e in model.by_type("IfcElement") if e.Representation and not e.is_a("IfcFeatureElement") and keep(e)]
    out = []
    if not elements:
        return out
    iterator = ifcopenshell.geom.iterator(settings, model, multiprocessing.cpu_count(), include=elements)
    if iterator.initialize():
        while True:
            shape = iterator.get()
            verts = np.array(shape.geometry.verts).reshape(-1, 3)
            element = model.by_id(shape.id)
            out.append((element.GlobalId, element.Name, verts.min(axis=0), verts.max(axis=0)))
            if not iterator.next():
                break
    return out


def overlaps(lo, hi, obstacles, gap=0.02):
    return any(np.all(lo < b_hi + gap) and np.all(hi > b_lo - gap) for _, _, b_lo, b_hi in obstacles)


def clear_spot(centre, size, obstacles, inside=None, step=0.15, reach=1.5):
    """The nearest (x, y) to centre where a box of size (w, d, h), its base at centre's z, touches no
    obstacle and, if a shapely polygon is given, stays inside it. None if there is none within reach."""
    from shapely.geometry import box as plan_box
    w, d, h = size
    x0, y0, z0 = centre
    near = [o for o in obstacles if o[2][2] < z0 + h + 0.05 and o[3][2] > z0 - 0.05
            and o[2][0] < x0 + reach + w and o[3][0] > x0 - reach - w and o[2][1] < y0 + reach + d and o[3][1] > y0 - reach - d]
    offsets = sorted(((dx, dy) for dx in np.arange(-reach, reach + 1e-9, step) for dy in np.arange(-reach, reach + 1e-9, step)),
                     key=lambda o: o[0] ** 2 + o[1] ** 2)
    for dx, dy in offsets:
        x, y = x0 + dx, y0 + dy
        lo, hi = np.array([x - w / 2, y - d / 2, z0]), np.array([x + w / 2, y + d / 2, z0 + h])
        if inside is not None and not inside.contains(plan_box(lo[0], lo[1], hi[0], hi[1])):
            continue
        if not overlaps(lo, hi, near):
            return x, y
    return None


def move(model, element, x, y):
    matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
    matrix[0, 3], matrix[1, 3] = x, y
    import ifcopenshell.api.geometry
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix, is_si=True)


class Obstacles:
    """Many boxes, tested at once: obstacles.hit(lo, hi) is True if the box lo..hi touches any."""

    def __init__(self, boxes_list, gap=0.02):
        self.names = [b[1] for b in boxes_list]
        self.lo = np.array([b[2] for b in boxes_list]).reshape(-1, 3) - gap
        self.hi = np.array([b[3] for b in boxes_list]).reshape(-1, 3) + gap

    def hits(self, lo, hi):
        mask = np.all(self.lo < hi, axis=1) & np.all(self.hi > lo, axis=1)
        return [self.names[i] for i in np.nonzero(mask)[0]]

    def hit(self, lo, hi):
        return bool(np.any(np.all(self.lo < hi, axis=1) & np.all(self.hi > lo, axis=1)))

    def clear(self, lo, hi, inside=None, step=0.15, reach=1.5):
        """The smallest (dx, dy) that moves the box lo..hi clear, staying inside a polygon if given."""
        from shapely.geometry import box as plan_box
        offsets = sorted(((dx, dy) for dx in np.arange(-reach, reach + 1e-9, step)
                          for dy in np.arange(-reach, reach + 1e-9, step)), key=lambda o: o[0] ** 2 + o[1] ** 2)
        for dx, dy in offsets:
            shift = np.array([dx, dy, 0.0])
            a, b = lo + shift, hi + shift
            if inside is not None and not inside.contains(plan_box(a[0], a[1], b[0], b[1])):
                continue
            if not self.hit(a, b):
                return dx, dy
        return None
