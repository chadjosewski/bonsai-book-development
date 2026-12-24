"""Render a finished project's views in Cycles, and save the scene for further work (Chapter 109).

    blender -b --python scripts/render/render_views.py -- MODEL.ifc look.json views.json OUTDIR [--blend SCENE.blend] [--usd SCENE.usd]

Bonsai loads the model (a federated one, so every discipline is in it). Everything the look and the
views set is Blender-only: the materials' appearance, the sky and sun, cameras, lights for interiors,
which classes a view leaves out. The IFC is read, never written: the script checks its SHA-256 at the
end, so a look tuned by hand or by an agent can't change the design (Chapter 101).

look.json:
  materials   {IFC material name: {base_color, roughness, metallic, transmission}}, matched in order
              an "underside" gives a slab a second finish on its downward faces
  types       {IFC type name: look material name}, before the materials: for a type whose first layer isn't what shows
  classes     {IFC class: look material name}, for elements whose own materials have no look
  hide        IFC classes never rendered; hide_names: element names never rendered
views.json:
  sky, sun, ground (a colour: a plane at grade, at ground_z), samples, resolution, and views: [{name, camera, target, lens, sun_azimuth, sun_elevation,
  exposure, hide (extra classes), ground (false: none), lights ([[x, y, z, watts], ...]: point lamps for interiors)}]

Each view gets a camera of its own, named after it, so the saved scene has them all: open it, pick a
camera, render. With --blend the scene is saved after the renders, beside the IFC it points to.

Licence: GPL-3.0-or-later.
"""
import hashlib
import json
import math
import os
import pathlib
import re
import sys

import addon_utils
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MODEL, LOOK, VIEWS, OUTDIR = argv[:4]
BLEND = argv[argv.index("--blend") + 1] if "--blend" in argv else None
look = json.load(open(LOOK, encoding="utf-8"))
views = json.load(open(VIEWS, encoding="utf-8"))
sha = lambda: hashlib.sha256(open(MODEL, "rb").read()).hexdigest()
before = sha()

for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
import bonsai.tool as tool  # noqa: E402
import ifcopenshell.util.element as element  # noqa: E402

# Start from an empty scene. Blender's startup file brings a 2 m cube at the origin, a 1,000 W point
# light and a camera; in the first scenes they rendered into the views and travelled with the
# handed-on scene. This is a dedicated background process, so clearing it can't touch anyone's work.
if not bpy.app.background:
    sys.exit("Run render_views.py in a background Blender (blender -b): it empties the scene first.")
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
for data in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
    for block in list(data):
        data.remove(block)
for collection in list(bpy.data.collections):
    bpy.data.collections.remove(collection)

# Keep the curve of the steel heads and the masonry reveals in close views.
# These settings affect the display mesh only, never the source IFC arcs.
props = tool.Project.get_project_props()
for setting in ("deflection_tolerance", "angular_tolerance"):
    if setting in views:
        setattr(props, setting, views[setting])
bpy.ops.bim.load_project(filepath=MODEL, should_start_fresh_session=False)
scene = bpy.context.scene

# --- materials -------------------------------------------------------------------------------
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ifc_looks import apply_slots, make_materials  # noqa: E402

looks = make_materials(look)
order = list(looks)
HIDE = tuple(look.get("hide", [])) + ("IfcStructuralItem", "IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcGrid", "IfcVirtualElement",
                                       "IfcPort", "IfcSpatialElement", "IfcTypeObject")
classes = {}            # object → IFC entity, for the views' own hide lists
unlooked = set()
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if not entity or not entity.is_a("IfcProduct"):
        if entity:                      # Bonsai's type samples stand at the origin: keep them out of the pictures
            obj.hide_render = True
        continue
    status = [v.get("Status") for v in element.get_psets(entity).values() if isinstance(v, dict) and v.get("Status")]
    if obj.type != "MESH" or any(entity.is_a(c) for c in HIDE) or any("DEMOLISH" in str(s) for s in status) \
            or getattr(entity, "Name", None) in look.get("hide_names", []):
        obj.hide_render = True
        continue
    classes[obj] = entity
    # Auto smooth, on every rendered mesh: smooth shading across faces that meet at under 30 degrees,
    # so a curved surface (a pipe, an elbow, a vessel) renders round, and sharper edges stay crisp.
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(30))
    names = [m.Name for m in element.get_materials(entity)]
    if apply_slots(obj, look, looks):
        continue
    names = [look.get("styles", {}).get(n, n) for n in names]
    kind = element.get_type(entity)
    chosen = look.get("types", {}).get(kind.Name if kind else None) or next((n for n in order if n in names), None)
    if not chosen:
        chosen = next((v for k, v in look.get("classes", {}).items() if entity.is_a(k)), None)
    if chosen not in looks:
        unlooked.update(names or {entity.is_a()})
        continue
    obj.data = obj.data.copy()
    obj.data.materials.clear()
    obj.data.materials.append(looks[chosen])
    obj.material_slots[0].link = "DATA"   # Bonsai may hang the IFC style on the object: the look wins
    if look["materials"][chosen].get("transmission"):
        obj.visible_shadow = False      # thin glazing lets the sun through (no caustics in Cycles)
print("LOOK: no look for", sorted(unlooked))

