"""Chapter 112: open a twin's stage in Unreal Engine and capture views from its cameras.

    set TWIN_STAGE=STAGE.usda & set TWIN_OUT=OUTDIR & set TWIN_VIEWS=views.json & set TWIN_CAMERAS=VIEW,VIEW
    UnrealEditor.exe BonsaiTwin.uproject          (the project runs this script at startup)

The project's DefaultEngine.ini names this script as a Python startup script, so it runs in the
open editor; -ExecutePythonScript would run it too, but Unreal 5.8 then quits the editor at once,
before the stage has loaded. Paths use forward slashes: Unreal's command line reads \t as a tab.

Runs in the Unreal Editor with the USD Importer and Python plugins. It opens an empty level, spawns
a USD Stage Actor on the stage, so the stage stays USD and isn't imported (a change to the twin's
state layer shows the next time the stage reloads), waits for it to load, then for each camera
named, takes a 1920 × 1080 high-resolution screenshot through a CineCameraActor set from the views
file the renders used (the USD's own cameras don't come through the stage actor as actors). The stage is only read. The editor quits when it's done.

Licence: GPL-3.0-or-later.
"""
import json
import math
import os

import unreal

WAIT = 1800     # editor ticks for the stage to load, shaders to compile and Lumen to settle
SHOT = 600      # ticks per view
state = {"tick": 0, "queue": [], "current": None, "out": None, "handle": None, "done": [], "started": 0.0,
         "stage": None}


