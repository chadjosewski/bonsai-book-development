"""Tests for the corner curtain wall builder (Chapter 85)."""
import itertools
import pathlib

import numpy as np
import pytest
import trimesh

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.validate

from corner_curtain_wall.core import CornerError, add_corner_curtain_wall, panels

SETTINGS = ifcopenshell.geom.settings()
SETTINGS.set("use-world-coords", True)
HARBOUR = pathlib.Path(__file__).resolve().parents[3] / "harbour"


def meshes(curtain_wall):
    out = {}
    for part in U.get_decomposition(curtain_wall):
        geometry = ifcopenshell.geom.create_shape(SETTINGS, part).geometry
        out[part] = trimesh.Trimesh(np.array(geometry.verts).reshape(-1, 3), np.array(geometry.faces).reshape(-1, 3))
    return out


def overlaps(curtain_wall, tolerance=1e-7):
    """Pairs of parts that share volume (touching is fine)."""
    parts = meshes(curtain_wall)
    found = []
    for (a, ma), (b, mb) in itertools.combinations(parts.items(), 2):
        lo, hi = np.maximum(ma.bounds[0], mb.bounds[0]), np.minimum(ma.bounds[1], mb.bounds[1])
        if np.any(hi - lo <= 1e-9):
            continue                                    # boxes don't overlap: no need for a boolean
        shared = trimesh.boolean.intersection([ma, mb], engine="manifold")
        if shared.volume > tolerance:
            found.append((a.Name, b.Name, shared.volume))
    return found


def test_panels():
    assert panels(6.0, 1.35) == pytest.approx([1.65, 1.35, 1.35, 1.65])
    widths = panels(48.0, 1.35)
    assert sum(widths) == pytest.approx(48.0)
    assert widths[0] == widths[-1] >= 0.75 * 1.35


@pytest.mark.parametrize("points", [
    [(0, 0), (12, 0)],                                   # straight
    [(0, 6), (0, 0), (12, 0)],                           # L, turning left
    [(0, 0), (12, 0), (12, 6), (0, 6)],                  # U
    [(0, 0), (8, 0), (8, 4), (16, 4)],                   # an inside and an outside corner
])
def test_valid_and_clean(setup, points):
    model, storey, mullion, glass = setup
    wall = add_corner_curtain_wall(model, storey, points, 3.4, mullion, glass)
    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(model, logger, express_rules=True)
    assert [s for s in logger.statements if s["level"] == "ERROR"] == []
    assert overlaps(wall) == []
    plates = [p for p in U.get_decomposition(wall) if p.is_a("IfcPlate")]
    glass_area = sum(meshes(wall)[p].area for p in plates) / 2      # both faces, ignoring the thin edges
    assert glass_area > 0.8 * 3.4 * sum(np.hypot(*np.subtract(q, p)) for p, q in zip(points, points[1:]))


def test_rotated(setup):
    model, storey, mullion, glass = setup
    c, s = np.cos(np.radians(30)), np.sin(np.radians(30))
    points = [(0, 0), (10 * c, 10 * s), (10 * c - 5 * s, 10 * s + 5 * c)]
    wall = add_corner_curtain_wall(model, storey, points, 3.4, mullion, glass)
    assert overlaps(wall) == []


@pytest.mark.parametrize("points, message", [
    ([(0, 0), (10, 0), (15, 5)], "right angle"),
    ([(0, 0), (1.5, 0)], "shorter"),
    ([(0, 0)], "two points"),
])
def test_refuses(setup, points, message):
    model, storey, mullion, glass = setup
    with pytest.raises(CornerError, match=message):
        add_corner_curtain_wall(model, storey, points, 3.4, mullion, glass)


@pytest.mark.skipif(not (HARBOUR / "ARC-05-envelope.ifc").exists(), reason="needs the Rheinhafen Quarter")
def test_matches_the_harbour_curtain_wall():
    """The tool rebuilds Level 1's south curtain wall exactly as build step 5 made it."""
    model = ifcopenshell.open(HARBOUR / "ARC-05-envelope.ifc")
    storey = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 1")
    above = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 2")
    mullion = next(t for t in model.by_type("IfcMemberType") if t.Name == "MU-60x200")
    glass = next(t for t in model.by_type("IfcPlateType") if t.Name == "GL-40")
    old = next(c for c in model.by_type("IfcCurtainWall") if c.Name == "Level 1 curtain wall south")
    new = add_corner_curtain_wall(model, storey, [(0.1, 6.0), (0.1, 0.1), (47.9, 0.1), (47.9, 6.0)],
                                  above.Elevation - storey.Elevation, mullion, glass)

    def boxes(wall):
        return sorted((p.is_a(), *np.round(np.r_[m.bounds[0], m.bounds[1]], 4)) for p, m in meshes(wall).items())

    assert boxes(new) == boxes(old)



def test_parts_take_their_kind_from_their_type(setup):
    """No part overrides its type's predefined type, or carries an object type of its own."""
    model, storey, mullion, glass = setup
    wall = add_corner_curtain_wall(model, storey, [(0, 6), (0, 0), (12, 0)], 3.4, mullion, glass)
    kinds = {(p.is_a(), p.PredefinedType, p.ObjectType, U.get_type(p).PredefinedType)
             for p in U.get_decomposition(wall)}
    assert kinds == {("IfcMember", None, None, "MULLION"), ("IfcPlate", None, None, "CURTAIN_PANEL")}


def test_millimetre_project():
    """The same wall in a project in millimetres: the types' sizes and the storey's elevation are in
    millimetres there, and the parts must come out in the same places."""
    from conftest import make_model

    def boxes(model, storey, mullion, glass):
        wall = add_corner_curtain_wall(model, storey, [(0, 6), (0, 0), (12, 0)], 3.4, mullion, glass)
        out = {}                                     # the geometry comes out in metres either way
        for part in U.get_decomposition(wall):
            verts = np.array(ifcopenshell.geom.create_shape(SETTINGS, part).geometry.verts).reshape(-1, 3)
            out[part.Name] = np.round(np.r_[verts.min(0), verts.max(0)], 6)
        return out

    metres = boxes(*make_model())
    model, storey, mullion, glass = make_model()
    for unit in model.by_type("IfcSIUnit"):
        if unit.UnitType == "LENGTHUNIT":
            unit.Prefix = "MILLI"
    profile = model.by_type("IfcRectangleProfileDef")[0]
    profile.XDim, profile.YDim = profile.XDim * 1000, profile.YDim * 1000
    for layer in model.by_type("IfcMaterialLayer"):
        layer.LayerThickness *= 1000
    storey.Elevation *= 1000
    millimetres = boxes(model, storey, mullion, glass)
    assert metres.keys() == millimetres.keys()
    for name in metres:
        assert np.allclose(metres[name], millimetres[name], atol=1e-6), name
