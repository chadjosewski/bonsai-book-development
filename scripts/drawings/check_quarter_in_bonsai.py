"""Check the meshes a reader actually opens, without saving the IFC or the blend file.

    blender -b --python-exit-code 1 --python scripts/drawings/check_quarter_in_bonsai.py -- project/harbour/ARC-33-construction-issue.ifc

Use a profile with Bonsai enabled. Probe only the named wall so a closed door, glass
or a retained demolition object cannot conceal a missing cut in the masonry.
Licence: GPL-3.0-or-later.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def mesh(product):
    import bonsai.tool as tool

    obj = tool.Ifc.get_object(product)
    assert obj and obj.type == "MESH" and obj.data.vertices, product.Name
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())


def points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def hit(obj, start, end):
    local = obj.matrix_world.inverted()
    start, end = local @ Vector(start), local @ Vector(end)
    return obj.ray_cast(start, end - start, distance=(end - start).length)[0]


def openings(model):
    import ifcopenshell.util.placement as placement

    windows = [w for w in model.by_type("IfcWindow") if (w.Name or "").startswith("Market hall window ")]
    assert len(windows) == 35
    for window in windows:
        mesh(window)
        opening = window.FillsVoids[0].RelatingOpeningElement
        wall = mesh(opening.VoidsElements[0].RelatingBuildingElement)
        at = placement.get_local_placement(window.ObjectPlacement)
        # Probe the centre, the round shoulder and the two spandrels 150 mm below the crown.
        for x, solid in ((.8, False), (.5, False), (.1, True), (1.5, True)):
            z = window.OverallHeight - .15
            a, b = [(at @ [x, y, z, 1])[:3] for y in (-1., 1.)]
            assert hit(wall, a, b) == solid, (window.Tag, x, z)
    print("Bonsai: 35 round-headed openings, 140 masonry probes passed")


def entrances(elements):
    import ifcopenshell.util.placement as placement

    for side in ("south", "north"):
        door = elements["Market hall entrance " + side]
        obj = mesh(door)
        opening = door.FillsVoids[0].RelatingOpeningElement
        wall = mesh(opening.VoidsElements[0].RelatingBuildingElement)
        at = placement.get_local_placement(door.ObjectPlacement)

        def probe(target, x, z, start=-1., end=1.):
            a, b = [(at @ [x, y, z, 1])[:3] for y in (start, end)]
            return hit(target, a, b)

        for x, z, solid in ((.05, .02, False), (3.55, .02, False), (1.8, 3.1, False),
                            (.1, 2.95, True), (3.5, 2.95, True), (1.8, 3.2, True)):
            assert probe(wall, x, z) == solid, (door.Tag, x, z)
        for x in (.3, 1.2, 2.4, 3.3):
            assert probe(obj, x, 1.), (door.Tag, "lower glass")
        for x in (1.764, 1.836):
            assert probe(obj, x, 1., .08, .14) and probe(obj, x, 1., .29, .36), (door.Tag, "pulls")
        assert probe(obj, 1.6, 3.), (door.Tag, "fanlight")
        print(f"Bonsai: {door.Tag}, threshold, arched masonry, glazing and pulls checked")


def lifts(model):
    import ifcopenshell.util.element as element

    for short, x, stops in (("West", 14.5, 5), ("East", 38.5, 8)):
        levels = set()
        for wall in model.by_type("IfcWall"):
            if wall.Name != f"{short} lift shaft wall south":
                continue
            obj = mesh(wall)
            level = element.get_container(wall)
            levels.add(level.Name)
            z = level.Elevation
            for dx, dz, solid in ((0, .05, False), (0, 2.15, False), (0, 2.25, True),
                                  (-.55, 1, False), (.55, 1, False), (-.65, 1, True), (.65, 1, True)):
                assert hit(obj, (x + dx, 13, z + dz), (x + dx, 15, z + dz)) == solid, (
                    wall.Name, level.Name, dx, dz)
        assert len(levels) == stops and (short != "East" or {"Level 4", "Level 5"} <= levels)
        print(f"Bonsai: {short} shaft, {len(levels)} landing cuts checked")


def bridge(elements):
    deck = points(mesh(elements["Bridge floor"]))
    for name, x, y, z in (("Building A", 48, 8.4, 4.5), ("warehouse", 57, 7., 4.2)):
        edge = [p for p in deck if abs(p.x - x) < .001]
        door = elements["Bridge door, " + name]
        vertices = points(mesh(door))
        for measure, expected in ((min(p.y for p in edge), y - 1.5), (max(p.y for p in edge), y + 1.5),
                                  (max(p.z for p in edge), z), (min(p.y for p in vertices), y - 1.1),
                                  (max(p.y for p in vertices), y + 1.1), (min(p.z for p in vertices), z),
                                  (max(p.z for p in vertices), z + 2.6)):
            assert abs(measure - expected) < .001, (name, measure, expected)
        wall = mesh(door.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement)
        for dy, dz, solid in ((-1., 1., False), (1., 1., False), (0, 2.5, False), (0, 2.7, True),
                              (-1.2, 1., True), (1.2, 1., True)):
            assert hit(wall, (x - 1, y + dy, z + dz), (x + 1, y + dy, z + dz)) == solid, (name, dy, dz)
        print(f"Bonsai: {door.Tag}, threshold +{z:.3f} m, deck extends 400 mm each side")


def main():
    path = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True)
    assert "FINISHED" in bpy.ops.bim.load_project(filepath=str(path))
    import bonsai.tool as tool

    bpy.context.view_layer.update()
    model = tool.Ifc.get()
    elements = {e.Name: e for e in model.by_type("IfcElement")}
    for name in ("Market hall stair", "Market hall stair handrail", "Market hall stair balustrade",
                 "Gallery guard rail", "Market hall lift", "West core lift", "East core lift"):
        mesh(elements[name])
    openings(model)
    entrances(elements)
    lifts(model)
    bridge(elements)
    print("Bonsai: Quarter mesh checks passed")


if __name__ == "__main__":
    main()
