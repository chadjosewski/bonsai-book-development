"""Chapter 110: the twin's state at one moment, as a USD layer over the model.

    python twin_state.py MBR-C01.usdc readings.csv sensors.json 2027-06-01T14:45:00 OUT.usda
    blender -b --python twin_state.py -- (the same arguments)     # Blender ships USD's Python API

The model's USD (exported with each prim's IFC data by scripts/twin/usd_export.py) is never edited.
This writes a small stage of its own that sublayers it, and in its own layer overrides only what
the readings say: for each instrument, the reading at the moment asked for, its unit and status,
on the instrument's prim (`twin:value`, `twin:unit`, `twin:status`), and a status material bound
over what the reading is about. A pressure, temperature or flow transmitter colours its line, every
prim whose `ifc:pset:MBR_Line:LineNumber` is the line it's on; a level transmitter colours its vessel.
Green is inside the normal band, amber outside it, red beyond the alarm limits.

Open OUT.usda in Omniverse or Unreal: the model, as issued, with the moment's state over it. Another
moment is another small layer over the same model.

It stops, and writes nothing, if the replay can't be trusted: no row for the moment or two of them,
a configured tag with no instrument in the model or two instruments with the same tag, no column or
no reading for a tag, a reading that isn't a finite number, or an instrument whose line or vessel
has nothing in the model to colour. With --unknown it carries on instead, for a monitoring exercise:
such an instrument gets the status "unknown", a grey material, and the reason, never a colour that
claims a state.

Licence: GPL-3.0-or-later.
"""
import csv
import json
import math
import sys

from pxr import Gf, Sdf, Usd, UsdShade

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
UNKNOWN = "--unknown" in args
args = [a for a in args if a != "--unknown"]
MODEL, READINGS, SENSORS, MOMENT, OUT = args[:5]
COLOURS = {"normal": (0.15, 0.65, 0.25), "warning": (0.95, 0.62, 0.05), "alarm": (0.85, 0.08, 0.06),
           "unknown": (0.5, 0.5, 0.5)}


def status(value, sensor):
    lo, hi = sensor["alarm"]
    if not lo <= value <= hi:
        return "alarm"
    lo, hi = sensor["band"]
    return "normal" if lo <= value <= hi else "warning"


sensors = json.load(open(SENSORS, encoding="utf-8"))
rows = [r for r in csv.DictReader(open(READINGS, encoding="utf-8")) if r["time"] == MOMENT]
if len(rows) != 1:
    sys.exit(f"{READINGS}: {len(rows)} rows for {MOMENT}, expected 1: stopped, nothing written")
row = rows[0]
problems = []

model = Usd.Stage.Open(MODEL)
by_tag, by_line, instruments = {}, {}, {}
for prim in model.Traverse():
    attr = prim.GetAttribute("ifc:tag")
    tag = attr.Get() if attr and attr.IsValid() else None
    line = prim.GetAttribute("ifc:pset:MBR_Line:LineNumber")
    line = line.Get() if line and line.IsValid() else None
    cls = prim.GetAttribute("ifc:class")
    cls = cls.Get() if cls and cls.IsValid() else None
    if cls == "IfcSensor" and tag:
        if tag in instruments:
            problems.append(f"{tag}: two instruments in the model have this tag")
        name = prim.GetAttribute("ifc:name").Get() or ""
        if " on " in name and not line:
            line = name.split(" on ")[1]
        vessel = prim.GetAttribute("ifc:pset:MBR_Instrument:Vessel")
        if vessel and vessel.IsValid():
            instruments[tag] = (prim, None, vessel.Get())
        else:
            instruments[tag] = (prim, line, None)
    elif tag:
        by_tag.setdefault(tag, []).append(prim)
    if line and cls != "IfcSensor":
        by_line.setdefault(line, []).append(prim)

