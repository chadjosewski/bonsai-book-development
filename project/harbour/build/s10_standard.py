"""ARC, step 10: the office standard's numbering (BRIEF.md § 9; standard/KMU-office-standard.md).

Every door and window gets a mark in its Tag, built from its building, its storey and a running
number per storey, counted from the south-west corner along the façade and then inwards: A00-D001
is Building A's ground floor's first door, B01-W004 the warehouse gallery's fourth window. The
warehouse's demolished loading doors and windows keep no mark, because they won't be built. Chapter 50 numbers them
with a short script in Blender's Python console. The project's Description records the release of
the standard it follows, as section 6 of the standard asks.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.util.element
import ifcopenshell.util.placement

CHECKPOINT = "ARC-10-numbered"

STOREY_CODES = {"B1": "U1", "Ground floor": "00", "Level 1": "01", "Level 2": "02", "Level 3": "03",
                "Level 4": "04", "Level 5": "05", "Roof": "RF", "Market hall": "00", "Gallery": "01"}
BUILDING_CODES = {"Building A": "A", "Building B": "B"}


def mark(element):
    storey = ifcopenshell.util.element.get_container(element)
    building = ifcopenshell.util.element.get_aggregate(storey)
    return BUILDING_CODES[building.Name] + STOREY_CODES[storey.Name]


def status(element):
    for name, pset in ifcopenshell.util.element.get_psets(element).items():
        if name.endswith("Common") and pset.get("Status"):
            return pset["Status"][0] if isinstance(pset["Status"], (list, tuple)) else pset["Status"]


def numbered(model):
    """(element, tag) for every door and window that will be built, in the standard's order."""
    out = []
    for ifc_class, letter in (("IfcDoor", "D"), ("IfcWindow", "W")):
        groups = {}
        for e in model.by_type(ifc_class):
            if status(e) == "DEMOLISH":
                continue
            m = ifcopenshell.util.placement.get_local_placement(e.ObjectPlacement)
            groups.setdefault(mark(e), []).append((round(m[1, 3], 2), round(m[0, 3], 2), e))
        for prefix, items in sorted(groups.items()):
            for n, (_, _, e) in enumerate(sorted(items, key=lambda t: (t[0], t[1], t[2].Name)), start=1):
                out.append((e, f"{prefix}-{letter}{n:03d}"))
    return out


def build(model):
    # The standard (section 6): a project records the release of the standard it started from.
    model.by_type("IfcProject")[0].Description = "KMU office standard v1.0"
    for element, tag in numbered(model):
        element.Tag = tag
    return model
