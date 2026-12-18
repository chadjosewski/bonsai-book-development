"""Chapter 51.2: move the common property values that belong to a build-up from a project's occurrences to
the library's types.

    python type_psets.py ARC-28-sustainability.ifc KMU-Library.ifc KMU-Library-psets.ifc

For each library type, reads its class's common property set (Pset_WallCommon for a wall type, and so
on) on every occurrence of the type in the project. A value the same on every occurrence belongs to
the type: it's written to the type in a copy of the library. A value that differs stays where it is,
on the occurrences, and is listed, because that's a decision about the build-up the check can't make.

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.util.element as element

project_path, library_path, out_path = sys.argv[1:4]
project = ifcopenshell.open(project_path)
library = ifcopenshell.open(library_path)
SKIP = {"id", "Reference", "Status"}              # identity and phasing belong to each occurrence

moved, differ = 0, 0
for kind in sorted(library.by_type("IfcElementType"), key=lambda t: (t.is_a(), t.Name)):
    occurrence_class = kind.is_a()[:-4]                                   # IfcWallType -> IfcWall
    pset_name = f"Pset_{occurrence_class[3:]}Common"
    in_project = next((t for t in project.by_type(kind.is_a()) if t.Name == kind.Name), None)
    occurrences = element.get_types(in_project) if in_project else []
    if not occurrences:
        print(f"{kind.Name:<12} not used in the project")
        continue
    values = collections.defaultdict(set)
    for o in occurrences:
        for name, value in (element.get_pset(o, pset_name) or {}).items():
            if name not in SKIP:
                values[name].add(value)
    shared = {n: next(iter(v)) for n, v in values.items()
              if len(v) == 1 and all((element.get_pset(o, pset_name) or {}).get(n) is not None for o in occurrences)}
    varying = sorted(n for n in values if n not in shared)
    already = element.get_pset(kind, pset_name) or {}
    shared = {n: v for n, v in shared.items() if already.get(n) != v}       # the library type has some already
    if shared:
        pset = ifcopenshell.api.pset.add_pset(library, product=kind, name=pset_name)
        ifcopenshell.api.pset.edit_pset(library, pset=pset, properties=dict(shared))   # a copy: edit_pset changes it
        moved += len(shared)
    differ += len(varying)
    print(f"{kind.Name:<12} {len(occurrences):4d} placed  to the type: "
          f"{', '.join(f'{n} {v}' for n, v in sorted(shared.items())) or '-'}"
          + (f" (already: {', '.join(f'{n} {v}' for n, v in sorted(already.items()) if n != 'id')})"
             if len(already) > 1 else "")
          + (f"\n{'':<29}differs, left on the occurrences: {', '.join(varying)}" if varying else ""))
library.write(out_path)
print(f"{moved} values moved to types; {differ} left on occurrences because they differ")
