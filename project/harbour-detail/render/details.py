"""Chapters 106 and 108: render a detail model close up, with its own IFC styles.

Run in Blender with Bonsai, in the background:

    blender -b --python details.py -- DET-03-eaves-bearing.ifc views.json <output folder> [--eevee] [--only NAME]

With --eevee it renders with EEVEE, ray tracing on, instead of Cycles, and adds "-eevee" to the file
names (Chapter 106, "Cycles or EEVEE"). --only renders one view. Each render is timed.

Unlike the market hall's render (Chapter 101), nothing here restyles the model: every element
renders with the surface style its material carries in the IFC, the colour, the reflectance,
the transparency and, for the brick, the image texture and its coordinates. That's the point of
Chapter 106: the look is in the model. The script adds only light and a camera, renders each of
the model's views in views.json, and checks the IFC is unchanged.

Licence: GPL-3.0-or-later.
"""
import hashlib
import json
import math
import pathlib
import sys
import time

import addon_utils
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MODEL, VIEWS, OUTDIR = argv[:3]
EEVEE = "--eevee" in argv
ONLY = argv[argv.index("--only") + 1] if "--only" in argv else None
before = hashlib.sha256(open(MODEL, "rb").read()).hexdigest()
views = json.load(open(VIEWS, encoding="utf-8"))
name = pathlib.Path(MODEL).stem

for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
import bonsai.tool as tool  # noqa: E402

# "Load Indexed Maps" (Project Setup's advanced options) is off by default; without it Bonsai
# doesn't read the texture coordinates stored in the IFC, and the brick has no UV map.
bpy.context.scene.BIMProjectProperties.load_indexed_maps = True
bpy.ops.bim.load_project(filepath=MODEL, should_start_fresh_session=False)
scene = bpy.context.scene
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if entity and (entity.is_a("IfcTypeObject") or entity.is_a("IfcSpatialElement") or obj.type != "MESH"):
        obj.hide_render = True
    elif entity and obj.type == "MESH":
        for slot in obj.material_slots:   # report what each element renders with
            if slot.material and slot.material.node_tree:
                images = [n.image.name for n in slot.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
                if images:
                    print(f"TEXTURE {entity.Name}: {slot.material.name} uses {images}")

world = bpy.data.worlds.new("Sky")
scene.world = world
nodes, links = world.node_tree.nodes, world.node_tree.links
nodes.clear()
sky = nodes.new("ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_disc = False
background = nodes.new("ShaderNodeBackground")
background.inputs["Strength"].default_value = views.get("sky", 0.25)
links.new(sky.outputs[0], background.inputs[0])
links.new(background.outputs[0], nodes.new("ShaderNodeOutputWorld").inputs[0])
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy, sun.data.angle = views.get("sun", 3.5), math.radians(1.0)
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.clip_start = 0.01
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
if EEVEE:
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.use_raytracing = True           # reflections and refraction traced, not faked from probes
    scene.eevee.use_shadows = True
    scene.eevee.taa_render_samples = views.get("samples", 64)
scene.view_settings.view_transform = "AgX"
scene.render.film_transparent = views.get("transparent", False)

for view in views["views"]:
    if view["model"] != name or (ONLY and view["name"] != ONLY):
        continue
    a, e = math.radians(view.get("sun_azimuth", 200)), math.radians(view.get("sun_elevation", 40))
    towards_sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = (-towards_sun).to_track_quat("-Z", "Y").to_euler()
    sky.sun_direction = towards_sun
    camera.location = view["camera"]
    camera.rotation_euler = (Vector(view["target"]) - Vector(view["camera"])).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = view["lens"]
    scene.cycles.samples = views.get("samples", 64)
    scene.render.resolution_x, scene.render.resolution_y = views.get("resolution", [1600, 1000])
    scene.view_settings.exposure = view.get("exposure", 0)
    scene.render.filepath = str(pathlib.Path(OUTDIR) / f"{view['name']}{'-eevee' if EEVEE else ''}.png")
    started = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"VIEW {view['name']} {'EEVEE' if EEVEE else 'Cycles'} {time.perf_counter() - started:.1f} s")

if hashlib.sha256(open(MODEL, "rb").read()).hexdigest() != before:
    sys.exit("The model changed during the render.")
print("DONE, model unchanged")
