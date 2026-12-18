"""Create every drawing and every sheet of a model in Bonsai, without its interface (Chapter 77.2).

    blender -b --python scripts/drawings/create_set.py -- MODEL.ifc [LINKED.ifc ...]
    blender --python scripts/drawings/create_set.py -- MODEL.ifc ...     # for shaded underlays
    blender -b --python scripts/drawings/create_set.py -- MODEL.ifc --sheets-only   # a new title block
    blender --python scripts/drawings/create_set.py -- MODEL.ifc --only "SOUTH ELEVATION,NORTH ELEVATION"

Loads the model, links the other models given, so that drawings draw them as Chapter 65 does,
creates each drawing's SVG in drawings/ and each sheet's in sheets/, beside the model, as
Create Drawing and Create Sheets do. Run it with the capture profile's Bonsai.

Licence: GPL-3.0-or-later.
"""
import os
import shutil
import sys
import time

import bpy

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    sheets_only = "--sheets-only" in args      # the drawings are made: only the sheets again
    args = [a for a in args if a != "--sheets-only"]
    only = None     # --only "NAME,NAME": just these drawings, then every sheet
    if "--only" in args:
        i = args.index("--only")
        only = set(args[i + 1].split(","))
        del args[i:i + 2]
    model_path, links = args[0], args[1:]
    start = time.time()
    bpy.ops.bim.load_project(filepath=model_path)

    import bonsai.tool as tool  # noqa: E402

    for link in ([] if sheets_only else links):
        result = bpy.ops.bim.link_ifc(filepath=link, use_relative_path=True)
        print("linked", link, result, f"{time.time() - start:.0f} s")
    bpy.context.scene.DocProperties.should_draw_linked_projects = True

    model = tool.Ifc.get()
    cameras = sorted((a for a in model.by_type("IfcAnnotation") if a.ObjectType == "DRAWING"
                      and (only is None or a.Name in only)), key=lambda a: a.Name)
    import ifcopenshell.api.pset  # noqa: E402
    import ifcopenshell.util.element  # noqa: E402

    for camera in ([] if sheets_only else cameras):
        bpy.ops.bim.activate_drawing(drawing=camera.id())
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
        underlay = bpy.app.background and pset.get("HasUnderlay")
        if underlay:
            # A shaded underlay is an OpenGL render, which a background Blender can't make: the
            # drawing is created with its linework only, and the setting put back afterwards (the model isn't
            # saved, so the change never reaches the file).
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"HasUnderlay": False})
        result = bpy.ops.bim.create_drawing(print_all=False, open_viewer=False)
        if underlay:
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"HasUnderlay": True})
        print("drawing", camera.Name, result, "(linework only: no OpenGL here)" if underlay else "",
              f"{time.time() - start:.0f} s")

    for schedule in (d for d in model.by_type("IfcDocumentInformation") if d.Scope == "SCHEDULE"):
        tool.Drawing.create_svg_schedule(schedule)      # as Build Schedule does, without the viewer
        # Build Schedule names the SVG after the spreadsheet; the sheet's layout after the schedule.
        folder = os.path.join(os.path.dirname(model_path), "schedules")
        source = os.path.splitext(os.path.basename(schedule.HasDocumentReferences[0].Location))[0] + ".svg" \
            if schedule.HasDocumentReferences else None
        target = os.path.join(folder, f"{schedule.Name}.svg")
        if source and os.path.exists(os.path.join(folder, source)) and source != os.path.basename(target):
            shutil.copyfile(os.path.join(folder, source), target)
        print("schedule", schedule.Name, f"{time.time() - start:.0f} s")

    # Bonsai's view-title marker, which every sheet's layout uses, as Create Sheets expects it.

    import bonsai  # noqa: E402

    marker = os.path.join(os.path.dirname(model_path), "layouts", "assets", "view-title.svg")
    if not os.path.exists(marker):
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        shutil.copyfile(os.path.join(os.path.dirname(bonsai.__file__), "bim", "data", "assets", "view-title.svg"), marker)

    bpy.ops.bim.load_sheets()
    props = bpy.context.scene.DocProperties
    for index, sheet in enumerate(props.sheets):
        if not sheet.is_sheet:
            continue
        props.active_sheet_index = index
        try:
            result = bpy.ops.bim.create_sheets()
        except RuntimeError as error:
            result = f"FAILED: {str(error).splitlines()[-1]}"
        print("sheet", sheet.identification, result, f"{time.time() - start:.0f} s")
    print("done", f"{time.time() - start:.0f} s")


def in_window():
    """With a window (no -b), drawings with a shaded underlay can be made: Bonsai renders the
    underlay with OpenGL, which a background Blender hasn't got. Run in a 3D view, then quit."""
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    bpy.context.scene.cursor.location = (0.0, 0.0, -10000.0)   # the underlay is a picture of the view, cursor and all
    try:
        with bpy.context.temp_override(window=window, screen=window.screen, area=area, region=region,
                                       scene=window.scene, view_layer=window.view_layer):
            main()
    finally:
        bpy.ops.wm.quit_blender()


if bpy.app.background:
    main()
else:
    bpy.app.timers.register(in_window, first_interval=2.0)
