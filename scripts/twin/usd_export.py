"""Export a Bonsai scene to OpenUSD with each element's IFC identity on its prim (Chapter 110).

Imported by the render scripts (scripts/render/render_views.py and the gas plant's views.py) when
they're given --usd OUT.usd: after the look and the cameras are set up, every rendered element is
tagged with its IFC data as Blender custom properties, and Blender's USD exporter writes them as
the prims' userProperties. Then a pass with USD's own Python API (pxr, which Blender ships) moves
them to an `ifc:` namespace on each prim, where Omniverse, Unreal and any USD tool can read them:

    ifc:globalId   the element's GlobalId: the key a twin's live data is joined on
    ifc:class      IfcPipeSegment, IfcSensor, ...
    ifc:name, ifc:tag, ifc:objectType, ifc:container, ifc:systems
    ifc:pset:<Pset>:<Property>   every single value in the element's property sets

The model isn't changed: the IFC is read, and the USD is a view of it, like a drawing or a render.

Licence: GPL-3.0-or-later.
"""
import json
import re

import bpy

PREFIX = "ifc_"


def _key(text):
    return re.sub(r"[^A-Za-z0-9_]", "_", text)


def tag(objects, tool, element):
    """Put each object's IFC data on it as custom properties; returns the objects tagged."""
    tagged = []
    for obj in objects:
        entity = tool.Ifc.get_entity(obj)
        if not entity or not entity.is_a("IfcProduct"):
            continue
        obj[PREFIX + "globalId"] = entity.GlobalId
        obj[PREFIX + "class"] = entity.is_a()
        for attribute in ("Name", "Tag", "ObjectType", "PredefinedType"):
            value = getattr(entity, attribute, None)
            if value:
                obj[PREFIX + attribute[0].lower() + attribute[1:]] = str(value)
        container = element.get_container(entity)
        if container:
            obj[PREFIX + "container"] = container.Name or ""
        systems = [rel.RelatingGroup.Name for rel in getattr(entity, "HasAssignments", [])
                   if rel.is_a("IfcRelAssignsToGroup") and rel.RelatingGroup.is_a("IfcSystem") and rel.RelatingGroup.Name]
        if systems:
            obj[PREFIX + "systems"] = "; ".join(sorted(set(systems)))
        # Blender limits a property's name to 63 characters, so the property sets travel as one JSON
        # string, and the USD pass below spreads them out into attributes of their own.
        psets = {pset: {k: v for k, v in props.items() if k != "id" and isinstance(v, (str, int, float, bool))}
                 for pset, props in element.get_psets(entity).items()}
        obj[PREFIX + "psets"] = json.dumps({k: v for k, v in psets.items() if v})
        tagged.append(obj)
    return tagged


