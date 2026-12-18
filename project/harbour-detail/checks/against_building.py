"""Check each detail model against the building model it details, face by face (Chapter 108).

For each pair of a detail's element and the building's, compares the faces that both models
describe: where they agree, and by how much they don't.

    python against_building.py      # from project/harbour-detail/checks

Licence: GPL-3.0-or-later.
"""
import pathlib

import numpy as np

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U

HERE = pathlib.Path(__file__).resolve().parent
building = ifcopenshell.open(HERE.parents[1] / "harbour" / "ARC-28-sustainability.ifc")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
AXES = {"x": 0, "y": 1, "z": 2}

# detail file, detail element, building element, and the faces to compare: (axis, "min" or "max", what it is)
PAIRS = [
    ("DET-01-curtain-wall.ifc", "Mullion 1", "Level 1 mullion south 7", [("x", "min", "mullion's west face"), ("y", "max", "mullion's inner face")]),
    ("DET-01-curtain-wall.ifc", "Level 1 slab, edge", "Level 1 slab", [("z", "max", "finished floor"), ("z", "min", "slab's underside"), ("y", "min", "slab's edge")]),
    ("DET-02-roof-edge.ifc", "Roof slab", "Roof roof slab", [("z", "min", "roof slab's underside"), ("z", "max", "roof slab's top")]),
    ("DET-02-roof-edge.ifc", "ETICS render", "Level 5 external wall south", [("y", "min", "wall's outer face")]),
    ("DET-02-roof-edge.ifc", "Parapet coping", "Parapet south", [("z", "max", "parapet's top")]),
    ("DET-03-eaves-bearing.ifc", "Warehouse rafter 1 south", "Warehouse rafter 1 south", [("x", "min", "rafter's west face"), ("z", "min", "rafter's lowest point")]),
]


def box(model, name):
    element = next(e for e in model.by_type("IfcElement") if e.Name == name)
    verts = np.array(ifcopenshell.geom.create_shape(settings, element).geometry.verts).reshape(-1, 3)
    return element, verts.min(axis=0), verts.max(axis=0)


def concrete(element):
    """How far in from a layered wall's outer face its concrete layer starts."""
    usage = U.get_material(element)
    if usage and usage.is_a("IfcMaterialLayerSetUsage"):
        layers, depth = usage.ForLayerSet.MaterialLayers, 0.0
        for layer in layers:
            if layer.Material.Name == "Concrete":
                return depth
            depth += layer.LayerThickness
    return None


for detail_file, detail_name, building_name, faces in PAIRS:
    detail = ifcopenshell.open(HERE.parent / detail_file)
    _, d_lo, d_hi = box(detail, detail_name)
    _, b_lo, b_hi = box(building, building_name)
    for axis, side, what in faces:
        i = AXES[axis]
        d = (d_lo if side == "min" else d_hi)[i]
        b = (b_lo if side == "min" else b_hi)[i]
        flag = "" if abs(d - b) < 0.001 else f"  <- {abs(d - b) * 1000:.0f} mm"
        print(f"{detail_file[:6]} {what:<24} detail {d:8.3f}  building {b:8.3f}{flag}")

# The building's wall is one layered element: its concrete starts where its layers say.
detail = ifcopenshell.open(HERE.parent / "DET-02-roof-edge.ifc")
_, d_lo, _ = box(detail, "Level 5 south wall and parapet")
wall, b_lo, _ = box(building, "Level 5 external wall south")
b = b_lo[1] + concrete(wall)
flag = "" if abs(d_lo[1] - b) < 0.001 else f"  <- {abs(d_lo[1] - b) * 1000:.0f} mm"
print(f"DET-02 {'concrete, outer face':<24} detail {d_lo[1]:8.3f}  building {b:8.3f}{flag}")
