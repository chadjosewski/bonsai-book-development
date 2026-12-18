"""Render a finished project's views in Cycles, and save the scene for further work (Chapter 109).

    blender -b --python scripts/render/render_views.py -- MODEL.ifc look.json views.json OUTDIR [--blend SCENE.blend] [--usd SCENE.usd]

Bonsai loads the model (a federated one, so every discipline is in it). Everything the look and the
views set is Blender-only: the materials' appearance, the sky and sun, cameras, lights for interiors,
which classes a view leaves out. The IFC is read, never written: the script checks its SHA-256 at the
end, so a look tuned by hand or by an agent can't change the design (Chapter 101).

look.json:
  materials   {IFC material name: {base_color, roughness, metallic, transmission}}, matched in order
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
import pathlib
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

bpy.ops.bim.load_project(filepath=MODEL, should_start_fresh_session=False)
scene = bpy.context.scene

# --- materials -------------------------------------------------------------------------------
looks = {}
for name, s in look["materials"].items():
    m = bpy.data.materials.new(f"Look {name}")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*s["base_color"], 1)
    bsdf.inputs["Roughness"].default_value = s.get("roughness", 0.8)
    bsdf.inputs["Metallic"].default_value = s.get("metallic", 0)
    bsdf.inputs["Transmission Weight"].default_value = s.get("transmission", 0)
    if s.get("emission"):
        bsdf.inputs["Emission Color"].default_value = (*s["base_color"], 1)
        bsdf.inputs["Emission Strength"].default_value = s["emission"]
    looks[name] = m
order = list(looks)
HIDE = tuple(look.get("hide", [])) + ("IfcStructuralItem", "IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcGrid", "IfcVirtualElement",
                                       "IfcPort", "IfcSpatialElement", "IfcTypeObject")
classes = {}            # object → IFC entity, for the views' own hide lists
unlooked = set()
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if not entity or not entity.is_a("IfcProduct"):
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
    chosen = next((n for n in order if n in names), None)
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


made = {v["name"]: make_view(v) for v in views["views"]}
for view in views["views"]:
    if "--no-render" in argv:
        break
    scene.camera = made[view["name"]][0]
    show(view, {k: v[1] for k, v in made.items()})
    scene.render.filepath = str(pathlib.Path(OUTDIR) / f"{view['name']}.png")
    bpy.ops.render.render(write_still=True)
    print(f"VIEW {view['name']}", flush=True)

if BLEND:
    first = views["views"][0]
    scene.camera = made[first["name"]][0]
    show(first, {k: v[1] for k, v in made.items()})
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("SAVED", BLEND)
if "--usd" in argv:   # the scene as OpenUSD, with each element's IFC identity on its prim (Chapter 110)
    here = pathlib.Path(__file__).resolve().parent
    for folder in (here, here.parent / "twin", here.parents[2] / "scripts" / "twin" if len(here.parents) > 2 else here):
        sys.path.insert(0, str(folder))
    import usd_export  # noqa: E402
    shown = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and tool.Ifc.get_entity(o)]
    tagged = usd_export.tag(shown, tool, element)
    usd_export.export(argv[argv.index("--usd") + 1], tagged,
                      [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")])
if sha() != before:
    sys.exit("The model changed during the render.")
print("DONE, model unchanged", before[:12])
