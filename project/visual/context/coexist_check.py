"""Chapter 82, "Add-ons and other tools": does render-only context coexist with Bonsai? (#142)

Run in a background Blender with Bonsai installed:
    blender -b --python coexist_check.py -- MODEL.ifc OUTDIR

1. Builds the chapter's context round the model with site_views.py (terrain and OpenStreetMap
   buildings), rendering no views.
2. Adds the two things the chapter's scripts don't make: procedural city blocks from Geometry Nodes
   (a grid of plots, each extruded to a random height), and a moving water surface for the basin
   from Blender's Ocean modifier.
3. Renders one small preview with all of it, then saves the IFC from Bonsai to OUTDIR and compares
   it with the original: the same entities, the same GlobalIds, no context leaked into the model.

Licence: GPL-3.0-or-later.
"""
import collections
import json
import pathlib
import runpy
import sys

import bpy

HERE = pathlib.Path(__file__).resolve().parent
argv = sys.argv[sys.argv.index("--") + 1:]
MODEL, OUTDIR = argv[:2]
out = pathlib.Path(OUTDIR)
out.mkdir(parents=True, exist_ok=True)

# 1. The chapter's context, no views.
no_views = out / "no-views.json"
no_views.write_text(json.dumps({"views": []}))
sys.argv = [sys.argv[0], "--", MODEL, str(no_views), str(out)]
runpy.run_path(str(HERE / "site_views.py"), run_name="__main__")
print("CHECK context built:", sum(1 for o in bpy.data.objects if o.name.startswith(("Terrain", "Plot ground")) or "(OpenStreetMap)" in o.name), "objects")

# 2a. Procedural blocks: Grid -> Scale Elements (plots with streets between) -> Extrude Mesh by a random height.
tree = bpy.data.node_groups.new("Procedural blocks", "GeometryNodeTree")
tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
n = tree.nodes
grid = n.new("GeometryNodeMeshGrid")
grid.inputs["Size X"].default_value = grid.inputs["Size Y"].default_value = 240
grid.inputs["Vertices X"].default_value = grid.inputs["Vertices Y"].default_value = 7
split = n.new("GeometryNodeSplitEdges")      # each plot on its own, so it shrinks about its own centre
scale = n.new("GeometryNodeScaleElements")
scale.inputs["Scale"].default_value = 0.7
height = n.new("FunctionNodeRandomValue")
height.data_type = "FLOAT"
floats = [i for i in height.inputs if i.type == "VALUE"]      # the float Min and Max (the node has one pair per type)
floats[0].default_value, floats[1].default_value = 9.0, 24.0  # metres
extrude = n.new("GeometryNodeExtrudeMesh")
extrude.mode = "FACES"
output = n.new("NodeGroupOutput")
tree.links.new(grid.outputs["Mesh"], split.inputs["Mesh"])
tree.links.new(split.outputs["Mesh"], scale.inputs["Geometry"])
tree.links.new(scale.outputs["Geometry"], extrude.inputs["Mesh"])
tree.links.new(next(o for o in height.outputs if o.type == "VALUE"), extrude.inputs["Offset Scale"])
tree.links.new(extrude.outputs["Mesh"], output.inputs["Geometry"])
blocks = bpy.data.objects.new("Context procedural blocks", bpy.data.meshes.new("blocks"))
bpy.context.scene.collection.objects.link(blocks)
blocks.location = (-260, 160, 0)   # out in the context, north-west of the plot
blocks.modifiers.new("Blocks", "NODES").node_group = tree

# 2b. Water: a plane over the basin with the Ocean modifier.
bpy.ops.mesh.primitive_plane_add(size=1, location=(46, 75, -3.4))
water = bpy.context.active_object
water.name = "Context basin water"
ocean = water.modifiers.new("Ocean", "OCEAN")
ocean.geometry_mode = "GENERATE"
ocean.size, ocean.spatial_size, ocean.resolution = 1.0, 120, 10
ocean.wave_scale, ocean.wind_velocity = 0.05, 4.0

depsgraph = bpy.context.evaluated_depsgraph_get()
for obj in (blocks, water):
    mesh = obj.evaluated_get(depsgraph).to_mesh()
    print(f"CHECK {obj.name}: {len(mesh.vertices):,} vertices, {len(mesh.polygons):,} faces")
    obj.evaluated_get(depsgraph).to_mesh_clear()

# 3. A small preview, then save from Bonsai and compare.
scene = bpy.context.scene
camera = bpy.data.objects.new("Coexist preview camera", bpy.data.cameras.new("Coexist preview camera"))
scene.collection.objects.link(camera)
camera.data.clip_end = 5000
scene.camera = camera
from mathutils import Vector  # noqa: E402

camera.location = Vector((330, -330, 260))          # high to the south-east, looking at the plot
camera.rotation_euler = (Vector((0, 60, 0)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type, camera.data.lens, camera.data.shift_y = "PERSP", 28, 0
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 960, 540
scene.render.filepath = str(out / "coexist-preview.png")
bpy.ops.render.render(write_still=True)

saved = out / "saved-by-bonsai.ifc"
bpy.ops.bim.save_project(filepath=str(saved), should_save_as=True)

import ifcopenshell  # noqa: E402

a, b = ifcopenshell.open(MODEL), ifcopenshell.open(str(saved))
count = lambda f: collections.Counter(e.is_a() for e in f)  # noqa: E731
ids = lambda f: {e.GlobalId for e in f.by_type("IfcRoot")}  # noqa: E731
diff = {k: (count(a)[k], count(b)[k]) for k in set(count(a)) | set(count(b)) if count(a)[k] != count(b)[k]}
print("CHECK entities", len(list(a)), "->", len(list(b)), "; classes that differ:", diff or "none")
print("CHECK GlobalIds identical:", ids(a) == ids(b))
leaked = [e.Name for e in b.by_type("IfcProduct") if e.Name and (e.Name.startswith(("Context", "Terrain", "Plot ground")) or "(OpenStreetMap)" in e.Name)]
print("CHECK context leaked into the IFC:", leaked or "none")
print("CHECK reopened in Bonsai:", bpy.ops.bim.load_project(filepath=str(saved)) == {"FINISHED"})
print("DONE")