def camera_actor(name):
    """A CineCameraActor for a view, set from the views file the renders used: USD's metres, Z up and
    right-handed, become Unreal's centimetres, Z up and left-handed, so y changes sign."""
    view = next((v for v in state["views"] if v["name"] == name), None)
    if view is None:
        return None
    (x, y, z), (tx, ty, tz) = view["camera"], view["target"]
    dx, dy, dz = tx - x, ty - y, tz - z
    yaw = math.degrees(math.atan2(-dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    camera = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.CineCameraActor, unreal.Vector(x * 100, -y * 100, z * 100), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    camera.set_actor_label(f"Twin {name}")
    component = camera.get_cine_camera_component()
    filmback = component.get_editor_property("filmback")
    filmback.set_editor_property("sensor_width", 36.0)
    filmback.set_editor_property("sensor_height", 20.25)
    component.set_editor_property("filmback", filmback)
    component.set_editor_property("current_focal_length", float(view["lens"]))
    return camera


def verify(out, started):
    """The screenshot is there, is a PNG, isn't empty and was written by this run."""
    try:
        with open(out, "rb") as f:
            head = f.read(24)
        fresh = os.path.getmtime(out) >= started
    except OSError:
        return False
    width, height = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    return head[:8] == b"\x89PNG\r\n\x1a\n" and fresh and (width, height) == (1920, 1080)


def finish():
    """A manifest of what was asked for and what was made, beside the images, then quit."""
    import hashlib
    rows = []
    for name, out, ok in state["done"]:
        digest = hashlib.sha256(open(out, "rb").read()).hexdigest() if ok else None
        rows.append({"camera": name, "file": os.path.basename(out) if out else None, "ok": ok, "sha256": digest})
    failed = [r["camera"] for r in rows if not r["ok"]]
    manifest = {"stage": state["stage"], "state_time": os.environ.get("TWIN_TIME"), "engine": "Unreal Editor",
                "complete": not failed, "views": rows}
    with open(os.path.join(state["out"], "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"TWIN: {len(rows) - len(failed)} of {len(rows)} captured and checked"
          + (f"; FAILED: {', '.join(failed)}" if failed else ""), flush=True)
    unreal.unregister_slate_post_tick_callback(state["handle"])
    unreal.SystemLibrary.quit_editor()


def tick(delta):
    state["tick"] += 1
    t = state["tick"]
    if t < WAIT:
        return
    if state["current"]:                 # a screenshot asked for: wait for its file, up to SHOT ticks
        name, out, asked = state["current"]
        if verify(out, state["started"]):
            print(f"TWIN: captured {name}: {out}", flush=True)
            state["done"].append((name, out, True))
        elif t - asked < SHOT:
            return
        else:
            print(f"TWIN: FAILED {name}: no valid 1920 x 1080 PNG at {out} after {SHOT} ticks", flush=True)
            state["done"].append((name, out, False))
        state["current"] = None
    if not state["queue"]:
        finish()
        return
    name = state["queue"].pop(0)
    camera = camera_actor(name)
    if camera is None:
        print(f"TWIN: FAILED {name}: no such view in {os.environ['TWIN_VIEWS']}", flush=True)
        state["done"].append((name, None, False))
        return
    out = os.path.join(state["out"], f"{name}.png")
    if os.path.exists(out):
        os.remove(out)                   # an old image must not pass for this run's
    unreal.AutomationLibrary.take_high_res_screenshot(1920, 1080, out, camera)
    state["current"] = (name, out, t)


def start():
    import time
    state["started"] = time.time()
    stage_path = os.environ["TWIN_STAGE"].replace("\\", "/")
    state["stage"] = stage_path
    state["out"] = os.environ["TWIN_OUT"].replace("\\", "/")
    state["queue"] = os.environ["TWIN_CAMERAS"].split(",")
    state["views"] = json.load(open(os.environ["TWIN_VIEWS"], encoding="utf-8"))["views"]
    print(f"TWIN: stage {stage_path}, {len(state['queue'])} cameras", flush=True)
    unreal.EditorLevelLibrary.new_level("/Game/Twin")
    # The new level is the editor's open-world template: a sky, a sun, and a landscape whose surface is
    # at z 0, the plane of the plant's pad. Two surfaces in one plane fight in the depth buffer (the
    # blotchy ground of the first captures), so the landscape goes down a metre, out of the way, and
    # still reaches to the horizon.
    for actor in unreal.EditorLevelLibrary.get_all_level_actors():
        if actor.get_class().get_name().startswith("Landscape"):
            location = actor.get_actor_location()
            actor.set_actor_location(unreal.Vector(location.x, location.y, location.z - 100), False, False)
    # The stage's sky dome is 700 nits, for Omniverse (Chapter 110). Unreal's USD Importer turns a dome
    # light into a sky light and reads the intensity as its multiplier, which is about 1 in daylight:
    # at 700 every view is white. A small layer of Unreal's own, over the stage, turns the dome down;
    # the stage and its layers aren't touched.
    folder, name = os.path.split(stage_path)
    unreal_layer = f"{folder}/{os.path.splitext(name)[0]}.unreal.usda"   # beside the stage, so the sublayer path is relative
    with open(unreal_layer, "w", encoding="utf-8") as f:
        f.write(f'#usda 1.0\n(\n    defaultPrim = "root"\n    metersPerUnit = 1\n    upAxis = "Z"\n'
                f'    subLayers = [@./{name}@]\n)\n\n'
                f'over "root"\n{{\n    over "Sky"\n    {{\n        float inputs:intensity = {os.environ.get("TWIN_SKY", "0.2")}\n    }}\n}}\n')
    os.makedirs(state["out"], exist_ok=True)
    stage_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.UsdStageActor, unreal.Vector(0, 0, 0))
    stage_actor.set_editor_property("root_layer", unreal.FilePath(unreal_layer))
    # Exposure: the stage's lights are in physical units (Chapter 110 sets a daylight sun and a sky
    # dome), so fix the exposure for daylight rather than let auto exposure chase it.
    volume = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    volume.set_editor_property("unbound", True)
    settings = volume.get_editor_property("settings")
    settings.set_editor_property("override_auto_exposure_method", True)
    settings.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    settings.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
    settings.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
    settings.set_editor_property("override_auto_exposure_bias", True)
    settings.set_editor_property("auto_exposure_bias", float(os.environ.get("TWIN_EV", "-10")))
    volume.set_editor_property("settings", settings)
    state["handle"] = unreal.register_slate_post_tick_callback(tick)


if os.environ.get("TWIN_STAGE"):   # opened by hand, the project captures nothing
    start()
