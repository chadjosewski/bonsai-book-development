# Chapter 40: set up the render scene for the reference model.
# Run in Blender's Text Editor with 42-render.ifc open in Bonsai.
# Everything here is Blender-only: none of it is written to the IFC file.

import math

import bpy
import mathutils

scene = bpy.context.scene

# Sky: Blender's physical sky, kept dim so the sun lamp does the work.
world = bpy.data.worlds.get("KMU Sky") or bpy.data.worlds.new("KMU Sky")
scene.world = world
nodes, links = world.node_tree.nodes, world.node_tree.links
nodes.clear()
sky = nodes.new("ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_disc = False
background = nodes.new("ShaderNodeBackground")
background.inputs["Strength"].default_value = 0.04
output = nodes.new("ShaderNodeOutputWorld")
links.new(sky.outputs[0], background.inputs[0])
links.new(background.outputs[0], output.inputs[0])


def direction(azimuth, elevation):
    """Unit vector towards a point at this compass azimuth and elevation, in degrees."""
    az, el = math.radians(azimuth), math.radians(elevation)
    return mathutils.Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))


# Sun from the south-east, 35° up. Project north is +Y.
sun = bpy.data.objects.get("Sun KMU")
if not sun:
    sun = bpy.data.objects.new("Sun KMU", bpy.data.lights.new("Sun KMU", "SUN"))
    scene.collection.objects.link(sun)
sun.data.energy = 3.5
sun.data.angle = math.radians(0.6)
sun.rotation_euler = (-direction(150, 35)).to_track_quat("-Z", "Y").to_euler()

# Ground: a plain plane under the site.
if "Ground" not in bpy.data.objects:
    mesh = bpy.data.meshes.new("Ground")
    s = 100
    mesh.from_pydata([(-s, -s, -0.26), (s, -s, -0.26), (s, s, -0.26), (-s, s, -0.26)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.new("Ground")
    bsdf = material.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.25, 0.27, 0.22, 1)
    bsdf.inputs["Roughness"].default_value = 1
    mesh.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new("Ground", mesh))

# Camera: eye height, level, with lens shift instead of tilt, so verticals stay vertical.
camera = bpy.data.objects.get("Camera KMU")
if not camera:
    camera = bpy.data.objects.new("Camera KMU", bpy.data.cameras.new("Camera KMU"))
    scene.collection.objects.link(camera)
camera.location = (-6, -13, 1.6)
target = mathutils.Vector((9, 6, 1.6))
look = target - camera.location
camera.rotation_euler = (math.radians(90), 0, math.atan2(look.y, look.x) - math.pi / 2)
camera.data.lens = 22
camera.data.shift_y = 0.2
scene.camera = camera

# Bonsai hides spaces, types and structural items in the Viewport, not in renders.
for name in ("IfcSpace", "IfcTypeProduct", "IfcStructuralItem"):
    if collection := bpy.data.collections.get(name):
        collection.hide_render = True

# Render settings.
scene.render.engine = "CYCLES"
scene.cycles.samples = 128
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1200
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -0.5

# External styles render only in Material Preview or Rendered shading.
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.shading.type = "MATERIAL"
