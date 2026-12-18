"""Quick concept render of the Rheinhafen Quarter: plain massing with materials, no IFC.

Run headless:  blender -b --factory-startup --python concept_render.py -- OUT.png [view]
Views: street (default), aerial.
Licence: GPL-3.0-or-later.
"""
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "//harbour-concept.png"
VIEW = argv[1] if len(argv) > 1 else "street"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, spec=0.5, emission=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for key in ("Specular IOR Level", "Specular"):
        if key in b.inputs:
            b.inputs[key].default_value = spec
            break
    return m


def brick_mat():
    m = mat("brick", (0.42, 0.17, 0.10), rough=0.85)
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexBrick")
    tex.inputs["Color1"].default_value = (0.45, 0.17, 0.10, 1)
    tex.inputs["Color2"].default_value = (0.33, 0.12, 0.07, 1)
    tex.inputs["Mortar"].default_value = (0.55, 0.50, 0.45, 1)
    tex.inputs["Scale"].default_value = 1.0
    tex.inputs["Brick Width"].default_value = 0.25
    tex.inputs["Row Height"].default_value = 0.075
    tex.inputs["Mortar Size"].default_value = 0.008
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeMapping")
    # world-space mapping so bricks are true size on every face: project x+y onto u, z onto v
    nt.links.new(coord.outputs["Object"], sep.inputs["Vector"])
    xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(sep.outputs["Vector"], xyz.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(xyz.outputs["X"], add.inputs[0])
    nt.links.new(xyz.outputs["Y"], add.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add.outputs[0], comb.inputs["X"])
    nt.links.new(xyz.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


M = {
    "glass": mat("glass", (0.05, 0.08, 0.10), rough=0.03, spec=1.0),
    "glass_lit": mat("glass_lit", (0.25, 0.30, 0.32), rough=0.15, spec=0.8),
    "spandrel": mat("spandrel", (0.10, 0.14, 0.18), rough=0.25, spec=0.8),
    "mullion": mat("mullion", (0.18, 0.19, 0.20), rough=0.4, metal=0.8),
    "render": mat("render", (0.66, 0.62, 0.55), rough=0.9),
    "concrete": mat("concrete", (0.40, 0.39, 0.37), rough=0.8),
    "steel": mat("steel", (0.12, 0.13, 0.14), rough=0.4, metal=0.9),
    "roof_metal": mat("roof_metal", (0.32, 0.34, 0.36), rough=0.35, metal=0.7),
    "sedum": mat("sedum", (0.20, 0.28, 0.10), rough=1.0),
    "pv": mat("pv", (0.02, 0.03, 0.06), rough=0.1, spec=1.0),
    "louvre": mat("louvre", (0.40, 0.41, 0.42), rough=0.5, metal=0.6),
    "asphalt": mat("asphalt", (0.07, 0.07, 0.075), rough=0.9),
    "paving": mat("paving", (0.28, 0.27, 0.26), rough=0.85),
    "granite": mat("granite", (0.36, 0.35, 0.34), rough=0.7),
    "grass": mat("grass", (0.13, 0.22, 0.06), rough=1.0),
    "water": mat("water", (0.03, 0.06, 0.07), rough=0.05, spec=1.0),
    "leaf": mat("leaf", (0.16, 0.24, 0.07), rough=0.9),
    "trunk": mat("trunk", (0.18, 0.14, 0.10), rough=0.9),
    "neigh1": mat("neigh1", (0.45, 0.43, 0.40), rough=0.9),
    "neigh2": mat("neigh2", (0.50, 0.42, 0.36), rough=0.9),
    "window_dark": mat("window_dark", (0.03, 0.035, 0.04), rough=0.1, spec=0.9),
    "brick": brick_mat(),
}


def box(name, x0, y0, z0, x1, y1, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.name = name
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(M[m])
    return o


def prism(name, verts_xz, y0, y1, m):
    """Extrude a polygon drawn in XZ along y (for gables and arches)."""
    mesh = bpy.data.meshes.new(name)
    n = len(verts_xz)
    vs = [(x, y0, z) for x, z in verts_xz] + [(x, y1, z) for x, z in verts_xz]
    faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
    faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    mesh.from_pydata(vs, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    o.data.materials.append(M[m])
    return o


# ---------------------------------------------------------------- ground
box("street", -60, -12, -0.05, 150, -3, 0, "asphalt")
box("pavement_far", -60, -40, 0, 150, -12, 0.12, "paving")
box("pavement", -60, -3, 0, 150, 2, 0.12, "paving")
box("forecourt", 50, 0, 0, 59, 18, 0.13, "granite")
box("site", -60, 2, -0.1, 150, 45, 0.1, "grass")
box("yard_paving", 2, 18.8, 0.1, 50, 34, 0.14, "paving")
box("quay", -60, 43.5, -0.8, 150, 46, 0.1, "concrete")
box("water", -600, 46, -2.0, 800, 600, -1.3, "water")
for i in range(6):
    box(f"cycle{i}", 51 + i * 1.2, 0.4, 0.13, 51.06 + i * 1.2, 1.4, 0.9, "steel")

# ---------------------------------------------------------------- building A
AX0, AX1, AY0, AY1 = 2, 50, 2, 18.8
box("A_core", AX0 + 0.3, AY0 + 0.3, 0, AX1 - 0.3, AY1, 14.7, "render")
box("A_cw_glass", AX0, AY0, 0.1, AX1, AY0 + 0.3, 14.7, "glass")
# side and back of the glass base: render with punched windows
for z0 in (4.5, 7.9, 11.3):
    box("A_slab_edge_w", AX0 - 0.02, AY0, z0 - 0.35, AX0 + 0.1, AY1, z0 + 0.35, "spandrel")
x = AX0
while x <= AX1 + 0.01:
    box("A_mullion", x - 0.04, AY0 - 0.12, 0.1, x + 0.04, AY0, 14.7, "mullion")
    x += 48 / 36
for z0 in (4.5, 7.9, 11.3, 14.7):
    box("A_spandrel", AX0, AY0 - 0.08, z0 - 0.45, AX1, AY0 + 0.02, z0 + 0.35, "spandrel")
# ground floor: canopy band, doors
box("A_canopy", AX0, AY0 - 1.6, 3.55, AX1, AY0, 3.75, "steel")
for xd in (2.5 + 2, 22.0 + 2, 42.5 + 2):
    box("A_door", xd - 1.5, AY0 - 0.14, 0.12, xd + 1.5, AY0 - 0.1, 3.2, "glass_lit")
# upper storeys: render with full-height windows and balconies
box("A_top", AX0, AY0, 14.7, AX1, AY1, 21.4, "render")
for (x0, y0, x1, y1) in ((AX0, AY0, AX1, AY0 + 0.3), (AX0, AY1 - 0.3, AX1, AY1), (AX0, AY0, AX0 + 0.3, AY1), (AX1 - 0.3, AY0, AX1, AY1)):
    box("A_parapet", x0, y0, 21.5, x1, y1, 22.4, "render")
    box("A_coping", x0 - 0.05, y0 - 0.05, 22.4, x1 + 0.05, y1 + 0.05, 22.47, "roof_metal")
for z in (14.7, 18.1):
    for i in range(12):
        xw = AX0 + 0.8 + i * 4.0
        box("A_win", xw, AY0 - 0.02, z + 0.25, xw + 1.6, AY0 + 0.05, z + 2.85, "window_dark")
    for i in range(6):
        xb = AX0 + 2.2 + i * 8.0
        box("A_balc_slab", xb, AY0 - 1.6, z - 0.05, xb + 4.0, AY0, z + 0.2, "concrete")
        for k in range(41):
            box("A_bal_bar", xb + k * 0.1, AY0 - 1.58, z + 0.2, xb + k * 0.1 + 0.02, AY0 - 1.56, z + 1.2, "steel")
        box("A_bal_rail", xb, AY0 - 1.6, z + 1.17, xb + 4.0, AY0 - 1.54, z + 1.23, "steel")
# west and east ends, and the rear: punched windows on every floor
levels = [(0.0, 4.5), (4.5, 3.4), (7.9, 3.4), (11.3, 3.4), (14.7, 3.4), (18.1, 3.4)]
for z, h in levels:
    for y in (5.0, 9.5, 14.0):
        box("A_win_w", AX0 - 0.03, y, z + 0.9, AX0 + 0.05, y + 1.35, z + h - 0.6, "window_dark")
        box("A_win_e", AX1 - 0.05, y, z + 0.9, AX1 + 0.03, y + 1.35, z + h - 0.6, "window_dark")
    for i in range(12):
        xw = AX0 + 1.3 + i * 4.0
        box("A_win_n", xw, AY1 - 0.05, z + 0.9, xw + 1.35, AY1 + 0.03, z + h - 0.6, "window_dark")
# roof
box("A_sedum", AX0 + 0.3, AY0 + 0.3, 21.4, AX1 - 0.3, AY1 - 0.3, 21.62, "sedum")
box("A_plant", 32, 8, 21.62, 44, 14, 24.4, "louvre")
for zz in range(10):
    box("A_louvre", 31.95, 7.95, 21.8 + zz * 0.27, 44.05, 14.05, 21.86 + zz * 0.27, "steel")
for r in range(5):
    for c in range(8):
        x0, y0 = 4 + c * 3.2, 4 + r * 2.8
        mesh = bpy.data.meshes.new("pv")
        mesh.from_pydata([(x0, y0, 21.75), (x0 + 3.0, y0, 21.75), (x0 + 3.0, y0 + 1.7, 22.3), (x0, y0 + 1.7, 22.3)], [], [[0, 1, 2, 3]])
        o = bpy.data.objects.new("A_pv", mesh)
        scene.collection.objects.link(o)
        o.data.materials.append(M["pv"])
        o.modifiers.new("t", "SOLIDIFY").thickness = 0.04

# ---------------------------------------------------------------- bridge
box("bridge_glass", 50, 7.5, 4.5, 59, 10.5, 7.9, "glass")
box("bridge_floor", 50, 7.5, 4.3, 59, 10.5, 4.55, "steel")
box("bridge_roof", 50, 7.5, 7.85, 59, 10.5, 8.05, "steel")
for side in (7.45, 10.45):
    for k in range(4):
        xa, xb = 50 + k * 2.25, 50 + (k + 1) * 2.25
        za, zb = (4.55, 7.85) if k % 2 == 0 else (7.85, 4.55)
        mesh = bpy.data.meshes.new("diag")
        mesh.from_pydata([(xa, side, za), (xa + 0.15, side, za), (xb + 0.15, side, zb), (xb, side, zb)], [], [[0, 1, 2, 3]])
        o = bpy.data.objects.new("bridge_diag", mesh)
        scene.collection.objects.link(o)
        o.data.materials.append(M["steel"])
        o.modifiers.new("t", "SOLIDIFY").thickness = 0.12

# ---------------------------------------------------------------- warehouse
BX0, BX1, BY0, BY1 = 59, 91, 2, 16
EAVE, RIDGE = 8.4, 11.4
box("B_walls", BX0, BY0, 0, BX1, BY1, EAVE, "brick")
prism("B_gable_w", [(BY0, EAVE), (BY1, EAVE), ((BY0 + BY1) / 2, RIDGE)], 0, 0, "brick")
# gables as triangles in YZ at x = BX0 and BX1
for xg in (BX0, BX1):
    mesh = bpy.data.meshes.new("gable")
    mesh.from_pydata([(xg, BY0, EAVE), (xg, BY1, EAVE), (xg, (BY0 + BY1) / 2, RIDGE)], [], [[0, 1, 2]])
    o = bpy.data.objects.new("B_gable", mesh)
    scene.collection.objects.link(o)
    o.data.materials.append(M["brick"])
bpy.data.objects.remove(bpy.data.objects["B_gable_w"])
# roof planes
ym = (BY0 + BY1) / 2
for y_e, name in ((BY0, "B_roof_s"), (BY1, "B_roof_n")):
    mesh = bpy.data.meshes.new(name)
    off = -0.5 if y_e == BY0 else 0.5
    mesh.from_pydata([(BX0 - 0.4, y_e + off, EAVE - 0.3), (BX1 + 0.4, y_e + off, EAVE - 0.3),
                      (BX1 + 0.4, ym, RIDGE + 0.1), (BX0 - 0.4, ym, RIDGE + 0.1)], [], [[0, 1, 2, 3]])
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    o.data.materials.append(M["roof_metal"])
    sol = o.modifiers.new("t", "SOLIDIFY")
    sol.thickness = 0.12
box("B_string", BX0 - 0.05, BY0 - 0.08, 4.1, BX1 + 0.05, BY0, 4.3, "brick")


def arched_window(x0, z0, w, h, y):
    pts = [(x0, z0), (x0 + w, z0), (x0 + w, z0 + h)]
    for k in range(1, 12):
        a = math.pi * k / 12
        pts.append((x0 + w / 2 + w / 2 * math.cos(a), z0 + h + w / 2 * math.sin(a)))
    pts.append((x0, z0 + h))
    prism("B_win", pts, y - 0.06, y + 0.02, "window_dark")
    for k in (1, 2):
        box("B_bar", x0 + k * w / 3 - 0.03, y - 0.09, z0, x0 + k * w / 3 + 0.03, y - 0.06, z0 + h + w / 2 - 0.1, "steel")


for i in range(8):
    x0 = BX0 + 0.9 + i * 4.0
    arched_window(x0, 4.8, 2.2, 2.6, BY0)
    if i not in (3, 4):
        arched_window(x0, 0.6, 2.2, 2.4, BY0)
    for xw in (BX0, BX1):
        pass
box("B_entrance", BX0 + 13.6, BY0 - 0.08, 0.12, BX0 + 18.4, BY0 + 0.02, 3.6, "glass_lit")
box("B_lintel", BX0 + 13.3, BY0 - 0.12, 3.6, BX0 + 18.7, BY0 + 0.02, 3.95, "steel")
for y in (5.0, 10.0):
    for z0, h in ((0.6, 2.4), (4.8, 2.6)):
        for xg, d in ((BX0, -1), (BX1, 1)):
            pts = [(y, z0), (y + 2.2, z0), (y + 2.2, z0 + h)] + [
                (y + 1.1 + 1.1 * math.cos(math.pi * k / 12), z0 + h + 1.1 * math.sin(math.pi * k / 12)) for k in range(1, 12)] + [(y, z0 + h)]
            mesh = bpy.data.meshes.new("gw")
            mesh.from_pydata([(xg + d * 0.03, a, b) for a, b in pts], [], [list(range(len(pts)))])
            o = bpy.data.objects.new("B_win_end", mesh)
            scene.collection.objects.link(o)
            o.data.materials.append(M["window_dark"])
# market stalls and café chairs outside
for i in range(3):
    box("table", BX0 + 20 + i * 2.5, BY0 - 2.5, 0.12, BX0 + 20.8 + i * 2.5, BY0 - 1.7, 0.85, "steel")

# ---------------------------------------------------------------- trees and neighbours


def tree(x, y, h=16, r=6, name="tree"):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=h * 0.5, location=(x, y, h * 0.25))
    bpy.context.object.data.materials.append(M["trunk"])
    for k, (dx, dy, dz, rr) in enumerate([(0, 0, 0.7, 1.0), (1.8, 1.2, 0.62, 0.75), (-1.6, -1.0, 0.6, 0.7), (0.5, -1.8, 0.8, 0.6)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r * rr, location=(x + dx, y + dy, h * dz))
        o = bpy.context.object
        o.data.materials.append(M["leaf"])
        d = o.modifiers.new("d", "DISPLACE")
        t = bpy.data.textures.new(f"cl{k}", "CLOUDS")
        t.noise_scale = 1.2
        d.texture = t
        d.strength = 1.2
        bpy.ops.object.shade_smooth()


tree(10, 40)
tree(30, 40, h=17, r=6.5)
for x in (-20, -32, 97, 109, 121):
    tree(x, -1.0, h=9, r=2.6)

box("neigh_w", -40, 0, 0, -8, 18, 15.0, "neigh2")
box("neigh_w2", -60, 0, 0, -41, 16, 13, "neigh2")
box("neigh_e", 96, 0, 0, 125, 15, 12.0, "neigh2")
box("neigh_e2", 126, 0, 0, 150, 18, 17.0, "neigh1")
box("neigh_s", -60, -70, 0, 150, -40, 14, "neigh1")
for xx in (-35, -25, -15, 100, 110, 120, 130, 140):
    for z in (2, 5.5, 9):
        box("nw", xx, -0.05, z, xx + 1.4, 0.02, z + 1.8, "window_dark")
# far shore
box("far_shore", -600, 140, -1.3, 800, 260, 6, "concrete")
for i in range(8):
    box("far_bld", -150 + i * 55, 145, 8, -150 + i * 55 + 30, 160, 8 + 6 + (i % 3) * 5, "neigh2")
box("barge", 20, 62, -1.4, 85, 72, 1.2, "steel")

# ---------------------------------------------------------------- light, world, camera
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
sky = None
try:
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = t
            break
        except TypeError:
            continue
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(150)
    world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.25
except Exception as e:  # fall back to a flat sky
    print("sky fallback:", e)
    bg.inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
    bg.inputs["Strength"].default_value = 1.0

sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.energy = 4.0
sun_data.angle = math.radians(1.5)
sun = bpy.data.objects.new("sun", sun_data)
scene.collection.objects.link(sun)
# sun from the south-east, about 38 degrees up
sun.rotation_euler = (math.radians(52), 0, math.radians(30))

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
if VIEW == "aerial":
    cam.location = (-45, -60, 55)
    target = Vector((50, 18, 0))
    cam_data.lens = 35
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
else:
    cam.location = (-12, -30, 1.65)
    cam_data.lens = 24
    cam_data.shift_y = 0.22
    cam_data.shift_x = 0.0
    cam.rotation_euler = (math.radians(90), 0, math.radians(-40))

# ---------------------------------------------------------------- render
r = scene.render
for eng in ("CYCLES",):
    r.engine = eng
scene.cycles.samples = 96
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                scene.cycles.device = "GPU"
                print("GPU:", dev)
                break
        except TypeError:
            continue
except Exception as e:
    print("gpu setup:", e)
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -1.1
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
r.resolution_x, r.resolution_y = 1800, 1200
r.filepath = OUT
r.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
