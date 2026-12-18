"""Chapter 101: render the market hall from the model, with the look in look.json.

Run in a background Blender with Bonsai installed:
    blender -b --python market_hall.py -- MODEL.ifc look.json OUT.png

The script reads the IFC and never writes it. Everything the look can change is
Blender-only: camera, sun, sky, exposure, render settings and the appearance of
materials. It checks the model's SHA-256 before and after, and refuses a look
with any other key, so an agent tuning the look can't change the design.
Licence: GPL-3.0-or-later.
"""
import hashlib
import json
import math
import sys

import addon_utils
import bpy
from mathutils import Vector

ALLOWED = {"camera", "sun", "sky", "exposure", "samples", "resolution", "materials", "unmaterialled", "note"}

argv = sys.argv[sys.argv.index("--") + 1:]
MODEL, LOOK, OUT = argv[:3]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


look = json.load(open(LOOK, encoding="utf-8"))
if extra := set(look) - ALLOWED:
    sys.exit(f"look.json may only set {sorted(ALLOWED)}; not {sorted(extra)}")
before = sha256(MODEL)

for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
import bonsai.tool as tool  # noqa: E402
import ifcopenshell.util.element as element  # noqa: E402

bpy.ops.bim.load_project(filepath=MODEL, should_start_fresh_session=False)
scene = bpy.context.scene

# Show the building as designed: new and kept elements, not demolished ones,
# and nothing that isn't physical.
HIDE = ("IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcGrid", "IfcVirtualElement")
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if not entity:
        continue
    status = [v.get("Status") for v in element.get_psets(entity).values() if v.get("Status")]
    demolished = any("DEMOLISH" in s for s in status)
    if entity.is_a("IfcTypeObject") or any(entity.is_a(c) for c in HIDE) or demolished:
        obj.hide_render = True

# Materials: Blender-side appearance only. Each element takes the first of its
# IFC materials that the look describes, in the look's order (so a roof shows
# its timber deck from inside, and a floor its screed). Elements with no IFC
# material take one by class from "unmaterialled".
looks = {}
for name, settings in look.get("materials", {}).items():
    material = bpy.data.materials.new(f"Look {name}")
    bsdf = material.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*settings["base_color"], 1)
    bsdf.inputs["Roughness"].default_value = settings.get("roughness", 0.8)
    bsdf.inputs["Metallic"].default_value = settings.get("metallic", 0)
    bsdf.inputs["Transmission Weight"].default_value = settings.get("transmission", 0)
    looks[name] = material
order = list(looks)
unlooked = set()
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if obj.type != "MESH" or not entity or obj.hide_render or not entity.is_a("IfcElement"):
        continue
    names = {m.Name for m in element.get_materials(entity)}
    chosen = next((n for n in order if n in names), None)
    if not chosen:
        chosen = next((v for k, v in look.get("unmaterialled", {}).items() if entity.is_a(k)), None)
    if chosen in looks:
        obj.data = obj.data.copy()
        obj.data.materials.clear()
        obj.data.materials.append(looks[chosen])
        obj.material_slots[0].link = "DATA"
        if look["materials"][chosen].get("transmission"):
            # Thin glazing: let sunlight through to the hall (Cycles traces no
            # caustics, so refractive glass would otherwise cast full shadow).
            obj.visible_shadow = False
    else:
        unlooked.update(names or {entity.is_a()})
print("LOOK: no look for", sorted(unlooked))

# Sky and sun. Project north is +Y.
world = bpy.data.worlds.new("Look sky")
scene.world = world
nodes, links = world.node_tree.nodes, world.node_tree.links
nodes.clear()
sky = nodes.new("ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_disc = False
background = nodes.new("ShaderNodeBackground")
background.inputs["Strength"].default_value = look["sky"]["strength"]
links.new(sky.outputs[0], background.inputs[0])
links.new(background.outputs[0], nodes.new("ShaderNodeOutputWorld").inputs[0])


def direction(azimuth, elevation):
    az, el = math.radians(azimuth), math.radians(elevation)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))


s = look["sun"]
sun = bpy.data.objects.new("Look sun", bpy.data.lights.new("Look sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy = s["energy"]
sun.data.color = s.get("color", (1.0, 1.0, 1.0))
sun.data.angle = math.radians(s.get("angle", 0.6))
sun.rotation_euler = (-direction(s["azimuth"], s["elevation"])).to_track_quat("-Z", "Y").to_euler()

# Camera: level, with lens shift, so verticals stay vertical.
c = look["camera"]
camera = bpy.data.objects.new("Look camera", bpy.data.cameras.new("Look camera"))
scene.collection.objects.link(camera)
camera.location = c["location"]
aim = Vector(c["target"]) - Vector(c["location"])
camera.rotation_euler = (math.radians(90), 0, math.atan2(aim.y, aim.x) - math.pi / 2)
camera.data.lens = c["lens"]
camera.data.shift_y = c.get("shift_y", 0)
scene.camera = camera

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = look.get("samples", 64)
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = look.get("resolution", [1200, 800])
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = look.get("exposure", 0)
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)

if sha256(MODEL) != before:
    sys.exit("The model changed during the render.")
print("RENDERED", OUT, "model unchanged", before[:12])
