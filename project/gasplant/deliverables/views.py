"""Chapters 103 and 104: render the federated gas plant in Blender, a batch of views at once.

Run it in Blender with Bonsai, in the background:

    blender -b --python views.py -- MBR-federated.ifc views.json <output folder> [--blend scene.blend] [--usd scene.usd]

Bonsai loads the federated model (federate.py); the script gives every element a plain look
by what it is: equipment light grey, steel galvanised, civil works concrete and gravel, and each
pipe, fitting and valve the colour of its service (the second part of its line number, from
MBR_Line), so the systems read at a glance, as on a colour-coded plant review model. Then it
renders every view in views.json with Cycles. Like Chapter 82's render, it only reads the
model: it checks the file is unchanged at the end.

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
MODEL, VIEWS, OUTDIR = argv[:3]
views = json.load(open(VIEWS, encoding="utf-8"))
before = hashlib.sha256(open(MODEL, "rb").read()).hexdigest()

for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
import bonsai.tool as tool  # noqa: E402
import ifcopenshell.util.element as element  # noqa: E402

bpy.ops.bim.load_project(filepath=MODEL, should_start_fresh_session=False)
scene = bpy.context.scene

SERVICE = {"PG": (0.17, 0.36, 0.70), "FG": (0.90, 0.62, 0.10), "CO": (0.55, 0.36, 0.13), "PW": (0.20, 0.55, 0.50),
           "TG": (0.50, 0.30, 0.65), "FL": (0.75, 0.15, 0.12), "DR": (0.25, 0.25, 0.25), "IA": (0.45, 0.70, 0.85),
           "N": (0.6, 0.6, 0.6)}
LOOK = {"equipment": ((0.82, 0.82, 0.80), 0.45, 0.2), "steel": ((0.55, 0.57, 0.58), 0.5, 0.6),
        "concrete": ((0.62, 0.61, 0.58), 0.85, 0.0), "gravel": ((0.48, 0.46, 0.42), 0.95, 0.0),
        "asphalt": ((0.30, 0.30, 0.29), 0.9, 0.0), "roof": ((0.70, 0.72, 0.74), 0.5, 0.3),
        "fence": ((0.35, 0.37, 0.36), 0.6, 0.5), "building": ((0.86, 0.84, 0.78), 0.8, 0.0)}
cache = {}


def material(name, colour, roughness=0.5, metallic=0.0):
    if name not in cache:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*colour, 1)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        cache[name] = m
    return cache[name]


def look_of(entity):
    line = element.get_pset(entity, "MBR_Line", "LineNumber")
    if line:
        service = line.split("-")[1]
        return material(f"Service {service}", SERVICE.get(service, (0.5, 0.5, 0.5)), 0.4, 0.1)
    if entity.is_a("IfcPavement"):
        return material("asphalt", *LOOK["asphalt"])
    if entity.is_a("IfcSlab") and element.get_predefined_type(entity) == "PAVING":
        return material("gravel", *LOOK["gravel"])
    if entity.is_a("IfcSlab") and element.get_predefined_type(entity) == "ROOF":
        return material("roof", *LOOK["roof"])
    if entity.is_a("IfcFooting"):
        return material("concrete", *LOOK["concrete"])
    if entity.is_a("IfcRailing") and element.get_predefined_type(entity) == "FENCE":
        return material("fence", *LOOK["fence"])
    container = element.get_container(entity)
    if container and container.Name == "Ground floor":   # the control room
        return material("building", *LOOK["building"])
    if entity.is_a("IfcBeam") or entity.is_a("IfcMember") or entity.is_a("IfcRailing") or entity.is_a("IfcSlab") \
            or entity.is_a("IfcStairFlight") or (entity.is_a("IfcColumn") and not entity.Tag):
        return material("steel", *LOOK["steel"])
    return material("equipment", *LOOK["equipment"])


lifted = 0
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if not entity:
        continue
    if entity.is_a("IfcTypeObject") or entity.is_a("IfcOpeningElement") or entity.is_a("IfcPort") \
            or entity.is_a("IfcSpatialElement") or obj.type != "MESH":
        obj.hide_render = True
        continue
    # Roads and footings share the pad's top face, and the road strips overlap at the corners: lift
    # each a little clear of the others, for the render only, or Cycles draws the shared faces black.
    if entity.is_a("IfcPavement") or entity.is_a("IfcFooting"):
        lifted += 1
        obj.location.z += 0.01 + 0.003 * (lifted % 4)
    obj.data = obj.data.copy()
    # Auto smooth: smooth shading across faces that meet at under 30 degrees, so a curved surface
    # (a pipe, an elbow, a vessel) renders round, and edges sharper than that stay crisp.
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(30))
    obj.data.materials.clear()
    obj.data.materials.append(look_of(entity))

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
sun.data.energy, sun.data.angle = views.get("sun", 4.0), math.radians(0.6)
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.clip_end = 2000

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.render.resolution_percentage = 100

def setup_view(view):
    """Sun, camera and exposure for one view in views.json."""
    a, e = math.radians(view.get("sun_azimuth", 210)), math.radians(view.get("sun_elevation", 40))
    towards_sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = (-towards_sun).to_track_quat("-Z", "Y").to_euler()
    sky.sun_direction = towards_sun
    camera.location = view["camera"]
    aim = Vector(view["target"]) - Vector(view["camera"])
    camera.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = view["lens"]
    scene.cycles.samples = views.get("samples", 48)
    scene.render.resolution_x, scene.render.resolution_y = views.get("resolution", [1600, 900])
    scene.view_settings.exposure = view.get("exposure", 0)


if "--no-render" not in argv:   # Chapter 107's detail_layer.py runs this script for its look, then renders itself
    for view in views["views"]:
        setup_view(view)
        scene.render.filepath = str(pathlib.Path(OUTDIR) / f"{view['name']}.png")
        bpy.ops.render.render(write_still=True)
        print(f"VIEW {view['name']}")

    if "--blend" in argv:   # the scene for further work (Chapter 109): a camera per view, then saved
        camera.name = camera.data.name = views["views"][0]["name"]
        setup_view(views["views"][0])
        for view in views["views"][1:]:
            extra = bpy.data.objects.new(view["name"], bpy.data.cameras.new(view["name"]))
            scene.collection.objects.link(extra)
            extra.location = view["camera"]
            extra.rotation_euler = (Vector(view["target"]) - Vector(view["camera"])).to_track_quat("-Z", "Y").to_euler()
            extra.data.lens, extra.data.clip_end = view["lens"], 2000
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index("--blend") + 1])
        print("SAVED", argv[argv.index("--blend") + 1])

    if "--usd" in argv:   # the scene as OpenUSD, with each element's IFC identity on its prim (Chapter 110)
        here = pathlib.Path(__file__).resolve().parent
        for folder in (here, here.parent / "twin", here.parents[2] / "scripts" / "twin" if len(here.parents) > 2 else here):
            sys.path.insert(0, str(folder))
        import usd_export  # noqa: E402
        shown = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and tool.Ifc.get_entity(o)]
        tagged = usd_export.tag(shown, tool, element)
        usd_export.export(argv[argv.index("--usd") + 1], tagged,
                          [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")])

    if hashlib.sha256(open(MODEL, "rb").read()).hexdigest() != before:
        sys.exit("The model changed during the render.")
    print("DONE, model unchanged")
