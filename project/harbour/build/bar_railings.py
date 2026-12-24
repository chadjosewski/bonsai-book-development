"""Building A's steel railings: upright bars between two rails (BRIEF.md § 5).

The balconies' balustrades and the guard rails in the French windows are the same railing: a flat top
rail, a bottom rail clear of the slab, a post at each end and corner, and bars whose clear gap stays
under GAP_LIMIT. Chapter 47 makes one by hand.

Licence: GPL-3.0-or-later.
"""
import math

import numpy as np

import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.style
from ifcopenshell.util.shape_builder import ShapeBuilder

import definitions as D
import kit

MATERIAL = "Steel, hot-dip galvanised"
FINISH = "Railing, dark grey"
COLOUR = (0.24, 0.25, 0.26)                                # dark grey, linear


def steel(model):
    """The railings' material, shared with the cycle stands' (Chapter 51)."""
    found = [m for m in model.by_type("IfcMaterial") if m.Name == MATERIAL]
    return found[0] if found else ifcopenshell.api.material.add_material(model, name=MATERIAL, category="steel")


def finish(model):
    """The coating's colour, on the railings themselves: the material's other uses keep theirs."""
    from arched_windows import _surface
    found = [s for s in model.by_type("IfcSurfaceStyle") if s.Name == FINISH]
    return found[0] if found else _surface(model, FINISH, COLOUR)


def bar_positions(length):
    """The bars' centres along a run between two posts, evenly spaced, no gap over the spacing."""
    clear = length - D.BAR_POST
    spaces = max(1, math.ceil(clear / D.BAR_SPACING))
    return [D.BAR_POST / 2 + clear * k / spaces for k in range(1, spaces)]


def railing(model, container, name, z, path, height, predefined_type):
    """A railing along `path` (plan), standing on `z`, its axis on the path."""
    element = ifcopenshell.api.root.create_entity(model, ifc_class="IfcRailing", name=name, predefined_type=predefined_type)
    element.Description = "Upright steel bars, hot-dip galvanised and powder-coated dark grey"
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
    origin = np.array(path[0], float)
    kit.place(model, element, origin[0], origin[1], z)
    points = [np.array(p, float) - origin for p in path]
    builder, solids = ShapeBuilder(model), []
    post, (rail_width, rail_depth), bar = D.BAR_POST, D.BAR_RAIL, D.BAR_SIZE
    square = lambda side, name: model.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName=name, XDim=side, YDim=side)
    post_profile, bar_profile = square(post, "Railing post"), square(bar, "Railing bar")
    flat = model.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName="Railing rail",
                               XDim=rail_width, YDim=rail_depth)
    top, foot = height - rail_depth, D.BAR_FOOT
    for x, y in points:
        solids.append(builder.extrude(post_profile, top, position=(x, y, 0.0)))
    for a, b in zip(points, points[1:]):
        length = float(np.linalg.norm(b - a))
        d = (b - a) / length
        across, along = (-d[1], d[0], 0.0), (d[0], d[1], 0.0)
        # The top rail runs over the posts and mitres nothing: each run starts and ends on a post's face.
        for level, start, end in ((top + rail_depth / 2, -post / 2, length + post / 2),
                                  (foot + rail_depth / 2, post / 2, length - post / 2)):
            first = a + d * start
            solids.append(builder.extrude(flat, end - start, position=(first[0], first[1], level),
                                          position_z_axis=along, position_x_axis=across))
        for t in bar_positions(length):
            p = a + d * t
            solids.append(builder.extrude(bar_profile, top - foot - rail_depth, position=(p[0], p[1], foot + rail_depth),
                                          position_x_axis=along))
    body = model.createIfcShapeRepresentation(kit.context(model, "Body", "MODEL_VIEW"), "Body", "SweptSolid", solids)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    ifcopenshell.api.style.assign_representation_styles(model, shape_representation=body, styles=[finish(model)])
    ifcopenshell.api.material.assign_material(model, products=[element], material=steel(model))
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name="Pset_RailingCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Height": height, "IsExternal": True})
    return element