# --- sky, sun, render settings ---------------------------------------------------------------
world = bpy.data.worlds.new("Sky")
scene.world = world
nodes, links = world.node_tree.nodes, world.node_tree.links
nodes.clear()
sky = nodes.new("ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_disc = False
background = nodes.new("ShaderNodeBackground")
background.inputs["Strength"].default_value = views.get("sky", 0.4)
links.new(sky.outputs[0], background.inputs[0])
links.new(background.outputs[0], nodes.new("ShaderNodeOutputWorld").inputs[0])
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy, sun.data.angle = views.get("sun", 4.0), math.radians(0.6)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
if "--optix" in argv:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if any(d.use for d in prefs.devices):
        scene.cycles.device = "GPU"
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.render.resolution_percentage = 100
scene.cycles.samples = views.get("samples", 64)
scene.render.resolution_x, scene.render.resolution_y = views.get("resolution", [1600, 900])

if views.get("ground"):   # a plane to stand on, out to the horizon: Blender-only, like everything here
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, views.get("ground_z", -0.03)))
    ground = bpy.context.active_object
    ground.name = "Ground"
    ground.data.materials.append(bpy.data.materials.new("Ground"))
    ground.data.materials[0].use_nodes = True
    ground.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*views["ground"], 1)

cameras = bpy.data.collections.new("Views")
scene.collection.children.link(cameras)


def make_view(view):
    camera = bpy.data.objects.new(view["name"], bpy.data.cameras.new(view["name"]))
    cameras.objects.link(camera)
    camera.location = view["camera"]
    aim = Vector(view["target"]) - Vector(view["camera"])
    if view.get("level"):   # verticals stay vertical: a level camera, aimed by lens shift
        camera.rotation_euler = (math.radians(90), 0, math.atan2(aim.y, aim.x) - math.pi / 2)
        camera.data.shift_y = view.get("shift_y", 0.0)
    else:
        camera.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = view["lens"]
    camera.data.clip_start, camera.data.clip_end = 0.05, 2000
    lamps = []
    for i, (x, y, z, watts) in enumerate(view.get("lights", [])):
        lamp = bpy.data.objects.new(f"{view['name']} lamp {i + 1}", bpy.data.lights.new(f"{view['name']} lamp", "POINT"))
        lamp.data.energy, lamp.data.shadow_soft_size = watts, 0.3
        lamp.location = (x, y, z)
        if view.get("conceal_lamp_reflections"):
            # The rigging study looks through the glazed shaft at close range.
            # Keep the fill light off the glass without hiding any equipment.
            lamp.visible_glossy = False
            lamp.visible_transmission = False
        cameras.objects.link(lamp)
        lamps.append(lamp)
    return camera, lamps


def show(view, lamps_by_view):
    a, e = math.radians(view.get("sun_azimuth", 210)), math.radians(view.get("sun_elevation", 40))
    towards = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = (-towards).to_track_quat("-Z", "Y").to_euler()
    sky.sun_direction = towards
    scene.view_settings.exposure = view.get("exposure", 0)
    extra = tuple(view.get("hide", []))
    for obj, entity in classes.items():
        obj.hide_render = bool(extra) and any(entity.is_a(c) for c in extra)
    if "Ground" in bpy.data.objects:   # a view can leave the ground out, to see below grade
        bpy.data.objects["Ground"].hide_render = view.get("ground") is False
    for name, lamps in lamps_by_view.items():
        for lamp in lamps:
            lamp.hide_render = name != view["name"]


# Every view has its camera and lamps whatever the options: rendering, saving the scene and the USD
# export each start from the same set, and each leaves the first view set up.
made = {v["name"]: make_view(v) for v in views["views"]}
lamps_by_view = {k: v[1] for k, v in made.items()}
if "--no-render" not in argv:
    for view in views["views"]:
        scene.camera = made[view["name"]][0]
        show(view, lamps_by_view)
        ext = "jpg" if "--jpeg" in argv else "png"
        scene.render.image_settings.file_format = "JPEG" if ext == "jpg" else "PNG"
        scene.render.image_settings.quality = 96
        scene.render.filepath = str(pathlib.Path(OUTDIR) / f"{view['name']}.{ext}")
        bpy.ops.render.render(write_still=True)
        print(f"VIEW {view['name']}", flush=True)
first = views["views"][0]
scene.camera = made[first["name"]][0]
show(first, lamps_by_view)

if BLEND:
    # Saved with the IFC by a path relative to the scene, so a copy of the folder opens its own IFC
    # and not the one on the machine that made it; and with output to a folder beside it.
    tool.Blender.get_bim_props().ifc_file = os.path.relpath(os.path.abspath(MODEL), os.path.dirname(os.path.abspath(BLEND)))
    scene.render.filepath = "//renders/"
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("SAVED", BLEND, "IFC", tool.Blender.get_bim_props().ifc_file)
if "--usd" in argv:   # the scene as OpenUSD, with each element's IFC identity on its prim (Chapter 110)
    here = pathlib.Path(__file__).resolve().parent
    for folder in (here, here.parent / "twin", here.parents[2] / "scripts" / "twin" if len(here.parents) > 2 else here):
        sys.path.insert(0, str(folder))
    import usd_export  # noqa: E402
    USD = argv[argv.index("--usd") + 1]
    shown = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and tool.Ifc.get_entity(o)]
    tagged = usd_export.tag(shown, tool, element)
    # Only the views' cameras and lamps and the sun: nothing else in the scene is meant to light it.
    usd_export.export(USD, tagged, [o for o in cameras.objects] + [sun])
    def why(entity):
        """The rule above that left an element out of the render, for the omissions list."""
        status = [v.get("Status") for v in element.get_psets(entity).values() if isinstance(v, dict) and v.get("Status")]
        if any("DEMOLISH" in str(s) for s in status):
            return "to be demolished (Chapter 46): not in the finished building"
        if getattr(entity, "Name", None) in look.get("hide_names", []):
            return "left out by name in the look"
        hidden = next((c for c in HIDE if entity.is_a(c)), None)
        return f"left out by class in the look ({hidden})" if hidden else None
    usd_export.omissions(USD, tool, element, why)
if sha() != before:
    sys.exit("The model changed during the render.")
print("DONE, model unchanged", before[:12])
