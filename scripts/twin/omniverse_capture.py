"""Chapter 111: open a twin's stage in an Omniverse Kit app and capture views from its cameras.

    <kit app>.bat --no-window --exec "omniverse_capture.py STAGE.usda OUTDIR CAMERA [CAMERA ...]"

Runs inside Kit (USD Composer built from the Kit App Template). Opens the stage, waits for it to
load and for the RTX renderer to settle, then, for each camera named (a view's name, as the
render scripts named the cameras), makes it the viewport's camera and writes OUTDIR/<camera>.png.
The stage is only read. Kit quits when it's done.

Licence: GPL-3.0-or-later.
"""
import asyncio
import os
import sys

import carb
import omni.kit.app
import omni.usd
from pxr import Usd, UsdGeom
from omni.kit.viewport.utility import capture_viewport_to_file, get_active_viewport

args = sys.argv[1:]
STAGE, OUTDIR, CAMERAS = args[0], args[1], args[2:]
SETTLE = 240                         # frames for RTX's accumulation to settle on each view


async def frames(n):
    app = omni.kit.app.get_app()
    for _ in range(n):
        await app.next_update_async()


async def main():
    context = omni.usd.get_context()
    await context.open_stage_async(STAGE)
    await frames(60)
    while context.get_stage_loading_status()[2] > 0:   # files still loading
        await frames(10)
    stage = context.get_stage()
    cameras = {p.GetName().lstrip("_"): p.GetPath() for p in stage.Traverse() if p.GetTypeName() == "Camera"}
    viewport = get_active_viewport()
    viewport.resolution = (1920, 1080)
    os.makedirs(OUTDIR, exist_ok=True)
    for name in CAMERAS:
        path = next((v for k, v in cameras.items() if k == name or k.replace("_", "-") == name), None)
        if path is None:
            carb.log_error(f"TWIN: no camera {name}; cameras: {sorted(cameras)}")
            continue
        viewport.camera_path = str(path)
        # Kit draws the other cameras' gizmos, sized for a centimetre stage: in this metre stage they're
        # a hundred times too big. Hide them, in the session layer, which isn't saved.
        with Usd.EditContext(stage, stage.GetSessionLayer()):
            for other in cameras.values():
                imageable = UsdGeom.Imageable(stage.GetPrimAtPath(other))
                (imageable.MakeVisible if other == path else imageable.MakeInvisible)()
        await frames(SETTLE)
        out = os.path.join(OUTDIR, f"{name}.png")
        capture = capture_viewport_to_file(viewport, out)
        await capture.wait_for_result()
        await frames(5)
        print(f"TWIN: captured {out}", flush=True)
    omni.kit.app.get_app().post_quit()
    await frames(30)
    os._exit(0)   # a windowless Kit can linger after post_quit; the captures are written, so leave


asyncio.ensure_future(main())
