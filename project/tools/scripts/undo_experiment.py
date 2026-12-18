"""Chapter 86: what tool.Ifc.Operator does for undo, shown by an operator without it.

    blender -b --python undo_experiment.py -- ARC-28-sustainability.ifc

Run with Blender and Bonsai, in the background, with the tool installed (Chapter 87). Loads the
model, then on Level 4: builds a test wall with the tool's operator and undoes it; then builds an
earlier wall with the tool's operator, and the test wall with a copy of the operator derived from
bpy.types.Operator alone, as a first add-on usually is, and undoes once more. Undo is Bonsai's,
IfcStore.undo(), as Ctrl+Z calls it; a background Blender can't run Ctrl+Z itself.

Licence: GPL-3.0-or-later.
"""
import sys

import bpy

model_path = sys.argv[sys.argv.index("--") + 1]

bpy.ops.bim.load_project(filepath=model_path)
import bonsai.tool as tool  # noqa: E402
from bonsai.bim.ifc import IfcStore  # noqa: E402
from bl_ext.user_default.corner_curtain_wall import operators  # noqa: E402

model = tool.Ifc.get()
storey = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 4")
tool.Spatial.set_default_container(storey)           # what the panel's container icon does
props = bpy.context.scene.corner_curtain_wall
props.mullion_type = str(next(t for t in model.by_type("IfcMemberType") if t.Name == "MU-60x200").id())
props.glass_type = str(next(t for t in model.by_type("IfcPlateType") if t.Name == "GL-40").id())
props.height = 3.0


class PlainAdd(bpy.types.Operator):
    """The same operator, without tool.Ifc.Operator: its work in execute, not _execute."""
    bl_idname = "corner_curtain_wall.add_plain"
    bl_label = "Add Corner Curtain Wall (plain)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        return operators.AddCornerCurtainWall._execute(self, context) or {"FINISHED"}


bpy.utils.register_class(PlainAdd)


def guide(name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(60, 10, 0), (60, 0, 0), (75, 0, 0)], [(0, 1), (1, 2)], [])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def walls(name):
    return len([w for w in tool.Ifc.get().by_type("IfcCurtainWall") if w.Name == name])


def build(run, name, x):
    """A test wall with its corner at x on Level 4, by the operator given."""
    props.name = name
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, 10, 0), (x, 0, 0), (x + 15, 0, 0)], [(0, 1), (1, 2)], [])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return run()


add, plain = bpy.ops.corner_curtain_wall.add, bpy.ops.corner_curtain_wall.add_plain
start = len(list(tool.Ifc.get()))


def state(when):
    print(f"{when:<44}{len(list(tool.Ifc.get())) - start:>+9}{walls('Earlier wall'):>9}{walls('Test wall'):>7}"
          f"{len(IfcStore.history):>9}")


print(f"{'':<44}{'Entities':>9}{'Earlier':>9}{'Test':>7}{'History':>9}")
print("1. The tool's operator, tool.Ifc.Operator")
build(add, "Test wall", 60)
state("   after the operator")
IfcStore.undo()
state("   after Ctrl+Z")
print("2. An earlier wall, then the plain operator")
build(add, "Earlier wall", 20)
state("   after the earlier wall")
build(plain, "Test wall", 60)
state("   after the plain operator")
IfcStore.undo()
state("   after Ctrl+Z")
