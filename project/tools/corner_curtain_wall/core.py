"""A curtain wall along a polyline that turns its corners in glass, as parametric IFC.

Everything here is IfcOpenShell and nothing is Blender, so the same function runs in a script,
in a test, behind a Blender operator (Chapter 86) and behind an MCP tool (Chapter 88).

The wall follows its *glass line*: the polyline through the middle of the glass. Panels are set
out from the outer face of each corner on a fixed module, with an equal make-up panel at each end
of a run no narrower than three quarters of a module. At a corner there's no post: the glass of
the run that leaves the corner runs through to the outer face, and the glass of the run that
arrives stops against it; the transoms do the same. A run's free end gets an end mullion.

Licence: GPL-3.0-or-later.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.representation
import ifcopenshell.util.unit

TOLERANCE = 1e-6


class CornerError(ValueError):
    """The polyline can't be built: a corner isn't square, a run is too short, a type is wrong."""


@dataclass(frozen=True)
class Sizes:
    mullion_width: float        # across the façade
    mullion_depth: float        # through the façade
    glass: float                # glass thickness

    @classmethod
    def from_types(cls, mullion_type, glass_type, scale: float = 1.0) -> "Sizes":
        """The sizes in metres; `scale` is the project's length unit in metres (0.001 in millimetres)."""
        profiles = ifcopenshell.util.element.get_material(mullion_type)
        if not profiles or not profiles.is_a("IfcMaterialProfileSet"):
            raise CornerError(f"{mullion_type.Name} has no material profile set")
        profile = profiles.MaterialProfiles[0].Profile
        if not profile.is_a("IfcRectangleProfileDef"):        # hollow rectangles are rectangles too
            raise CornerError(f"{mullion_type.Name}'s profile is a {profile.is_a()}, not a rectangle")
        layers = ifcopenshell.util.element.get_material(glass_type)
        if not layers or not layers.is_a("IfcMaterialLayerSet"):
            raise CornerError(f"{glass_type.Name} has no material layer set")
        return cls(profile.XDim * scale, profile.YDim * scale,
                   sum(l.LayerThickness for l in layers.MaterialLayers) * scale)


