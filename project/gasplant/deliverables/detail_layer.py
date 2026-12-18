"""Chapter 107: a render-only detail layer for the gas plant, swapped in at render time.

Run in Blender with Bonsai, in the background, after views.py's set-up:

    blender -b --python detail_layer.py -- MBR-federated.ifc swaps.json views.json <output folder> [--plain] [--stats] [--lod PIXELS]

The IFC holds stand-ins: a valve is a cylinder with a stem stub, a joint is two ports, a vessel's
ladder is two stiles and rungs. That's right for the model: it's what's scheduled, checked and
exchanged. A render wants more. This script builds the detail in Blender only, as a separate
collection, and never writes it to the IFC:

- every valve: its IFC body hidden, replaced by a flanged body, a bonnet and a handwheel (or a
  lever for a ball valve, an actuator for a control valve), sized from its DN;
- every flanged joint, wherever a valve, a fitting or a nozzle meets a pipe: a pair of weld-neck
  flanges with their bolts, read from the connected ports;
- every ladder over 3 m: a safety cage.

The assets are made from swaps.json's dimensions as ASME B16.5 proportions, roughly: a render
asset, not a catalogue part. Each one is placed by its IFC element's own matrix, so a valve moved
in Bonsai moves its rendered valve. With --plain, it renders the stand-ins instead, for comparison.
With --lod PIXELS, each valve and flange pair smaller than that on screen in a view gets a light version:
half the segments, no bolts, no spokes (Chapter 107, "Detail by size on screen").
The script checks the IFC is unchanged at the end.

Licence: GPL-3.0-or-later.
"""
import hashlib
import json
import math
import pathlib
import sys
import time

import addon_utils
import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MODEL, SWAPS, VIEWS, OUTDIR = argv[:4]
PLAIN = "--plain" in argv
STATS = "--stats" in argv               # count the layer, render nothing
LOD = float(argv[argv.index("--lod") + 1]) if "--lod" in argv else None
LOW = False                             # building the light version of an asset
before = hashlib.sha256(open(MODEL, "rb").read()).hexdigest()
swaps = json.load(open(SWAPS, encoding="utf-8"))
views = json.load(open(VIEWS, encoding="utf-8"))

for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
import bonsai.tool as tool  # noqa: E402
import ifcopenshell.util.element as element  # noqa: E402
import ifcopenshell.util.placement as placement  # noqa: E402
import ifcopenshell.util.system as system  # noqa: E402

# views.py's look, so the plant renders as in Chapters 103 and 104: it loads the model, styles it
# and sets the light, and with --no-render leaves the rendering to this script.
LOOK = pathlib.Path(__file__).resolve().with_name("views.py")
sys.argv = [sys.argv[0], "--", MODEL, VIEWS, OUTDIR, "--no-render"]
exec(compile(open(LOOK, encoding="utf-8").read(), str(LOOK), "exec"))   # loads the model, styles it, sets light
ifc = tool.Ifc.get()
scene = bpy.context.scene

layer = bpy.data.collections.new("Render-only detail (not IFC)")
scene.collection.children.link(layer)
steel = bpy.data.materials.new("Detail steel")
steel.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.47, 0.48, 1)
steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.7
steel.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35
paint = {k: bpy.data.materials.new(f"Detail {k}") for k in swaps["paint"]}
for k, colour in swaps["paint"].items():
    paint[k].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
    paint[k].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
meshes = {}
light = {}                              # full mesh name -> its light version, for --lod


def mesh(key, build):
    """One mesh per kind and size, shared by every instance of it, and with --lod a light version too."""
    global LOW
    if key not in meshes:
        for low in ((False, True) if LOD else (False,)):
            LOW = low
            bm = bmesh.new()
            build(bm)
            m = bpy.data.meshes.new(key + (" light" if low else ""))
            bm.to_mesh(m)
            bm.free()
            for poly in m.polygons:
                poly.use_smooth = True
            if low:
                light[key] = m
            else:
                meshes[key] = m
        LOW = False
    return meshes[key]


