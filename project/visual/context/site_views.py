"""Chapter 82: render the Rheinhafen Quarter in its real surroundings, a batch of views at once.

Run in a background Blender with Bonsai installed:
    blender -b --python site_views.py -- MODEL.ifc views.json OUTDIR

A view with "ortho_scale" is a plan, straight down, that many metres wide; a views file may set its own
"sky" and "sun" strengths. shadow-study.json does both, for a shadow study.

Builds the context from data/RHQ-DGM1-2m.asc.gz (terrain) and context.json (OpenStreetMap
buildings and roads, from prepare.py), opens the model, sets the sun for the date and time of
each view, and renders every view in views.json. Like Chapter 101's render, it only reads the
IFC, and checks that it hasn't changed.
Terrain: Datenquelle LGL, www.lgl-bw.de, dl-de/by-2-0 (resampled to 2 m and clipped).
Map data © OpenStreetMap contributors, ODbL. Licence of this script: GPL-3.0-or-later.
"""
import datetime
import gzip
import hashlib
import json
import math
import pathlib
import sys

import addon_utils
import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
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
ifc = tool.Ifc.get()
conversion = ifc.by_type("IfcMapConversion")[0]
E0, N0, H0 = conversion.Eastings, conversion.Northings, conversion.OrthogonalHeight
A, B = conversion.XAxisAbscissa, conversion.XAxisOrdinate
context = json.load(open(HERE / "context.json", encoding="utf-8"))
LAT, LON = context["origin"]  # the origin's latitude and longitude, from prepare.py
TRUE_NORTH = math.degrees(math.atan2(-ifc.by_type("IfcGeometricRepresentationContext")[0].TrueNorth.DirectionRatios[0],
                                     ifc.by_type("IfcGeometricRepresentationContext")[0].TrueNorth.DirectionRatios[1]))


def material(name, colour, roughness=0.8, metallic=0.0, transmission=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*colour, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Transmission Weight"].default_value = transmission
    return m


def add_object(name, mesh, materials):
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    for m in materials:
        obj.data.materials.append(m)
    return obj


# --- The model: hide what isn't built, give the rest a plain look by IFC material -----------
LOOK = json.load(open(HERE / "site-look.json", encoding="utf-8"))
looks = {name: material(f"Look {name}", **settings) for name, settings in LOOK["materials"].items()}
for obj in bpy.data.objects:
    entity = tool.Ifc.get_entity(obj)
    if not entity:
        continue
    status = [v.get("Status") for v in element.get_psets(entity).values() if v.get("Status")]
    if (entity.is_a("IfcTypeObject") or entity.is_a("IfcSpace") or entity.is_a("IfcOpeningElement")
            or entity.is_a("IfcAnnotation") or entity.is_a("IfcGrid") or any("DEMOLISH" in s for s in status)):
        obj.hide_render = True
        continue
    if obj.type != "MESH" or not entity.is_a("IfcElement"):
        continue
    names = {m.Name for m in element.get_materials(entity)}
    chosen = next((n for n in looks if n in names), None) or next(
        (v for k, v in LOOK["unmaterialled"].items() if entity.is_a(k)), "Render")
    obj.data = obj.data.copy()
    obj.data.materials.clear()
    obj.data.materials.append(looks[chosen])
    if LOOK["materials"][chosen].get("transmission"):
        obj.visible_shadow = False

# --- Terrain, from the DGM1 grid, in project coordinates ------------------------------------
with gzip.open(HERE / "data" / "RHQ-DGM1-2m.asc.gz", "rt") as stream:
    header, first = {}, None
    for line in stream:
        key, *rest = line.split()
        if key[0].isalpha():
            header[key.lower()] = float(rest[0])
        else:
            first = line
            break
    heights = np.loadtxt([first, *stream], dtype=np.float32)
cols, rows, cell = int(header["ncols"]), int(header["nrows"]), header["cellsize"]
east = header["xllcorner"] + cell / 2 + np.arange(cols) * cell
north = header["yllcorner"] + cell / 2 + (rows - 1 - np.arange(rows)) * cell
E, N = np.meshgrid(east, north)
X, Y = A * (E - E0) + B * (N - N0), -B * (E - E0) + A * (N - N0)
Z = heights - H0
PLOT = LOOK["plot"]
water_level = LOOK["water_below"]
verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
index = np.arange(rows * cols).reshape(rows, cols)
quads = np.column_stack([index[1:, :-1].ravel(), index[1:, 1:].ravel(), index[:-1, 1:].ravel(), index[:-1, :-1].ravel()])
centre = verts[quads].mean(axis=1)
on_plot = ((centre[:, 0] > PLOT[0]) & (centre[:, 0] < PLOT[2]) & (centre[:, 1] > PLOT[1]) & (centre[:, 1] < PLOT[3]))
quads = quads[~on_plot]
is_water = verts[quads][:, :, 2].max(axis=1) < water_level
mesh = bpy.data.meshes.new("Terrain")
mesh.vertices.add(len(verts))
mesh.vertices.foreach_set("co", verts.ravel())
mesh.loops.add(quads.size)
mesh.loops.foreach_set("vertex_index", quads.ravel())
mesh.polygons.add(len(quads))
mesh.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4))
mesh.polygons.foreach_set("material_index", is_water.astype(np.int32))
mesh.update()
add_object("Terrain (LGL DGM1)", mesh, [material("Context ground", LOOK["ground"]), material("Context water", LOOK["water"], 0.05)])

