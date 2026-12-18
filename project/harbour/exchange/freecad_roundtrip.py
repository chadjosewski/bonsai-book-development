"""Round-trip a Bonsai model through FreeCAD's BIM workbench, both ways it can (Chapter 70).

    freecadcmd freecad_roundtrip.py      (with MODEL and OUT set in the environment)

1. Legacy: import the IFC into FreeCAD's own objects (Arch walls, windows and so on), then export
   them to a new IFC. This is FreeCAD as an authoring tool with IFC as an exchange format.
2. Native: open the IFC as it is (FreeCAD 1.x's NativeIFC), change one door's Tag, and save it.
   FreeCAD's objects stand for the IFC's entities, and saving writes the same file back.

Run in FreeCAD 1.1.4 on ARC-28, the legacy import fails at once (see Chapter 70), so only the
native file is written. compare_roundtrip.py compares it with the original, outside FreeCAD.

Licence: GPL-3.0-or-later.
"""
import collections
import os
import time

import FreeCAD
from importers import importIFC, exportIFC
from nativeifc import ifc_tools

model, out = os.environ["MODEL"], os.environ["OUT"]
os.makedirs(out, exist_ok=True)

import traceback
started = time.perf_counter()
legacy = FreeCAD.newDocument("legacy")
try:
    importIFC.insert(model, legacy.Name)
except Exception:
    traceback.print_exc()           # FreeCAD 1.1.4: AttributeError, settings.USE_BREP_DATA
imported = time.perf_counter() - started
kinds = collections.Counter(getattr(o, "IfcType", None) for o in legacy.Objects if hasattr(o, "IfcType"))
print(f"legacy import: {imported:.1f} s, {len(legacy.Objects)} document objects, "
      f"{sum(kinds.values())} with an IfcType")
for kind, n in kinds.most_common(8):
    print(f"  {kind:<24} {n}")
started = time.perf_counter()
if kinds:
    exportIFC.export([o for o in legacy.Objects if hasattr(o, "IfcType")], os.path.join(out, "legacy-export.ifc"))
    print(f"legacy export: {time.perf_counter() - started:.1f} s")

started = time.perf_counter()
native = FreeCAD.newDocument("native")
project = ifc_tools.create_document(native, model, shapemode=1, strategy=0, silent=True)
ifc_tools.create_children(project, recursive=True)
print(f"native open: {time.perf_counter() - started:.1f} s, {len(native.Objects)} document objects")
ifcfile = ifc_tools.get_ifcfile(project)
door = next(d for d in ifcfile.by_type("IfcDoor") if d.Name == "West core door Ground floor")
door_object = ifc_tools.get_object(door, native)
before = door.Tag
ifc_tools.set_attribute(ifcfile, door, "Tag", "A00-D008-FC")
print(f"native edit: {door.Name}: Tag {before} -> {door.Tag}, object {door_object.Label if door_object else None}")
ifc_tools.save_ifc(project, os.path.join(out, "native-save.ifc"))
print("native save: done")