def cylinder(bm, radius, depth, z0=0.0, segments=24, matrix=Matrix()):
    if LOW:
        segments = max(6, segments // 2)
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth,
                                 matrix=matrix @ Matrix.Translation((0, 0, z0 + depth / 2)))
    return geom


def flange(bm, dn, z0, facing):
    """A weld-neck flange on the local z axis: hub, disc and bolts. facing +1 grows up from z0."""
    d = swaps["flanges"][str(dn)]
    od, thick, bolts, bolt = d["od"] / 1000, d["thickness"] / 1000, d["bolts"], d["bolt"] / 1000
    pipe = swaps["od"][str(dn)] / 1000
    s = 1 if facing > 0 else -1
    cylinder(bm, od / 2, thick, z0 if s > 0 else z0 - thick)
    cylinder(bm, pipe / 2 * 1.25, thick * 1.4, z0 + s * thick if s > 0 else z0 - thick * 2.4)
    pitch = (od / 2 + pipe / 2 * 1.25) / 2 + od * 0.08
    for k in range(0 if LOW else bolts):
        a = 2 * math.pi * (k + 0.5) / bolts
        at = Matrix.Translation((pitch * math.cos(a), pitch * math.sin(a), 0))
        cylinder(bm, bolt / 2, thick + 0.03, (z0 - 0.015) if s > 0 else (z0 - thick - 0.015), 8, at)


def torus(bm, major, minor, matrix, segments=32, sides=8):
    """A ring in the local XY plane."""
    if LOW:
        segments, sides = segments // 2, 4
    rings = []
    for i in range(segments):
        u = 2 * math.pi * i / segments
        ring = []
        for j in range(sides):
            v = 2 * math.pi * j / sides
            r = major + minor * math.cos(v)
            ring.append(bm.verts.new(matrix @ Vector((r * math.cos(u), r * math.sin(u), minor * math.sin(v)))))
        rings.append(ring)
    for i in range(segments):
        a, b = rings[i], rings[(i + 1) % segments]
        for j in range(sides):
            bm.faces.new((a[j], b[j], b[(j + 1) % sides], a[(j + 1) % sides]))


def place(obj_mesh, matrix, material):
    o = bpy.data.objects.new(obj_mesh.name, obj_mesh)
    o.matrix_world = matrix
    o.data.materials.clear()
    o.data.materials.append(material)
    layer.objects.link(o)
    return o


def axis_matrix(origin, direction):
    """A matrix whose z is the direction, at the origin."""
    z = Vector(direction).normalized()
    m = z.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m.translation = Vector(origin)
    return m


def port_frame(port):
    m = placement.get_local_placement(port.ObjectPlacement)
    return Vector(m[:3, 3]), Vector(m[:3, 2])


def dn_of(e):
    value = element.get_pset(e, "MBR_Line", "NominalDiameter") or "DN50"
    return int(value[2:])


