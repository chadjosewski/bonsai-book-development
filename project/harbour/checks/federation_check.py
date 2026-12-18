"""Chapter 66: check each firm's incoming file against the architecture: schema, georeferencing and
storeys. Run from the example files' project/ folder: python harbour/checks/federation_check.py

Licence: GPL-3.0-or-later.
"""
import pathlib
import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P
import ifcopenshell.util.unit

TOLERANCE = 0.001   # metres

def storeys(model):
    """Each storey's height in metres, unrounded, keyed by its building and its name: two buildings
    can each have a Ground floor, but one building can't have two."""
    scale = ifcopenshell.util.unit.calculate_unit_scale(model)
    found = {}
    for s in model.by_type("IfcBuildingStorey"):
        key = (U.get_aggregate(s).Name, s.Name)
        if key in found:
            raise SystemExit(f"Two storeys called {s.Name!r} in {key[0]!r}: fix the model before comparing")
        found[key] = float(P.get_local_placement(s.ObjectPlacement)[2, 3]) * scale
    return found

def georef(model):
    """The map conversion, scale included, and the CRS's name, or None if there isn't one. Optional
    values IFC leaves out take their defaults (axis 1, 0; scale 1); two conversions stop the check."""
    conversions = model.by_type("IfcMapConversion")
    if len(conversions) > 1:
        raise SystemExit(f"{len(conversions)} map conversions: which one is the model's?")
    if not conversions:
        return None
    c = conversions[0]
    return (c.TargetCRS.Name, c.Eastings, c.Northings, c.OrthogonalHeight or 0.0,
            1.0 if c.XAxisAbscissa is None else c.XAxisAbscissa, 0.0 if c.XAxisOrdinate is None else c.XAxisOrdinate,
            1.0 if c.Scale is None else c.Scale)

# The issue being checked: one file per firm, as received. PLU-02 is the plumbing's corrected issue.
REFERENCE = "harbour/ARC-25-linked.ifc"
INCOMING = ["harbour-ele/ELE-01-electrical.ifc", "harbour-mec/MEC-01-mechanical.ifc",
            "harbour-plu/PLU-01-plumbing.ifc", "harbour-plu/PLU-02-plumbing.ifc",
            "harbour-site/SIT-01-survey.ifc", "harbour-str/STR-01-structure.ifc"]

missing = [p for p in [REFERENCE] + INCOMING if not pathlib.Path(p).is_file()]
if missing:
    raise SystemExit(f"Not found from {pathlib.Path().resolve()}: {', '.join(missing)}")
ours = ifcopenshell.open(REFERENCE)
ours_storeys, ours_georef = storeys(ours), georef(ours)
if ours_georef is None:
    raise SystemExit("Our own model has no georeferencing: nothing to compare against")
print(f"Against {REFERENCE}")
for path in map(pathlib.Path, INCOMING):
    theirs = ifcopenshell.open(path)
    problems = []
    if theirs.schema != ours.schema:
        problems.append(f"schema {theirs.schema}")
    g = georef(theirs)
    if g is None:
        problems.append("no georeferencing")
    elif g[0] != ours_georef[0] or any(abs(a - b) > 1e-6 for a, b in zip(g[1:], ours_georef[1:])):
        problems.append(f"georeferencing {g}")
    for key, z in storeys(theirs).items():
        if key not in ours_storeys:
            problems.append(f"storey {key[1]!r} in {key[0]!r} isn't ours")
        elif abs(z - ours_storeys[key]) > TOLERANCE:
            problems.append(f"{key[1]} at {z:+.4f}, ours at {ours_storeys[key]:+.4f}")
    print(f"{path.name:<24}{len(theirs.by_type('IfcElement')):>5} elements  "
          + ("ok" if not problems else "; ".join(problems[:3]) + (" …" if len(problems) > 3 else "")))
