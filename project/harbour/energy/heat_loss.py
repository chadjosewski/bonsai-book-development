"""Building A's transmission heat loss, by facing and element (Chapter 81).

    python heat_loss.py      # beside ARC-28-sustainability.ifc

Licence: GPL-3.0-or-later.
"""
from collections import defaultdict
import numpy as np
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U

R_SURFACES = {"wall": 0.13 + 0.04, "roof": 0.10 + 0.04, "floor": 0.17 + 0.17}
U_WINDOW, U_CURTAIN = 0.9, 1.0         # W/(m²K), whole window and curtain wall with frames (teaching values)
F_CAR_PARK = 0.8                       # the ventilated car park is nearly as cold as outside (teaching value)

model = ifcopenshell.open("ARC-28-sustainability.ifc")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
building = next(b for b in model.by_type("IfcBuilding") if b.Name == "Building A")


def u_value(surfaces, *type_names):
    types = [next(t for t in model.by_type("IfcTypeProduct") if t.Name == n) for n in type_names]
    return 1 / (R_SURFACES[surfaces] + sum(
        l.LayerThickness / U.get_pset(l.Material, "Pset_MaterialThermal", "ThermalConductivity")
        for t in types for l in U.get_material(t).MaterialLayers))


def box(element):
    """The element's extent; for a curtain wall, its plates' and members'."""
    parts = [element] if element.Representation else [p for p in U.get_decomposition(element) if p.Representation]
    verts = np.vstack([np.array(ifcopenshell.geom.create_shape(settings, p).geometry.verts).reshape(-1, 3)
                       for p in parts])
    return verts.min(axis=0), verts.max(axis=0)


def in_building_a(element):
    storey = U.get_container(element) or U.get_container(U.get_aggregate(element))
    return storey is not None and U.get_aggregate(storey) == building


def of_type(ifc_class, name):
    return [e for e in model.by_type(ifc_class) if in_building_a(e) and U.get_type(e) and U.get_type(e).Name == name]


walls = [w for w in of_type("IfcWall", "EW-385") if not w.Name.startswith(("Parapet", "East core housing"))]
boxes = {w: box(w) for w in walls}
centre = (np.min([lo for lo, hi in boxes.values()], axis=0) + np.max([hi for lo, hi in boxes.values()], axis=0)) / 2


def facing(lo, hi):
    middle = (lo + hi) / 2
    if hi[0] - lo[0] < hi[1] - lo[1]:                          # runs north-south
        return "E" if middle[0] > centre[0] else "W"
    return "N" if middle[1] > centre[1] else "S"


areas = defaultdict(lambda: defaultdict(float))
for wall, (lo, hi) in boxes.items():
    areas[facing(lo, hi)]["wall"] += U.get_pset(wall, "Qto_WallBaseQuantities", "NetSideArea")
glazed_doors = [d for d in model.by_type("IfcDoor") if U.get_pset(d, "Pset_DoorCommon", "GlazingAreaFraction")]
for window in [*model.by_type("IfcWindow"), *glazed_doors]:   # a balcony door loses heat like a window
    if in_building_a(window):
        host = window.FillsVoids[0].RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement
        areas[facing(*boxes[host])]["window"] += window.OverallWidth * window.OverallHeight
for curtain in model.by_type("IfcCurtainWall"):
    side = facing(*box(curtain))
    for plate in (p for p in U.get_decomposition(curtain) if p.is_a("IfcPlate")):
        areas[side]["curtain"] += U.get_pset(plate, "Qto_PlateBaseQuantities", "NetArea")

u_wall, h_total = u_value("wall", "EW-385"), 0.0
for side in "NESW":
    a = areas[side]
    glazed = (a["window"] + a["curtain"]) / (a["wall"] + a["window"] + a["curtain"])
    h = a["wall"] * u_wall + a["window"] * U_WINDOW + a["curtain"] * U_CURTAIN
    h_total += h
    print(f"{side}  wall {a['wall']:4.0f} m², windows {a['window']:3.0f}, curtain wall {a['curtain']:3.0f}, "
          f"{glazed:.0%} glazed, H {h:4.0f} W/K")

for label, slabs, u, factor in [
        ("Roof", of_type("IfcSlab", "RS-280"), u_value("roof", "RS-280", "RC-250"), 1.0),
        ("Car park", [s for s in of_type("IfcSlab", "SL-250") if s.Name == "Ground floor slab"],
         u_value("floor", "SL-250"), F_CAR_PARK)]:
    area = sum(U.get_pset(s, "Qto_SlabBaseQuantities", "NetArea") for s in slabs)
    h_total += area * u * factor
    print(f"{label}  {area:4.0f} m², U {u:.2f}, H {area * u * factor:4.0f} W/K")
print(f"H_T = {h_total:,.0f} W/K")