count = {"valves": 0, "flanges": 0, "cages": 0}
if not PLAIN:
    # Valves: hide the stand-in, build the valve along its inlet→outlet axis.
    for valve in ifc.by_type("IfcValve"):
        ports = {p.FlowDirection: port_frame(p) for p in system.get_ports(valve)}
        if "SINK" not in ports or "SOURCE" not in ports:
            continue
        (a, _), (b, _) = ports["SINK"], ports["SOURCE"]
        length, dn = (b - a).length, dn_of(valve)
        kind = element.get_predefined_type(valve)
        name = (element.get_type(valve).Name if element.get_type(valve) else valve.Name).split("-")[0]
        face = swaps["flanges"][str(dn)]["thickness"] / 1000

        def build(bm, dn=dn, length=length, kind=kind, name=name, face=face):
            od = swaps["od"][str(dn)] / 1000
            flange(bm, dn, 0.0, +1)
            flange(bm, dn, length, -1)
            cylinder(bm, od * 0.75, length - 2 * face - 0.02, face + 0.01)              # the body
            stem = Matrix.Rotation(math.radians(-90), 4, "X")                           # up from the body: local +y
            reach = od * 1.6 + 0.10
            cylinder(bm, od * 0.18, reach, 0.0, 12, Matrix.Translation((0, 0, length / 2)) @ stem)
            top = Matrix.Translation((0, reach, length / 2)) @ stem
            if kind == "REGULATING":                                                    # an actuator
                cylinder(bm, od * 0.9 + 0.08, 0.16, 0.0, 24, top)
            elif name == "BALL":                                                        # a lever
                bmesh.ops.create_cube(bm, size=1.0, matrix=top @ Matrix.Translation((0.12 + od * 0.6, 0, 0.02))
                                      @ Matrix.Diagonal((0.24 + od * 1.2, 0.035, 0.012, 1)))
            elif kind != "PRESSURERELIEF":                                              # a handwheel
                torus(bm, od * 0.9 + 0.06, 0.012, top)
                for k in range(0 if LOW else 3):                                        # and its spokes
                    a = math.pi * k / 3
                    bmesh.ops.create_cube(bm, size=1.0, matrix=top @ Matrix.Rotation(a, 4, "Z")
                                          @ Matrix.Diagonal((2 * (od * 0.9 + 0.06), 0.012, 0.012, 1)))
            else:                                                                       # a spring bonnet
                cylinder(bm, od * 0.45, 0.25, 0.0, 16, top)

        up = Vector((0, 0, 1)) if abs((b - a).normalized().z) < 0.9 else Vector((0, 1, 0))
        m = axis_matrix(a, b - a)
        # Turn the valve about its axis so its stem (local +y) points as near up as it can.
        local_up = (m.to_3x3().inverted() @ up)
        m = m @ Matrix.Rotation(math.atan2(-local_up.x, local_up.y), 4, "Z")
        colour = paint["control"] if kind == "REGULATING" else paint["relief"] if kind == "PRESSURERELIEF" else steel
        place(mesh(f"{name}-{kind}-DN{dn}-{length:.3f}", build), m, colour)
        tool.Ifc.get_object(valve).hide_render = True
        count["valves"] += 1

    # Flanges: at every connected port pair where a valve or a nozzle meets something.
    done = set()
    flanged = [e for e in ifc.by_type("IfcValve")] + [e for e in ifc.by_type("IfcDistributionFlowElement")
                                                      if element.get_predefined_type(e) in ("BATTERYLIMIT",)]
    for e in ifc.by_type("IfcPipeSegment"):
        for port in system.get_ports(e):
            other = system.get_connected_port(port)
            if other is None:
                at, facing = port_frame(port)       # an open end: it meets a nozzle in MBR-EQP
            elif other.Nests[0].RelatingObject in flanged:
                continue                            # the valve's own flanges are in its asset
            else:
                continue
            key = tuple(round(v, 3) for v in at)
            if key in done:
                continue
            done.add(key)
            dn = dn_of(e)
            m = axis_matrix(at, -facing)
            place(mesh(f"Flange pair DN{dn}", lambda bm, dn=dn: (flange(bm, dn, 0.0, +1), flange(bm, dn, 0.0, -1))),
                  m, steel)
            count["flanges"] += 1

    # Ladder cages, on ladders taller than 3 m: hoops every 0.9 m from 2.2 m up, and five flat bars.
    for ladder in ifc.by_type("IfcStairFlight"):
        obj = tool.Ifc.get_object(ladder)
        if not obj or obj.dimensions.z < 3.0:
            continue
        lo = obj.matrix_world @ Vector(obj.bound_box[0])
        hi = obj.matrix_world @ Vector(obj.bound_box[6])
        centre = (lo + hi) / 2
        outward = Vector((0, -1, 0)) if (hi - lo).x > (hi - lo).y else Vector((-1, 0, 0))

        def build(bm, height=hi.z - lo.z):
            for z in [2.2 + 0.9 * k for k in range(int((height - 2.2) / 0.9) + 1)]:
                bmesh.ops.create_circle(bm, segments=32, radius=0.35, matrix=Matrix.Translation((0, 0.35, z)))
            for k in range(5):
                a = math.pi * (k + 0.5) / 5
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(
                    (0.35 * math.cos(a), 0.35 + 0.35 * math.sin(a), (2.2 + height) / 2)) @ Matrix.Diagonal(
                    (0.04, 0.008, height - 2.2, 1)))

        m = axis_matrix((centre.x, centre.y, lo.z), (0, 0, 1))
        m = m @ Matrix.Rotation(math.atan2(-outward.x, outward.y) - 0.0, 4, "Z")
        cage = place(mesh(f"Cage {hi.z - lo.z:.2f}", build), m, paint["cage"])
        cage.modifiers.new("Bars", "WIREFRAME").thickness = 0.012
        count["cages"] += 1