# Check every configured instrument before writing anything.
checked = {}
for tag, sensor in sensors.items():
    reason = None
    if tag not in instruments:
        reason = "no instrument with this tag in the model"
    elif tag not in row or (row[tag] or "").strip() == "":
        reason = f"no reading at {MOMENT}"
    else:
        try:
            value = float(row[tag])
        except ValueError:
            value = math.nan
        if not math.isfinite(value):
            reason = f"reading {row[tag]!r} isn't a finite number"
    if reason is None:
        _, line, vessel = instruments[tag]
        if not (by_line.get(line) if line else by_tag.get(vessel)):
            reason = f"nothing in the model on {line or vessel}"
    checked[tag] = reason
    if reason:
        problems.append(f"{tag}: {reason}")
if problems and not UNKNOWN:
    for problem in problems:
        print(f"FAIL  {problem}")
    sys.exit(f"{len(problems)} problem(s): stopped, nothing written (--unknown to show them as unknown)")

stage = Usd.Stage.CreateNew(OUT)
stage.GetRootLayer().subLayerPaths.append(MODEL)
stage.SetDefaultPrim(stage.OverridePrim(model.GetDefaultPrim().GetPath())) if model.GetDefaultPrim() else None
stage.SetMetadata("upAxis", model.GetMetadata("upAxis"))
stage.SetMetadata("metersPerUnit", model.GetMetadata("metersPerUnit"))
stage.GetRootLayer().customLayerData = {"twin:moment": MOMENT, "twin:model": MODEL}

materials = {}
looks = Sdf.Path("/TwinState")
stage.DefinePrim(looks, "Scope")
for name, colour in COLOURS.items():
    material = UsdShade.Material.Define(stage, looks.AppendChild(f"Status_{name}"))
    shader = UsdShade.Shader.Define(stage, material.GetPath().AppendChild("Surface"))
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*colour))
    shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(c * 0.6 for c in colour)))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.4)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    materials[name] = material

summary = []
worst = {}
SEVERITY = {"normal": 0, "unknown": 1, "warning": 2, "alarm": 3}
for tag, sensor in sensors.items():
    if tag not in instruments:
        continue                         # only with --unknown: there's no prim to mark
    prim, line, vessel = instruments[tag]
    reason = checked[tag]
    value = math.nan if reason else float(row[tag])
    state = "unknown" if reason else status(value, sensor)
    over = stage.OverridePrim(prim.GetPath())
    over.CreateAttribute("twin:value", Sdf.ValueTypeNames.Double, custom=True).Set(value)
    if reason:
        over.CreateAttribute("twin:reason", Sdf.ValueTypeNames.String, custom=True).Set(reason)
    over.CreateAttribute("twin:unit", Sdf.ValueTypeNames.String, custom=True).Set(sensor["unit"])
    over.CreateAttribute("twin:status", Sdf.ValueTypeNames.String, custom=True).Set(state)
    over.CreateAttribute("twin:measures", Sdf.ValueTypeNames.String, custom=True).Set(sensor["measures"])
    targets = [prim] + (by_line.get(line, []) if line else by_tag.get(vessel, []))
    for target in targets:   # two instruments on one vessel: the worse status shows
        path = target.GetPath()
        if SEVERITY[state] >= SEVERITY[worst.get(path, "normal")]:
            worst[path] = state
    summary.append((tag, value, sensor["unit"], state, line or vessel, len(targets)))

for path, state in worst.items():
    # Bind on every mesh under the target, stronger than descendants, so the status wins over the look.
    for p in Usd.PrimRange(model.GetPrimAtPath(path)):
        if p.GetTypeName() in ("Mesh", "Xform"):
            UsdShade.MaterialBindingAPI.Apply(stage.OverridePrim(p.GetPath())).Bind(
                materials[state], bindingStrength=UsdShade.Tokens.strongerThanDescendants)

stage.GetRootLayer().Save()
for tag, value, unit, state, about, count in summary:
    print(f"{tag:8} {value:8.2f} {unit:7} {state:8} {about} ({count} prims)")
print(f"{OUT}: {len(summary)} instruments at {MOMENT}")