def export(path, objects, extra=()):
    """Write the objects (and cameras, lights) to USD, then move their IFC data into the ifc: namespace."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in list(objects) + list(extra):
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = next(iter(objects), None)
    bpy.ops.wm.usd_export(filepath=path, selected_objects_only=True, export_materials=True,
                          export_custom_properties=True, generate_preview_surface=True, export_cameras=True,
                          export_lights=True)
    from pxr import Sdf, Usd

    stage = Usd.Stage.Open(path)
    moved = 0
    for prim in stage.Traverse():
        for attr in list(prim.GetAttributes()):
            name = attr.GetName()
            if not name.startswith("userProperties:" + PREFIX):
                continue
            key = name[len("userProperties:" + PREFIX):]
            if key == "psets":
                for pset, props in json.loads(attr.Get()).items():
                    for prop, value in props.items():
                        kind = {bool: Sdf.ValueTypeNames.Bool, int: Sdf.ValueTypeNames.Int,
                                float: Sdf.ValueTypeNames.Double}.get(type(value), Sdf.ValueTypeNames.String)
                        prim.CreateAttribute(f"ifc:pset:{_key(pset)}:{_key(prop)}", kind, custom=True).Set(
                            value if kind != Sdf.ValueTypeNames.String else str(value))
                        moved += 1
            else:
                prim.CreateAttribute(f"ifc:{key}", attr.GetTypeName(), custom=True).Set(attr.Get())
                moved += 1
            prim.RemoveProperty(name)
        if prim.HasAttribute("ifc:globalId"):
            prim.SetCustomDataByKey("ifc:globalId", prim.GetAttribute("ifc:globalId").Get())
    # Cameras: Blender writes the lens and the sensor in tenths of a scene unit, as USD's schema says,
    # but Omniverse and Unreal read them as millimetres. Write them in millimetres, from Blender's own.
    from pxr import UsdGeom, UsdLux
    lenses = {o.name: o.data for o in extra if o.type == "CAMERA"}
    for prim in stage.Traverse():
        if prim.GetTypeName() == "Camera":
            names = (prim.GetName().lstrip("_"), prim.GetParent().GetName().lstrip("_"))
            data = next((d for n, d in lenses.items() if n in names or _key(n) in names), None)
            if data is not None:
                camera = UsdGeom.Camera(prim)
                camera.GetFocalLengthAttr().Set(float(data.lens))
                camera.GetHorizontalApertureAttr().Set(float(data.sensor_width))
                camera.GetVerticalApertureAttr().Set(float(data.sensor_width) * 9 / 16)
                camera.GetClippingRangeAttr().Set((0.05, 5000.0))
        # The sun: Blender's sun strength is irradiance in W/m², a USD distant light's intensity is in
        # nits; set it to a daylight value, and add a sky dome, so the stage is lit outside Blender.
        if prim.GetTypeName() == "DistantLight":
            UsdLux.DistantLight(prim).GetIntensityAttr().Set(3000.0)
            UsdLux.DistantLight(prim).GetAngleAttr().Set(0.53)
    # Ground coverings: the gas plant's gravel pad is a PAVING slab whose top is at 0, where the roads,
    # the footings and the control room's floor also have their tops. A ray tracer shows the shared
    # plane as one colour; a real-time renderer's depth buffer can't tell the faces apart and shows
    # both in patches (z-fighting). Sink every paving slab 10 mm in the USD, below what sits on it.
    sunk = 0
    for prim in stage.Traverse():
        if (prim.HasAttribute("ifc:class") and prim.GetAttribute("ifc:class").Get() == "IfcSlab"
                and prim.HasAttribute("ifc:predefinedType") and prim.GetAttribute("ifc:predefinedType").Get() == "PAVING"
                and prim.IsA(UsdGeom.Xformable)):
            xformable = UsdGeom.Xformable(prim)
            order = xformable.GetOrderedXformOps()
            sink = xformable.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble, "sink")
            sink.Set((0.0, 0.0, -0.01))
            xformable.SetXformOpOrder([sink] + order)   # outermost: 10 mm down in the parent's frame
            sunk += 1
    root = stage.GetDefaultPrim() or next(iter(stage.GetPseudoRoot().GetChildren()))
    # Blender writes its world as a dome light too, textured with a flat grey EXR. Two domes leave the
    # renderer to pick a background, and Omniverse picked the textured one, at a fifth of a nit: a black
    # sky. Keep only the sky dome.
    for prim in list(stage.Traverse()):
        if prim.GetTypeName() == "DomeLight" and prim.GetName() != "Sky":
            prim.SetActive(False)
    sky = UsdLux.DomeLight.Define(stage, root.GetPath().AppendChild("Sky"))
    sky.GetIntensityAttr().Set(700.0)
    sky.GetColorAttr().Set((0.75, 0.85, 1.0))
    stage.GetRootLayer().Save()
    print(f"USD {path}: {sunk} paving slab(s) sunk 10 mm")
    print(f"USD {path}: {moved} IFC values on {sum(1 for p in stage.Traverse() if p.HasAttribute('ifc:globalId'))} prims")
    return stage


def omissions(path, tool, element, why=None):
    """Beside the USD, a CSV of every IfcElement in the model that has no prim in it, and why: so the
    difference between the model's count and the stage's is a list, not just a number. `why(entity)`,
    from the render script, names the rule that hid an element, where it knows one."""
    import csv
    import pathlib
    out = pathlib.Path(path).with_name(pathlib.Path(path).stem + "-omitted.csv")
    rows = []
    for entity in tool.Ifc.get().by_type("IfcElement"):
        obj = tool.Ifc.get_object(entity)
        if entity.is_a("IfcFeatureElementSubtraction"):
            reason = "an opening: a void cut from its host, not a surface"
        elif obj is None:
            reason = "no object in the scene: no body representation to draw"
        elif obj.type != "MESH":
            reason = f"not a mesh in the scene ({obj.type.lower()})"
        elif obj.hide_render:
            reason = (why(entity) if why else None) or "hidden from rendering in the first view"
        else:
            continue
        rows.append((entity.GlobalId, entity.is_a(), entity.Name or "", reason))
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["GlobalId", "Class", "Name", "Reason"])
        writer.writerows(sorted(rows, key=lambda r: (r[3], r[1], r[2])))
    print(f"USD omissions: {len(rows)} elements, listed in {out.name}")
    return out
