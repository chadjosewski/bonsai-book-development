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

Licence: GPL-3.0-or-later.
"""
import csv
import json
import sys

from pxr import Gf, Sdf, Usd, UsdShade

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
MODEL, READINGS, SENSORS, MOMENT, OUT = args[:5]
COLOURS = {"normal": (0.15, 0.65, 0.25), "warning": (0.95, 0.62, 0.05), "alarm": (0.85, 0.08, 0.06)}


def status(value, sensor):
    lo, hi = sensor["alarm"]
    if not lo <= value <= hi:
        return "alarm"
    lo, hi = sensor["band"]
    return "normal" if lo <= value <= hi else "warning"


sensors = json.load(open(SENSORS, encoding="utf-8"))
row = next(r for r in csv.DictReader(open(READINGS, encoding="utf-8")) if r["time"] == MOMENT)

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
        instruments[tag] = prim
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
SEVERITY = {"normal": 0, "warning": 1, "alarm": 2}
for tag, sensor in sensors.items():
    if tag not in instruments or tag not in row:
        continue
    prim, line, vessel = instruments[tag]
    value = float(row[tag])
    state = status(value, sensor)
    over = stage.OverridePrim(prim.GetPath())
    over.CreateAttribute("twin:value", Sdf.ValueTypeNames.Double, custom=True).Set(value)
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
