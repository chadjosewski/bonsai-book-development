"""Check every type in a library before it's published (Chapter 51.2).

For each type: is it declared in the library, does it have a description, a material, a 3D body,
a 2D plan symbol where it needs one, and the type's common property set?

    python check_library.py KMU-Library.ifc

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import ifcopenshell
import ifcopenshell.util.element as U

# Types drawn as a symbol in plan: a body cut by the plan isn't enough for these.
NEEDS_PLAN = ("IfcFurnitureType", "IfcSanitaryTerminalType", "IfcDoorType", "IfcWindowType")
# Types whose shape comes from a layer set or profile set (Bonsai builds the body per occurrence).
PARAMETRIC = ("IfcMaterialLayerSet", "IfcMaterialProfileSet")

library = ifcopenshell.open(sys.argv[1])
declared = {d.id() for rel in library.by_type("IfcRelDeclares") for d in rel.RelatedDefinitions}
problems = collections.Counter()
types = sorted(library.by_type("IfcTypeObject"), key=lambda t: (t.is_a(), t.Name or ""))
for t in types:
    material = U.get_material(t)
    shapes = {(m.MappedRepresentation.ContextOfItems.ContextType, m.MappedRepresentation.RepresentationIdentifier)
              for m in getattr(t, "RepresentationMaps", None) or []}
    parametric = material is not None and material.is_a() in PARAMETRIC
    found = []
    if t.id() not in declared:
        found.append("not declared")
    if not t.Description:
        found.append("no description")
    if material is None:
        found.append("no material")
    if not parametric and ("Model", "Body") not in shapes and "BBIM_Door" not in U.get_psets(t) \
            and "BBIM_Window" not in U.get_psets(t):
        found.append("no body")
    if t.is_a() in NEEDS_PLAN and not any(c == "Plan" for c, _ in shapes) \
            and "BBIM_Door" not in U.get_psets(t) and "BBIM_Window" not in U.get_psets(t):
        found.append("no plan symbol")
    common = "Pset_" + t.is_a()[3:].replace("Type", "") + "Common"           # Pset_WallCommon applies to types too
    if not any(name.startswith("Pset_") and name.endswith("Common") for name in U.get_psets(t)):
        found.append(f"no {common}")
    problems.update(found)
    print(f"{t.is_a():<26} {t.Name or '(no name)':<14} {'; '.join(found) or 'ok'}")
print(f"\n{len(types)} types; " + ", ".join(f"{n} {p}" for p, n in problems.most_common()) if problems else f"\n{len(types)} types, all ok")