# The plot itself: the design's ground, just under ±0.00, open where the ramps go down.
bm = bmesh.new()
x0, y0, x1, y1 = PLOT
rx0, ry0, rx1, ry1 = LOOK["ramp_cut"]
for a0, b0, a1, b1 in [(x0, y0, x1, ry0), (x0, ry1, x1, y1), (x0, ry0, rx0, ry1), (rx1, ry0, x1, ry1)]:
    bm.faces.new([bm.verts.new((a0, b0, -0.02)), bm.verts.new((a1, b0, -0.02)),
                  bm.verts.new((a1, b1, -0.02)), bm.verts.new((a0, b1, -0.02))])
mesh = bpy.data.meshes.new("Plot ground"); bm.to_mesh(mesh); bm.free()
add_object("Plot ground", mesh, [material("Plot paving", LOOK["paving"], 0.9)])


def ground(x, y):
    """The terrain's height at a point in project coordinates."""
    e, n = E0 + A * x - B * y, N0 + B * x + A * y
    c = int(round((e - east[0]) / cell)); r = int(round((north[0] - n) / cell))
    return float(Z[min(max(r, 0), rows - 1), min(max(c, 0), cols - 1)])


# --- OpenStreetMap buildings and roads -------------------------------------------------------
bm = bmesh.new()
for building in context["buildings"]:
    outline = building["outline"]
    base = min(ground(x, y) for x, y in outline) - 0.3
    face = bm.faces.new([bm.verts.new((x, y, base)) for x, y in outline])
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [v for v in extruded["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, building["height"] + 0.3))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh = bpy.data.meshes.new("OSM buildings"); bm.to_mesh(mesh); bm.free()
add_object("Buildings (OpenStreetMap)", mesh, [material("Context buildings", LOOK["buildings"])])

bm = bmesh.new()
for road in context["roads"]:
    half = road["width"] / 2
    for (x1, y1), (x2, y2) in zip(road["line"], road["line"][1:]):
        length = math.hypot(x2 - x1, y2 - y1)
        if not length:
            continue
        nx, ny = -(y2 - y1) / length * half, (x2 - x1) / length * half
        z1, z2 = ground(x1, y1) + 0.05, ground(x2, y2) + 0.05
        bm.faces.new([bm.verts.new(p) for p in [(x1 + nx, y1 + ny, z1), (x1 - nx, y1 - ny, z1),
                                                  (x2 - nx, y2 - ny, z2), (x2 + nx, y2 + ny, z2)]])
mesh = bpy.data.meshes.new("OSM roads"); bm.to_mesh(mesh); bm.free()
add_object("Roads (OpenStreetMap)", mesh, [material("Context roads", LOOK["roads"], 0.9)])


# --- Sun, from date, time and place (NOAA's approximation, good to a fraction of a degree) ---
def sun_position(when):
    utc = when.astimezone(datetime.timezone.utc)
    day = utc.timetuple().tm_yday
    hour = utc.hour + utc.minute / 60
    g = 2 * math.pi / 365 * (day - 1 + (hour - 12) / 24)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                       - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    solar_time = hour * 60 + eqtime + 4 * LON
    angle = math.radians(solar_time / 4 - 180)
    lat = math.radians(LAT)
    zenith = math.acos(math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.cos(angle))
    azimuth = math.degrees(math.atan2(math.sin(angle), math.cos(angle) * math.sin(lat) - math.tan(decl) * math.cos(lat))) + 180
    return azimuth % 360, 90 - math.degrees(zenith)


world = bpy.data.worlds.new("Sky")
scene.world = world
nodes, links = world.node_tree.nodes, world.node_tree.links
nodes.clear()
sky = nodes.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_disc = False
background = nodes.new("ShaderNodeBackground"); background.inputs["Strength"].default_value = views.get("sky", LOOK["sky"])
links.new(sky.outputs[0], background.inputs[0])
links.new(background.outputs[0], nodes.new("ShaderNodeOutputWorld").inputs[0])
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy, sun.data.angle = views.get("sun", LOOK["sun"]), math.radians(0.6)
camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.clip_end = 3000

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.render.resolution_percentage = 100

for view in views["views"]:
    # Local time with its offset, e.g. 2027-09-21T16:00+02:00 (Blender's Python on Windows has no time-zone data)
    when = datetime.datetime.fromisoformat(view["when"])
    azimuth, elevation = sun_position(when)
    # Azimuth is from true north; the project's +y is TRUE_NORTH degrees east of it.
    a = math.radians(azimuth - TRUE_NORTH); e = math.radians(elevation)
    towards_sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = (-towards_sun).to_track_quat("-Z", "Y").to_euler()
    sky.sun_direction = towards_sun
    camera.location = view["camera"]
    if "ortho_scale" in view:  # a plan: looking straight down, the project's +y up the image
        camera.data.type, camera.data.ortho_scale = "ORTHO", view["ortho_scale"]
        camera.rotation_euler = (0, 0, 0)
    else:
        camera.data.type = "PERSP"
        aim = Vector(view["target"]) - Vector(view["camera"])
        camera.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        if view.get("level", True):  # keep verticals vertical: level the camera, shift the lens instead
            camera.rotation_euler = (math.radians(90), 0, math.atan2(aim.y, aim.x) - math.pi / 2)
    camera.data.lens = view.get("lens", 50)
    camera.data.shift_y = view.get("shift_y", 0)
    scene.cycles.samples = views.get("samples", 64)
    scene.render.resolution_x, scene.render.resolution_y = views.get("resolution", [1600, 900])
    scene.view_settings.exposure = view.get("exposure", 0)
    scene.render.filepath = str(pathlib.Path(OUTDIR) / f"{view['name']}.png")
    bpy.ops.render.render(write_still=True)
    print(f"VIEW {view['name']}: sun azimuth {azimuth:.1f}° from true north, elevation {elevation:.1f}°")

if hashlib.sha256(open(MODEL, "rb").read()).hexdigest() != before:
    sys.exit("The model changed during the render.")
print("DONE, model unchanged")
