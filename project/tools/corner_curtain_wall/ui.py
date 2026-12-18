"""The panel, in the Viewport's sidebar (N), on its own tab.

Licence: GPL-3.0-or-later.
"""
import bpy
import bonsai.tool as tool


class VIEW3D_PT_corner_curtain_wall(bpy.types.Panel):
    bl_label = "Corner Curtain Wall"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Curtain Wall"

    @classmethod
    def poll(cls, context):
        return tool.Ifc.get() is not None

    def draw(self, context):
        props = context.scene.corner_curtain_wall
        layout = self.layout
        layout.use_property_split = True
        layout.prop(props, "mullion_type")
        layout.prop(props, "glass_type")
        layout.prop(props, "module")
        layout.prop(props, "height")
        layout.prop(props, "name")
        container = tool.Root.get_default_container()
        layout.label(text=f"In: {container.Name if container else 'no default container'}", icon="OUTLINER_COLLECTION")
        layout.operator("corner_curtain_wall.add", icon="MOD_LATTICE")

        from . import operators
        box = layout.box()
        if operators.bridge is None:
            box.label(text="Agent bridge: off", icon="UNLINKED")
            row = box.row(align=True)
            row.operator("corner_curtain_wall.start_bridge", text="Start, Read-Only").allow_edits = False
            row.operator("corner_curtain_wall.start_bridge", text="Start, With Edits").allow_edits = True
        else:
            edits = "edits allowed" if operators.bridge.allow_edits else "read-only"
            box.label(text=f"Agent bridge: port {operators.bridge.port}, {edits}", icon="LINKED")
            box.operator("corner_curtain_wall.stop_bridge")
