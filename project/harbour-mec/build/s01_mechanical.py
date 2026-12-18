"""MEC, step 1: Haustechnik Süd's mechanical model, design stage (BRIEF.md § 6 and § 7).

Ventilation for Building A: the offices' air handling unit on the roof, its supply and extract
risers in the west core, and on each office floor a supply and an extract main along the corridor
bay with branches to diffusers; supply ducts in the shops' ceilings; the car park's extract fans
and ducts; and an MVHR unit in each apartment. One planted problem (§ 11): the double shop's supply
duct runs through transfer beam B under level 1. Chapter 68 finds it.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import consult as C
import definitions as D

CHECKPOINT = "MEC-01-mechanical"
RISER = (14.4, 15.4)                     # in the west core, beside the lift shaft
CEILING_DROP = 0.25 + 0.30               # main centres: under the slab above, in the ceiling void


def build(model=None):
    model = C.new_model("Rheinhafen Quarter, Karlsruhe: mechanical (Haustechnik Süd)")
    t = {
        "main": C.element_type(model, "IfcDuctSegmentType", "SD-RECT-500x300", "RIGIDSEGMENT"),
        "branch": C.element_type(model, "IfcDuctSegmentType", "SD-RECT-300x200", "RIGIDSEGMENT"),
        "riser": C.element_type(model, "IfcDuctSegmentType", "SD-RECT-800x500", "RIGIDSEGMENT"),
        "diffuser": C.element_type(model, "IfcAirTerminalType", "AT-DIFF-600", "DIFFUSER"),
        "ahu": C.element_type(model, "IfcUnitaryEquipmentType", "AHU-01 12000 m³/h", "AIRHANDLER"),
        "mvhr": C.element_type(model, "IfcUnitaryEquipmentType", "MVHR-250", "AIRHANDLER"),
        "fan": C.element_type(model, "IfcFanType", "JF-CARPARK", "AXIAL"),
    }
    storeys = {s.name: s for s in D.STOREYS_A}
    roof = C.storey(model, "Roof")
    C.box(model, "IfcUnitaryEquipment", t["ahu"], roof, (12.0, 13.0, storeys["Roof"].elevation), (6.0, 2.4, 2.2), "AHU-01")
    for n, dx in enumerate((0.0, 1.0), start=1):
        C.segment(model, "IfcDuctSegment", t["riser"], roof, (RISER[0] + dx, RISER[1], 0.5),
                  (RISER[0] + dx, RISER[1], storeys["Roof"].elevation + 0.5), (0.8, 0.5),
                  ["Supply riser", "Extract riser"][n - 1])

    for level in ("Level 1", "Level 2", "Level 3"):
        container = C.storey(model, level)
        above = D.STOREYS_A[[s.name for s in D.STOREYS_A].index(level) + 1].elevation
        z = above - CEILING_DROP
        for name, y in (("supply", 8.0), ("extract", 8.8)):
            C.segment(model, "IfcDuctSegment", t["main"], container, (RISER[0], y, z), (46.0, y, z), (0.5, 0.3),
                      f"{level} {name} main")
        for i, x in enumerate(range(18, 46, 4), start=1):
            for side, y_end in (("south", 2.5), ("north", 13.5)):
                if side == "north" and 8 <= x <= 16:
                    continue                                 # the west core is there
                C.segment(model, "IfcDuctSegment", t["branch"], container, (x, 8.0, z), (x, y_end, z), (0.3, 0.2),
                          f"{level} supply branch {side} {i}")
                C.box(model, "IfcAirTerminal", t["diffuser"], container, (x, y_end, z - 0.25), (0.6, 0.6, 0.05),
                      f"{level} diffuser {side} {i}")

    ground = C.storey(model, "Ground floor")
    z_shop = storeys["Level 1"].elevation - 0.9                      # 3.6: just under the shops' ceilings
    for x in (4.0, 24.0, 44.0):
        # The planted clash: at x 24 the double shop's duct crosses transfer beam B (y 5.7-6.3, z 3.35-4.25).
        C.segment(model, "IfcDuctSegment", t["main"], ground, (x, 1.5, z_shop), (x, 10.5, z_shop), (0.6, 0.3),
                  f"Shop supply duct x {x:g}")

    b1 = C.storey(model, "B1")
    for n, x in enumerate((8.0, 40.0), start=1):
        C.box(model, "IfcFan", t["fan"], b1, (x, 20.0, -0.9), (1.2, 0.6, 0.5), f"Car park jet fan {n}")
    C.segment(model, "IfcDuctSegment", t["main"], b1, (2.0, 31.0, -0.6), (46.0, 31.0, -0.6), (0.5, 0.3),
              "Car park extract duct")

    for level in ("Level 4", "Level 5"):
        container = C.storey(model, level)
        z = storeys[level].elevation + 2.6
        for n, (x, y) in enumerate([(4, 12), (16, 3), (32, 3), (44, 12), (16, 14), (26, 14)], start=1):
            C.box(model, "IfcUnitaryEquipment", t["mvhr"], container, (x, y, z), (0.7, 0.6, 0.3), f"{level} MVHR {n}")
    return model
