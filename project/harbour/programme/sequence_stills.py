"""Chapter 78: the construction sequence, seen. Renders the model as it stands on four dates of the
tender programme: built (grey), being built (orange), existing (warm grey), to be demolished (red);
the rest hidden.

    blender -b --python sequence_stills.py -- ARC-26-costs.ifc <output folder>

Each element's dates come from the task whose output it is (or, for a part of an aggregate, its
whole's task), as in the chapter's cash flow. Nothing in the model changes; the script checks.

Licence: GPL-3.0-or-later.
"""
import datetime
import hashlib
import math
import pathlib
import sys

import addon_utils
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MODEL, OUT = argv[0], pathlib.Path(argv[1])
OUT.mkdir(parents=True, exist_ok=True)
DATES = ["2027-05-03", "2027-07-12", "2027-09-13", "2027-11-15"]
COLOURS = {"built": (0.62, 0.62, 0.62), "building": (0.95, 0.55, 0.2), "existing": (0.78, 0.72, 0.62),
           "demolish": (0.85, 0.2, 0.2)}
before = hashlib.sha256(open(MODEL, "rb").read()).hexdigest()

for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
import bonsai.tool as tool  # noqa: E402
import ifcopenshell.util.date as D  # noqa: E402
import ifcopenshell.util.element as U  # noqa: E402

bpy.ops.bim.load_project(filepath=MODEL, should_start_fresh_session=False)
ifc = tool.Ifc.get()
scene = bpy.context.scene


def day(value):
    return D.ifc2datetime(value).date()


# Each element's task, through its own assignment or its whole's.
task_of = {}
for rel in ifc.by_type("IfcRelAssignsToProduct"):
    for task in rel.RelatedObjects:
        if task.is_a("IfcTask") and task.TaskTime:
            task_of[rel.RelatingProduct] = task
demolition = next(t for t in ifc.by_type("IfcTask") if t.Identification == "B1")

materials = {}
for name, colour in COLOURS.items():
    m = bpy.data.materials.new(f"Sequence {name}")
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    materials[name] = m

rows = []
for obj in scene.objects:
    entity = tool.Ifc.get_entity(obj)
    if obj.type != "MESH" or entity is None or not entity.is_a("IfcElement") or entity.is_a("IfcOpeningElement"):
        obj.hide_render = True
        continue
    status = (U.get_pset(entity, "Pset_" + entity.is_a()[3:] + "Common", "Status")
              or next((v.get("Status") for v in U.get_psets(entity).values() if "Status" in v), None))
    if isinstance(status, (list, tuple)):            # an enumerated value comes as a list
        status = status[0] if status else None
    task = task_of.get(entity) or task_of.get(U.get_aggregate(entity))
    rows.append((obj, status, task))
    obj.data = obj.data.copy()                      # so changing its materials can't touch another's
print(f"{len(rows)} elements; {sum(1 for _, _, t in rows if t)} with a task")

# Light, sky and camera: an aerial view from the south-east.
world = bpy.data.worlds.new("Sky")
scene.world = world
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.86, 0.9, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy, sun.rotation_euler = 1.6, (math.radians(50), 0, math.radians(35))
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (115, -75, 62)
camera.rotation_euler = (Vector((44, 16, 3)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 38
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x, scene.render.resolution_y = 1200, 800
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -0.4
scene.render.film_transparent = True             # the sheet sets the renders on white

for date in DATES:
    when = datetime.date.fromisoformat(date)
    counts = dict.fromkeys(COLOURS, 0)
    for obj, status, task in rows:
        kind = None
        if status == "EXISTING":
            kind = "existing"
        elif status == "DEMOLISH":
            kind = "demolish" if when < day(demolition.TaskTime.ScheduleFinish) else None
        elif task is not None:
            start, finish = day(task.TaskTime.ScheduleStart), day(task.TaskTime.ScheduleFinish)
            kind = "built" if finish < when else "building" if start <= when else None
        obj.hide_render = kind is None
        if kind:
            counts[kind] += 1
            obj.data.materials.clear()
            obj.data.materials.append(materials[kind])
    scene.render.filepath = str(OUT / f"sequence-{date}.png")
    bpy.ops.render.render(write_still=True)
    print("DATE", date, counts)

if hashlib.sha256(open(MODEL, "rb").read()).hexdigest() != before:
    sys.exit("The model changed.")
print("DONE, model unchanged")