def panels(run: float, module: float) -> list[float]:
    """Panel widths along a run: full modules, and an equal make-up panel at each end no narrower
    than 3/4 of a module."""
    if run < 1.5 * module:
        raise CornerError(f"a run of {run:.3f} m is shorter than one and a half modules")
    full = int((run - 1.5 * module + TOLERANCE) // module)
    end = (run - full * module) / 2
    return [end] + [module] * full + [end]


def check_outline(points) -> list[tuple[tuple[float, float], tuple[float, float], float]]:
    """The runs of an open polyline, as (start, unit direction, length); every corner square."""
    points = [tuple(map(float, p)) for p in points]
    if len(points) < 2:
        raise CornerError("a curtain wall needs at least two points")
    runs = []
    for p, q in zip(points, points[1:]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        length = math.hypot(dx, dy)
        if length < TOLERANCE:
            raise CornerError(f"two points coincide at {p}")
        runs.append((p, (dx / length, dy / length), length))
    for (_, a, _), (_, b, _) in zip(runs, runs[1:]):
        if abs(a[0] * b[0] + a[1] * b[1]) > 1e-4:
            raise CornerError("every corner must be a right angle")
    return runs


def _context(model):
    context = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    if context is None:
        raise CornerError("the model has no Model/Body/MODEL_VIEW context")
    return context


def _place(model, element, origin, x_axis, z_axis):
    x, z = np.array(x_axis, float), np.array(z_axis, float)
    matrix = np.eye(4)
    matrix[:3, 0], matrix[:3, 1], matrix[:3, 2], matrix[:3, 3] = x, np.cross(z, x), z, origin
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix)


def _part(model, ifc_class, element_type, container, name, predefined_type):
    element = ifcopenshell.api.root.create_entity(model, ifc_class=ifc_class, name=name,
                                                  predefined_type=predefined_type)
    ifcopenshell.api.type.assign_type(model, related_objects=[element], relating_type=element_type)
    ifcopenshell.api.spatial.assign_container(model, products=[element], relating_structure=container)
    return element


def _parametric(model, element, engine):
    pset = ifcopenshell.api.pset.add_pset(model, product=element, name="EPset_Parametric")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Engine": engine})


def _member(model, element_type, container, origin, axis, across, length, name, predefined_type):
    """A member from its type's profile, centred on its axis, `length` along `axis` from `origin`,
    the profile's width along `across`, as Bonsai's Member Tool makes it (cardinal point 5)."""
    element = _part(model, "IfcMember", element_type, container, name, predefined_type)
    _place(model, element, origin, across, axis)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.CardinalPoint = 5
    profile = usage.ForProfileSet.MaterialProfiles[0].Profile
    body = ifcopenshell.api.geometry.add_profile_representation(
        model, context=_context(model), profile=profile, depth=length, cardinal_point=5)
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbProfile")
    return element


def _plate(model, element_type, container, start, end, outward, height, thickness, name):
    """Glass as Bonsai's Plate Tool draws it: an upright outline from `start` to `end` on the glass
    line, offset to the glass's inner face, `height` high, its layers building `outward` through the glass."""
    element = _part(model, "IfcPlate", element_type, container, name, "CURTAIN_PANEL")
    start, end = np.array(start, float), np.array(end, float)
    if np.cross(outward, end - start)[2] < 0:          # keep the outline's y axis pointing up
        start, end = end, start
    along = (end - start) / np.linalg.norm(end - start)
    width = float(np.linalg.norm(end - start))
    _place(model, element, start, along, outward)
    usage = ifcopenshell.util.element.get_material(element, should_skip_usage=False)
    usage.DirectionSense = "POSITIVE"
    body = ifcopenshell.api.geometry.add_slab_representation(
        model, context=_context(model), depth=thickness, direction_sense="POSITIVE",
        polyline=[(0.0, 0.0), (width, 0.0), (width, height), (0.0, height)])
    ifcopenshell.api.geometry.assign_representation(model, product=element, representation=body)
    _parametric(model, element, "Bonsai.DumbLayer3")
    return element


def add_corner_curtain_wall(model, container, points, height, mullion_type, glass_type, module=1.35,
                            elevation=None, name="Curtain wall", wall_type=None):
    """Add an IfcCurtainWall along the glass line `points` (plan, metres), `height` high from
    `elevation` in metres (the container's elevation if not given), and return it. Works in a project in
    metres or millimetres: sizes from the types and the storey's elevation are converted.

    `mullion_type` is an IfcMemberType with a rectangular profile; `glass_type` an IfcPlateType
    with a layer set; `wall_type` an optional IfcCurtainWallType.
    """
    runs = check_outline(points)
    # Everything here is in metres; the types and the storey are in the project's unit.
    scale = ifcopenshell.util.unit.calculate_unit_scale(model)
    sizes = Sizes.from_types(mullion_type, glass_type, scale)
    z0 = float(container.Elevation) * scale if elevation is None else float(elevation)
    g, w, h, t = sizes.glass / 2, sizes.mullion_width / 2, sizes.mullion_depth / 2, sizes.mullion_width
    if height < 4 * t:
        raise CornerError(f"a curtain wall {height:.3f} m high is too low for its transoms")

    curtain_wall = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCurtainWall", name=name)
    if wall_type is not None:
        ifcopenshell.api.type.assign_type(model, related_objects=[curtain_wall], relating_type=wall_type)
    ifcopenshell.api.spatial.assign_container(model, products=[curtain_wall], relating_structure=container)
    _place(model, curtain_wall, (0.0, 0.0, z0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))

    parts, n = [], len(runs)
    # At each corner the shorter run's glass and transoms run through to the outer face and the
    # longer run's stop against them, so the long runs keep their setting-out; a tie goes to the
    # run that leaves the corner.
    through = {c: (c - 1 if runs[c - 1][2] < runs[c][2] - TOLERANCE else c) for c in range(1, n)}
    for k, (start, d, length) in enumerate(runs):
        corner_at_start, corner_at_end = k > 0, k < n - 1
        # Which way is out? The side the corner turns away from: for a run that turns left at
        # its end (or came from a right turn) the outside is on its right, and vice versa.
        turn = None
        if corner_at_end:
            nxt = runs[k + 1][1]
            turn = d[0] * nxt[1] - d[1] * nxt[0]
        elif corner_at_start:
            prv = runs[k - 1][1]
            turn = prv[0] * d[1] - prv[1] * d[0]
        outward = np.array([d[1], -d[0], 0.0]) if (turn is None or turn > 0) else np.array([-d[1], d[0], 0.0])
        along, up = np.array([d[0], d[1], 0.0]), np.array([0.0, 0.0, 1.0])
        p0 = np.array([start[0], start[1], z0])

        def at(s, z=0.0):
            return p0 + along * s + np.array([0.0, 0.0, z])

        # Panels from the outer face of each corner: the run is longer by half the depth there.
        widths = panels(length + (h if corner_at_start else 0) + (h if corner_at_end else 0), module)
        joints, s = [], -(h if corner_at_start else 0.0)
        for width in widths:
            joints.append((s, s + width))
            s += width
        through_at_start = corner_at_start and through[k] == k
        through_at_end = corner_at_end and through[k + 1] == k
        label = f"{name} run {k + 1}"
        for i, (a, b) in enumerate(joints):
            a, b = max(a, 0.0), min(b, length)
            if i == 0:
                a = (-g if through_at_start else g) if corner_at_start else 2 * w
            else:
                a += w
            if i == len(joints) - 1:
                b = (length + g if through_at_end else length - g) if corner_at_end else length - 2 * w
            else:
                b -= w
            parts.append(_plate(model, glass_type, container, at(a, t) - outward * g, at(b, t) - outward * g,
                                outward, height - 2 * t, sizes.glass, f"{label} glass {i + 1}"))
            if i > 0:
                parts.append(_member(model, mullion_type, container, at(joints[i][0], t), up, along,
                                     height - 2 * t, f"{label} mullion {i}", "MULLION"))
        if not corner_at_start:
            parts.append(_member(model, mullion_type, container, at(w, t), up, along, height - 2 * t,
                                 f"{label} mullion start", "MULLION"))
        if not corner_at_end:
            parts.append(_member(model, mullion_type, container, at(length - w, t), up, along, height - 2 * t,
                                 f"{label} mullion end", "MULLION"))
        a = (-h if through_at_start else h) if corner_at_start else 0.0
        b = (length + h if through_at_end else length - h) if corner_at_end else length
        for z, which in [(w, "bottom"), (height - w, "top")]:
            parts.append(_member(model, mullion_type, container, at(a, z), along, up, b - a,
                                 f"{label} transom {which}", "MULLION"))
    ifcopenshell.api.aggregate.assign_object(model, products=parts, relating_object=curtain_wall)
    pset = ifcopenshell.api.pset.add_pset(model, product=curtain_wall, name="Pset_CurtainWallCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": True})
    return curtain_wall
