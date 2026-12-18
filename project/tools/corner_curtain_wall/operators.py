"""The operator: build a corner curtain wall along the active object's path.

Licence: GPL-3.0-or-later.
"""
import bpy
import bonsai.tool as tool
import bonsai.bim.import_ifc as import_ifc
import ifcopenshell.util.element

from .core import CornerError, add_corner_curtain_wall


def path_points(obj):
    """The vertices of a mesh drawn as one open path, in order, in world plan coordinates."""
    mesh = obj.data
    links = {v.index: [] for v in mesh.vertices}
    for edge in mesh.edges:
        a, b = edge.vertices
        links[a].append(b)
        links[b].append(a)
    ends = [i for i, n in links.items() if len(n) == 1]
    if len(ends) != 2 or any(len(n) > 2 for n in links.values()) or len(mesh.edges) != len(mesh.vertices) - 1:
        raise CornerError("draw the glass line as one open path of connected edges")
    order, previous, current = [ends[0]], None, ends[0]
    while len(order) < len(mesh.vertices):
        current, previous = next(n for n in links[current] if n != previous), current
        order.append(current)
    world = obj.matrix_world
    return [tuple((world @ mesh.vertices[i].co)[:2]) for i in order]


def load(elements):
    """Make Blender objects for new IFC elements, as Bonsai does for openings."""
    settings = import_ifc.IfcImportSettings.factory()
    importer = import_ifc.IfcImporter(settings)
    importer.file = tool.Ifc.get()
    importer.calculate_unit_scale()
    importer.process_context_filter()
    importer.material_creator.load_existing_materials()
    importer.create_generic_elements(set(elements))
    for obj in importer.added_data.values():
        tool.Collector.assign(obj, should_clean_users_collection=False)
    return list(importer.added_data.values())


class AddCornerCurtainWall(bpy.types.Operator, tool.Ifc.Operator):
    bl_idname = "corner_curtain_wall.add"
    bl_label = "Add Corner Curtain Wall"
    bl_description = "Build a curtain wall along the active object's path, glazed at its corners"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        if tool.Ifc.get() is None:
            cls.poll_message_set("Open or create an IFC project first")
            return False
        if obj is None or obj.type != "MESH" or tool.Ifc.get_entity(obj):
            cls.poll_message_set("Make a mesh drawn along the glass line the active object; not an IFC element")
            return False
        if tool.Root.get_default_container() is None:
            cls.poll_message_set("Set a default container (a storey) first")
            return False
        return True

    def _execute(self, context):
        props = context.scene.corner_curtain_wall
        model = tool.Ifc.get()
        guide = context.active_object
        try:
            if not props.mullion_type or not props.glass_type:
                raise CornerError("the project needs a mullion type and a glass type")
            wall = add_corner_curtain_wall(
                model, tool.Root.get_default_container(), path_points(guide), props.height,
                model.by_id(int(props.mullion_type)), model.by_id(int(props.glass_type)),
                module=props.module, name=props.name)
        except CornerError as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        objects = load([wall] + list(ifcopenshell.util.element.get_decomposition(wall)))
        guide.hide_set(True)
        for obj in context.selected_objects:
            obj.select_set(False)
        for obj in objects:
            obj.select_set(True)
        context.view_layer.objects.active = tool.Ifc.get_object(wall)
        parts = len(objects) - 1
        self.report({"INFO"}, f"{props.name}: {parts} parts")


GUARD = __import__("pathlib").Path(__file__).with_name("guard.ids")
last_result = {}            # what the last AddCornerCurtainWallFromPoints did, for the bridge to report


def guard_failures(model, elements, ids_path=GUARD):
    """The new elements that fail the guard IDS, as (specification, element name) pairs."""
    from ifctester import ids

    specification = ids.open(str(ids_path))
    specification.validate(model)
    new = set(elements)
    return [(spec.name, element.Name) for spec in specification.specifications
            for element in spec.failed_entities if element in new]


class AddCornerCurtainWallFromPoints(bpy.types.Operator, tool.Ifc.Operator):
    """The same tool, driven by values instead of a guide: for scripts and the bridge. After
    building, the new elements are checked against the guard IDS; if any fail, they're removed
    again and nothing is loaded."""
    bl_idname = "corner_curtain_wall.add_points"
    bl_label = "Add Corner Curtain Wall from Points"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    arguments: bpy.props.StringProperty(description="JSON: storey, points, height, mullion_type, glass_type, "
                                                    "module, name; the storey and types by GlobalId")

    def _execute(self, context):
        import json
        import ifcopenshell.api.root

        last_result.clear()
        model = tool.Ifc.get()
        args = json.loads(self.arguments)
        try:
            wall = add_corner_curtain_wall(
                model, model.by_guid(args["storey"]), args["points"], float(args["height"]),
                model.by_guid(args["mullion_type"]), model.by_guid(args["glass_type"]),
                module=float(args.get("module", 1.35)), name=args.get("name", "Curtain wall"))
        except (CornerError, RuntimeError, KeyError) as error:
            last_result.update(ok=False, error=str(error))
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        parts = list(ifcopenshell.util.element.get_decomposition(wall))
        failures = guard_failures(model, [wall] + parts)
        if failures:
            for element in parts + [wall]:
                ifcopenshell.api.root.remove_product(model, product=element)
            last_result.update(ok=False, error="the new curtain wall failed the guard IDS and was removed",
                               failures=failures[:10])
            self.report({"ERROR"}, last_result["error"])
            return {"CANCELLED"}
        load([wall] + parts)
        last_result.update(ok=True, global_id=wall.GlobalId, name=wall.Name, parts=len(parts))


bridge = None


def _pump():
    if bridge is None:
        return None                                  # stops the timer
    bridge.process()
    return 0.1


class StartBridge(bpy.types.Operator):
    bl_idname = "corner_curtain_wall.start_bridge"
    bl_label = "Start Agent Bridge"
    bl_description = "Let a local MCP server send this Blender read-only queries, and edits if allowed"

    allow_edits: bpy.props.BoolProperty(name="Allow Edits", default=False)

    def execute(self, context):
        global bridge
        from . import bridge as bridge_module, commands

        if bridge is not None:
            bridge.stop()
        bridge = bridge_module.Bridge(commands.READ, commands.EDIT, allow_edits=self.allow_edits)
        bpy.app.timers.register(_pump, persistent=True)
        self.report({"INFO"}, f"Bridge on port {bridge.port}, edits {'allowed' if self.allow_edits else 'off'}")
        return {"FINISHED"}


class StopBridge(bpy.types.Operator):
    bl_idname = "corner_curtain_wall.stop_bridge"
    bl_label = "Stop Agent Bridge"

    def execute(self, context):
        global bridge
        if bridge is not None:
            bridge.stop()
            bridge = None
        return {"FINISHED"}