print("DETAIL", count)


def triangles(objects):
    return sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(depsgraph).data.polygons)
               for o in objects if o.type == "MESH")


depsgraph = bpy.context.evaluated_depsgraph_get()
detail = list(layer.all_objects)
model_objects = [o for o in scene.objects if o.type == "MESH" and o not in detail]
print("STATS", {"layer objects": len(detail), "layer meshes": len({o.data.name for o in detail}),
                "layer triangles": triangles(detail), "model objects": len(model_objects),
                "model triangles": triangles(model_objects)})
if STATS:
    views["views"] = []
swappable = [o for o in detail if o.data.name in light and not o.data.name.startswith("Cage")]

for view in views["views"]:
    if view["name"] not in swaps["views"]:
        continue
    setup_view(view)   # from views.py
    if LOD:
        bpy.context.view_layer.update()          # setup_view moved the camera: refresh its matrix first
        eye = scene.camera.matrix_world.translation
        wide = max(scene.render.resolution_x, scene.render.resolution_y) * scene.render.resolution_percentage / 100

        def on_screen(o):
            """The asset's size in pixels: the larger side of its bounding box, projected and cut to the frame.
            Behind the camera or outside the frame, it's 0."""
            corners = [world_to_camera_view(scene, scene.camera, o.matrix_world @ Vector(c)) for c in o.bound_box]
            corners = [c for c in corners if c.z > 0]                   # in front of the camera
            if not corners:
                return 0.0
            xs = [min(max(c.x, 0.0), 1.0) for c in corners]
            ys = [min(max(c.y, 0.0), 1.0) for c in corners]
            return max(max(xs) - min(xs), max(ys) - min(ys)) * wide

        for o in swappable:                      # measure on the full mesh, so the test doesn't depend on the last view
            o.data = bpy.data.meshes[o.data.name.removesuffix(" light")]
        sizes = {o.name: on_screen(o) for o in swappable}
        distances = sorted((o.matrix_world.translation - eye).length for o in swappable)
        for o in swappable:
            if sizes[o.name] < LOD:
                full = o.data
                o.data = light[full.name]
                if not o.data.materials:         # the material is the mesh's: carry it across
                    o.data.materials.append(full.materials[0])
        bpy.context.view_layer.update()
        near = sum(1 for o in swappable if not o.data.name.endswith(" light"))
        print(f"LOD {view['name']}: {near} of {len(swappable)} full at {LOD:g} px or more, "
              f"layer triangles {triangles(detail):,}; assets {distances[0]:.0f} to {distances[-1]:.0f} m away, "
              f"{min(sizes.values()):.0f} to {max(sizes.values()):.0f} px")
    suffix = "-plain" if PLAIN else f"-lod{LOD:g}" if LOD else "-detailed"
    scene.render.filepath = str(pathlib.Path(OUTDIR) / f"{view['name']}{suffix}.png")
    started = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"VIEW {view['name']} rendered in {time.perf_counter() - started:.1f} s")

if hashlib.sha256(open(MODEL, "rb").read()).hexdigest() != before:
    sys.exit("The model changed during the render.")
print("DONE, model unchanged")
