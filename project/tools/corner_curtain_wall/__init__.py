"""Corner Curtain Wall: a Bonsai tool for curtain walls that turn their corners in glass.

`core` is plain IfcOpenShell and imports nothing from Blender, so it can be used and tested
anywhere. The Blender parts (`prop`, `operator`, `ui`) are imported only when Blender registers
the extension.

Licence: GPL-3.0-or-later.
"""

BONSAI = (0, 9)         # the major and minor release this was tested with
_classes = []


def bonsai_version():
    """Bonsai's (major, minor), or None if it isn't installed and enabled."""
    try:
        import bonsai
        return int(bonsai.bbim_semver["major"]), int(bonsai.bbim_semver["minor"])
    except (ImportError, AttributeError, KeyError, TypeError):
        return None


def register():
    import bpy

    found = bonsai_version()
    if found is None:
        raise RuntimeError("Corner Curtain Wall needs Bonsai: install and enable it first")
    if found != BONSAI:
        raise RuntimeError(f"Corner Curtain Wall is tested with Bonsai {BONSAI[0]}.{BONSAI[1]}.x, "
                           f"not {found[0]}.{found[1]}: install a matching release of this extension")
    from . import operators, prop, ui

    _classes[:] = [prop.CornerCurtainWallProperties, operators.AddCornerCurtainWall, operators.AddCornerCurtainWallFromPoints,
                   operators.StartBridge, operators.StopBridge, ui.VIEW3D_PT_corner_curtain_wall]
    for cls in _classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.corner_curtain_wall = bpy.props.PointerProperty(type=prop.CornerCurtainWallProperties)


def unregister():
    import bpy
    from . import operators

    if operators.bridge is not None:
        operators.bridge.stop()
        operators.bridge = None

    del bpy.types.Scene.corner_curtain_wall
    for cls in reversed(_classes):
        bpy.utils.unregister_class(cls)
