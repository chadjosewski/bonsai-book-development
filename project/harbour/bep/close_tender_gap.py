"""Chapter 98: close the architecture model's tender gap, on a copy, and check it again.

    python bep/close_tender_gap.py ARC-28-sustainability.ifc /tmp/ARC-tender.ifc

The tender stage's requirements (ids/RHQ-EIR-tender.ids) ask for U-values on the external walls
and windows, and acoustic ratings on the doors. This writes them, from where each value comes:

- walls: computed from the type's layers and their materials' conductivities, as Chapter 81 does,
  into Pset_WallCommon.ThermalTransmittance on every external wall;
- windows: the façade consultant's whole-window values, by type, below (illustrative: no window
  has been specified yet), into Pset_WindowCommon.ThermalTransmittance;
- doors: the acoustic ratings the brief's door schedule implies, by type, below (illustrative),
  into Pset_DoorCommon.AcousticRating.

It writes a copy, never the checkpoint: the values are a proposal until the design team agrees
them, and the register's check runs on the copy to show what's left.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.util.element as U

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_register  # noqa: E402

R_SURFACE_WALL = 0.13 + 0.04   # Rsi + Rse, horizontal heat flow, DIN EN ISO 6946
WINDOWS = {"W-135-200": 0.80, "W-135-240": 0.80, "W-135-120": 0.80,      # triple glazing, aluminium frame
           "W-ST-160-300": 1.10, "W-ST-160-280": 1.10}                   # slim steel frames in the 1928 openings
DOORS = {"D-360-315": "Rw 32 dB", "D-220-260": "Rw 32 dB", "D-129-230": "Rw 32 dB", "D-135-230": "Rw 27 dB", "D-100-210": "Rw 37 dB", "DP-100-210": "Rw 32 dB",
         "D-135-250": "Rw 40 dB"}

source, target = sys.argv[1:3]
model = ifcopenshell.open(source)


def status(element):
    return [s for p in U.get_psets(element).values() if isinstance(p, dict) for s in (p.get("Status") or [])]


def wall_u(element_type):
    layers = U.get_material(element_type).MaterialLayers
    r = sum(layer.LayerThickness / U.get_pset(layer.Material, "Pset_MaterialThermal", "ThermalConductivity")
            for layer in layers)
    return round(1 / (R_SURFACE_WALL + r), 2)


written = {"walls": 0, "windows": 0, "doors": 0}
for wall in model.by_type("IfcWall"):
    if U.get_pset(wall, "Pset_WallCommon", "IsExternal"):
        pset = U.get_pset(wall, "Pset_WallCommon")
        p = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=wall, name="Pset_WallCommon")
        ifcopenshell.api.pset.edit_pset(model, pset=p, properties={"ThermalTransmittance": wall_u(U.get_type(wall))})
        written["walls"] += 1
skipped = []
for window in model.by_type("IfcWindow"):
    name = U.get_type(window).Name
    if name not in WINDOWS:
        skipped.append((name, status(window)))
        continue
    pset = U.get_pset(window, "Pset_WindowCommon")
    p = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=window, name="Pset_WindowCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=p, properties={"ThermalTransmittance": WINDOWS[name]})
    written["windows"] += 1
for door in model.by_type("IfcDoor"):
    pset = U.get_pset(door, "Pset_DoorCommon")
    if "DEMOLISH" in (pset.get("Status") or []):
        continue
    p = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=door, name="Pset_DoorCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=p, properties={"AcousticRating": DOORS[U.get_type(door).Name]})
    written["doors"] += 1
model.write(target)
print("written:", written)
if skipped:
    print(f"no value for {len(skipped)} windows:", sorted({f"{n} {'/'.join(s) or 'no status'}" for n, s in skipped}))

row = {"Container": "RHQ-KMU-A-ZZ-M3-ARC-0001.ifc", "Originator": "KMU", "Stage": "Tender",
       "Requirements": "ids/RHQ-EIR-design.ids;ids/RHQ-EIR-tender.ids", "File": str(pathlib.Path(target).resolve())}
problems, results = check_register.check(row, "Tender")
for name, verdict, failures in results:
    print(f"    {verdict:<4} {name}" + (f" ({failures} failed)" if failures else ""))
