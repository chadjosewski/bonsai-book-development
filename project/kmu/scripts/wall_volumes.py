# Chapter 81: compute wall volumes from geometry and compare them with the stored quantities.
# Run outside Blender:  python wall_volumes.py 58-validated.ifc

import sys

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E
import ifcopenshell.util.selector
import ifcopenshell.util.shape

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()

for wall in ifcopenshell.util.selector.filter_elements(model, "IfcWall"):
    shape = ifcopenshell.geom.create_shape(settings, wall)
    computed = ifcopenshell.util.shape.get_volume(shape.geometry)
    stored = E.get_pset(wall, "Qto_WallBaseQuantities", "NetVolume")
    storey = E.get_container(wall).Name
    print(f"{wall.GlobalId}  {storey:<12} computed {computed:7.3f} m³  stored {stored:7.3f} m³")
