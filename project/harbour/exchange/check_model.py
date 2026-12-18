"""Check a firm's model against the exchange agreement (Chapter 70).

Run from the job folder (project/ in this repository), on a firm's test model and on every issue after:

    python harbour/exchange/check_model.py harbour-str/STR-01-structure.ifc harbour-plu/PLU-01-plumbing.ifc

Licence: GPL-3.0-or-later.
"""
import sys
from collections import Counter
import ifcopenshell
import ifcopenshell.util.placement as P
import ifcopenshell.util.unit as U

def report(path, project):
    m, ref = ifcopenshell.open(path), ifcopenshell.open(project)
    out = []
    if m.schema != ref.schema:
        out.append(f"schema {m.schema}, agreed {ref.schema}")
    unit = U.get_project_unit(m, "LENGTHUNIT")
    if (unit.Prefix, unit.Name) != (None, "METRE"):
        out.append(f"length unit {unit.Prefix or ''}{unit.Name}")
    conv = lambda f: [(c.Eastings, c.Northings, c.OrthogonalHeight) for c in f.by_type("IfcMapConversion")]
    if conv(m) != conv(ref):
        out.append(f"map conversion {conv(m) or 'missing'}")
    levels = {s.Name: round(float(P.get_local_placement(s.ObjectPlacement)[2, 3]), 3) for s in ref.by_type("IfcBuildingStorey")}
    for s in m.by_type("IfcBuildingStorey"):
        z = round(float(P.get_local_placement(s.ObjectPlacement)[2, 3]), 3)
        if levels.get(s.Name) != z:
            out.append(f"storey {s.Name} at {z}")
    proxies = len(m.by_type("IfcBuildingElementProxy"))
    if proxies:
        out.append(f"{proxies} proxies")
    types = Counter((t.is_a(), t.Name) for t in m.by_type("IfcTypeObject"))
    duplicated = {k: n for k, n in types.items() if n > 1}
    if duplicated:
        out.append(f"{sum(duplicated.values()) - len(duplicated)} duplicate types, e.g. {next(iter(duplicated))[1]}")
    shared = [r for r in m.by_type("IfcRelDefinesByProperties") if len(r.RelatedObjects) > 1]
    if shared:
        out.append(f"{len(shared)} property sets shared by several elements")
    untyped = [e for e in m.by_type("IfcElement")
               if not e.IsTypedBy and not e.IsDecomposedBy and not e.is_a("IfcOpeningElement")]
    if untyped:
        out.append(f"{len(untyped)} elements without a type")
    return out

if __name__ == "__main__":
    project = "harbour/ARC-01-setup.ifc"
    for path in sys.argv[1:]:
        problems = report(path, project)
        print(path.split("/")[-1] + ":", "; ".join(problems) if problems else "passes")
