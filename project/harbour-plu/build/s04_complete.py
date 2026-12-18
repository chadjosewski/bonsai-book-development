"""PLU, step 4: Haustechnik Süd's plumbing model, complete (BRIEF.md § 6; V2-PLAN phase 6).

What the first three issues left out, set out from the architects' rooms and furniture in ARC-31:

- Every apartment's bathroom (wall-hung WC, basin, shower tray) and kitchen sink, each with its
  discharge units. The bathrooms and kitchens on levels 4 and 5 stand one above the other, so each
  gets a soil stack (kitchens a smaller waste stack) down through the offices and shops below, in a
  boxed shaft there, to a collector under the basement's soffit that falls to the sewer connection
  in the south wall; cold and hot water risers beside each bathroom stack, from mains along the
  basement walkway, with branches across to the kitchen.
- The water room: the incoming main and its meter, the sprinkler valve set; the hot water cylinder,
  heated from the district heating substation, beside it.
- The shops' sprinklers, the brief's other sprinkler zone, on a 3.6 m grid under their ceilings.
- Rainwater: outlets on Building A's green roof and Building B's roof, internal downpipes in A and
  external ones on B, and pipes in the ground to the attenuation tank under the yard.

Discharge units and sizes are teaching figures, not the engineer's design.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
from shapely.geometry import Point, Polygon

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.classification
import ifcopenshell.api.pset
import ifcopenshell.api.system
import ifcopenshell.util.element as U
import ifcopenshell.util.placement

import consult as C
import definitions as D
import s03_systems as S

CHECKPOINT = "PLU-04-complete"
ARC = HERE.parent.parent / "harbour" / "ARC-31-basement-and-hall.ifc"
STOREYS = {s.name: s for s in D.STOREYS_A}
B1_SOFFIT = STOREYS["Ground floor"].elevation - D.PODIUM_SLAB
COLLECTOR_Z = B1_SOFFIT - 0.45                      # at its high end
SEWER = (24.0, 0.45)                                # where the collector leaves through the south wall
DU = {"TOILETPAN": 2.0, "WASHHANDBASIN": 0.5, "SHOWER": 0.6, "SINK": 0.8}

TYPES = {  # name: (class, predefined, Uniclass code, title)
    "WC-WALLHUNG": ("IfcSanitaryTerminalType", "TOILETPAN", "Pr_40_20_93_94", "WC pans"),
    "WB-500": ("IfcSanitaryTerminalType", "WASHHANDBASIN", "Pr_40_20_96_96", "Wall-hung washbasins"),
    "SH-900": ("IfcSanitaryTerminalType", "SHOWER", "Pr_40_20_06_84", "Shower trays"),
    "KS-1000": ("IfcSanitaryTerminalType", "SINK", "Pr_40_20_96_45", "Kitchen sinks"),
    "CW-DN50": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_78", "Stainless steel pipes"),
    "HW-DN40": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_78", "Stainless steel pipes"),
    "CW-DN32": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_78", "Stainless steel pipes"),
    "HW-DN25": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_78", "Stainless steel pipes"),
    "SV-DN100": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_03_10", "Cast iron above-ground discharge and ventilation pipes"),
    "SV-DN100-BRANCH": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_03_66", "Polypropylene (PP) above-ground wastewater pipes and fittings"),
    "WV-DN50-BRANCH": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_03_66", "Polypropylene (PP) above-ground wastewater pipes and fittings"),
    "WV-DN70": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_03_10", "Cast iron above-ground discharge and ventilation pipes"),
    "SV-DN150": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_03_12", "Cast iron above-ground drainage pipes and fittings"),
    "RW-DN100": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_03_88", "Unplasticized polyvinyl chloride (PVC-U) rainwater pipes and fittings"),
    "RW-OUTLET": ("IfcWasteTerminalType", "ROOFDRAIN", "Pr_65_50_35_37", "Gravity rainwater outlets"),
    "SPR-DN100": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_82", "Steel pipes"),
    "SPR-DN32": ("IfcPipeSegmentType", "RIGIDSEGMENT", "Pr_65_52_63_82", "Steel pipes"),
    "SPR-HEAD-K80": ("IfcFireSuppressionTerminalType", "SPRINKLER", "Pr_70_55_97_84", "Sprinkler heads"),
    "SPR-VALVESET": ("IfcValveType", "ISOLATING", "Pr_65_54_30_96", "Fire suppression control valve sets"),
    "WM-DN50": ("IfcFlowMeterType", "WATERMETER", "Pr_80_51_51_97", "Water meters"),
    "HW-CYL-1000": ("IfcTankType", "STORAGE", "Pr_60_50_20_42", "Indirectly heated unvented hot water storage cylinders"),
    "ATT-120": ("IfcTankType", "STORAGE", "Pr_60_50_96_31", "Geocellular modular plastics storage units"),
}


def rooms():
    arc = ifcopenshell.open(str(ARC))
    out = []
    for space in arc.by_type("IfcSpace"):
        if space.PredefinedType == "PARKING":
            continue
        storey = U.get_aggregate(space)
        item = space.Representation.Representations[0].Items[0]
        outline = Polygon([tuple(p[:2]) for p in item.SweptArea.OuterCurve.Points.CoordList])
        z = ifcopenshell.util.placement.get_local_placement(space.ObjectPlacement)[2, 3]
        out.append((U.get_aggregate(storey).Name, storey.Name, space.Name, space.LongName, outline, z, item.Depth))
    kitchens = {f.Name.split()[0]: ifcopenshell.util.placement.get_local_placement(f.ObjectPlacement)
                for f in arc.by_type("IfcFurniture") if " kitchen run " in f.Name}
    return out, kitchens


def build(model):
    types = {t.Name: t for t in model.by_type("IfcTypeProduct")}
    for name, (ifc_class, predefined, _, _) in TYPES.items():
        if name not in types:
            types[name] = C.element_type(model, ifc_class, name, predefined)
    systems = {s.Name: s for s in model.by_type("IfcDistributionSystem")}
    for name, predefined in (("Rainwater", "RAINWATER"), ("Shop sprinklers", "FIREPROTECTION"),
                             ("Water supply", "WATERSUPPLY")):
        systems[name] = S.system(model, name, predefined)

    def assign(elements, name):
        ifcopenshell.api.system.assign_system(model, products=list(elements), system=systems[name])

    def du(terminal):
        kind = U.get_type(terminal).PredefinedType
        pset = ifcopenshell.api.pset.add_pset(model, product=terminal, name="KMU_Drainage")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"DischargeUnits": DU[kind]})

    def storey(name, building="Building A"):
        b = next(x for x in model.by_type("IfcBuilding") if x.Name == building)
        return next(s for rel in b.IsDecomposedBy for s in rel.RelatedObjects if s.Name == name)

    spaces, kitchens = rooms()
    b1 = storey("B1")
    top = STOREYS["Level 5"].elevation + 1.0

    # 1. Apartments: fittings, and stacks and risers down to the basement.
    stacks, cold, hot, soil = [], [], [], []
    bathrooms = {}
    for building, level, number, name, outline, floor, height in spaces:
        if level not in ("Level 4", "Level 5") or name != "Bathroom":
            continue
        apartment = number[:3] + "0" + number[3]
        container = storey(level)
        x0, y0, x1, y1 = outline.bounds
        fittings = [
            C.box(model, "IfcSanitaryTerminal", types["WC-WALLHUNG"], container, (x0 + 0.8, y1 - 0.33, floor + 0.4),
                  (0.36, 0.55, 0.4), f"{apartment} WC"),
            C.box(model, "IfcSanitaryTerminal", types["WB-500"], container, (x0 + 1.6, y1 - 0.25, floor + 0.8),
                  (0.5, 0.4, 0.15), f"{apartment} basin"),
            C.box(model, "IfcSanitaryTerminal", types["SH-900"], container, (x1 - 0.5, y0 + 0.5, floor),
                  (0.9, 0.9, 0.05), f"{apartment} shower"),
        ]
        for f in fittings:
            du(f)
        soil += fittings
        bathrooms.setdefault(apartment[3:], (x0 + 0.25, y1 - 0.25))      # in the corner, behind the WC
        kitchen = kitchens[apartment]
        kx, ky = kitchen[:2, 3]
        sink = C.box(model, "IfcSanitaryTerminal", types["KS-1000"], storey(level), (kx, ky, floor + 0.85),
                     (0.8, 0.5, 0.05), f"{apartment} kitchen sink")
        du(sink)
        soil.append(sink)
        sx, sy = bathrooms[apartment[3:]]
        for label, (dx, kind) in (("cold", (0.0, "CW-DN32")), ("hot", (0.06, "HW-DN25"))):
            branch = C.segment(model, "IfcPipeSegment", types[kind], container, (sx + 0.25 + dx, sy, floor + 0.3),
                               (kx, sy, floor + 0.3), (0.04,) if label == "cold" else (0.032,), f"{apartment} kitchen {label} branch")
            (cold if label == "cold" else hot).append(branch)
        bathrooms.setdefault("kitchen" + apartment[3:], (kx, ky))

    # The stacks: one per bathroom position and one per kitchen, from level 5 to under the basement soffit.
    for key, (x, y) in sorted(bathrooms.items()):
        kitchen = key.startswith("kitchen")
        stack = C.segment(model, "IfcPipeSegment", types["WV-DN70" if kitchen else "SV-DN100"], b1,
                          (x, y, top), (x, y, COLLECTOR_Z), (0.075,) if kitchen else (0.11,),
                          f"Apartment {'kitchen waste' if kitchen else 'soil'} stack {key[-2:]}")
        stacks.append(stack)
        if not kitchen:
            for label, dx, kind, size in (("cold", 0.25, "CW-DN32", (0.04,)), ("hot", 0.31, "HW-DN25", (0.032,))):
                riser = C.segment(model, "IfcPipeSegment", types[kind], b1, (x + dx, y, COLLECTOR_Z + 0.2),
                                  (x + dx, y, STOREYS["Level 5"].elevation + 1.0), size, f"Apartment {label} riser {key[-2:]}")
                (cold if label == "cold" else hot).append(riser)
                feed = C.segment(model, "IfcPipeSegment", types[kind], b1, (x + dx, y, COLLECTOR_Z + 0.2),
                                 (x + dx, 9.6 if label == "cold" else 9.8, COLLECTOR_Z + 0.2), size,
                                 f"Apartment {label} feed {key[-2:]}")
                (cold if label == "cold" else hot).append(feed)
        # to the collector along the walkway, falling at 1:50
        drop = C.segment(model, "IfcPipeSegment", types["SV-DN150"], b1, (x, y, COLLECTOR_Z),
                         (x, 9.0, COLLECTOR_Z - S.FALL * abs(9.0 - y)), (0.16,), f"Stack {key[-2:]}{' kitchen' if kitchen else ''} connection")
        soil += [stack, drop]
    # The collector: from each end of the walkway down to the sewer leg at x 24.
    for x_end in (1.5, 46.5):
        fall = S.FALL * abs(x_end - SEWER[0])
        soil.append(C.segment(model, "IfcPipeSegment", types["SV-DN150"], b1, (x_end, 9.0, COLLECTOR_Z - 0.2),
                              (SEWER[0], 9.0, COLLECTOR_Z - 0.2 - fall), (0.16,), f"Basement collector {'west' if x_end < 24 else 'east'}"))
    low = COLLECTOR_Z - 0.2 - S.FALL * 22.5
    soil.append(C.segment(model, "IfcPipeSegment", types["SV-DN150"], b1, (SEWER[0], 9.0, low),
                          (SEWER[0], SEWER[1], low - S.FALL * (9.0 - SEWER[1])), (0.16,), "Sewer connection"))
    # Mains along the walkway, from the water room.
    for label, y, kind, size in (("cold", 9.6, "CW-DN50", (0.06,)), ("hot", 9.8, "HW-DN40", (0.05,))):
        main = C.segment(model, "IfcPipeSegment", types[kind], b1, (1.0, y, COLLECTOR_Z + 0.2), (47.0, y, COLLECTOR_Z + 0.2),
                         size, f"Basement {label} water main")
        drop = C.segment(model, "IfcPipeSegment", types[kind], b1, (36.0, y, COLLECTOR_Z + 0.2), (36.0, 3.0, COLLECTOR_Z + 0.2),
                         size, f"Water room {label} connection")
        (cold if label == "cold" else hot).extend([main, drop])
    assign(soil, "Soil and waste")
    assign(cold, "Domestic cold water")
    assign(hot, "Domestic hot water")

    # 2. The water room and the hot water cylinder.
    room = [
        C.box(model, "IfcFlowMeter", types["WM-DN50"], b1, (33.0, 0.8, B1_SOFFIT - 1.6), (0.4, 0.25, 0.3), "Water meter"),
        C.box(model, "IfcValve", types["SPR-VALVESET"], b1, (37.5, 1.0, -3.4), (1.2, 0.6, 1.8), "Sprinkler valve set"),
    ]
    incoming = C.segment(model, "IfcPipeSegment", types["CW-DN50"], b1, (33.0, -1.0, B1_SOFFIT - 1.45),
                         (33.0, 3.0, B1_SOFFIT - 1.45), (0.06,), "Incoming water main")
    assign([room[0], incoming], "Water supply")
    assign([room[1]], "Car park sprinklers")
    cylinder = C.box(model, "IfcTank", types["HW-CYL-1000"], b1, (46.0, 4.5, -3.4), (1.0, 1.0, 2.1), "Hot water cylinder")
    assign([cylinder], "Domestic hot water")

    # 3. The shops' sprinklers.
    shop_parts = []
    ground = storey("Ground floor")
    for building, level, number, name, outline, floor, height in spaces:
        if level != "Ground floor" or name not in ("West shop", "Double shop", "East shop"):
            continue
        z = floor + 3.4
        inner = outline.buffer(-0.9)
        x0, y0, x1, y1 = inner.bounds
        ys = np.arange(y0 + 0.9, y1, 3.6)
        if not len(ys):
            continue
        main_x = (x0 + x1) / 2
        shop_parts.append(C.segment(model, "IfcPipeSegment", types["SPR-DN100"], ground, (main_x, y0, z + 0.25),
                                    (main_x, y1, z + 0.25), (0.114,), f"{name} sprinkler main"))
        for gy in ys:
            xs = [gx for gx in np.arange(x0 + 0.9, x1, 3.6) if inner.contains(Point(gx, gy))]
            if not xs:
                continue
            shop_parts.append(C.segment(model, "IfcPipeSegment", types["SPR-DN32"], ground, (min(xs), gy, z + 0.25),
                                        (max(xs) + 0.01, gy, z + 0.25), (0.042,), f"{name} sprinkler branch {gy:.1f}"))
            for gx in xs:
                shop_parts.append(C.box(model, "IfcFireSuppressionTerminal", types["SPR-HEAD-K80"], ground, (gx, gy, z),
                                        (0.05, 0.05, 0.1), f"{name} sprinkler head {gx:.1f} {gy:.1f}"))
    shop_parts.append(C.segment(model, "IfcPipeSegment", types["SPR-DN100"], b1, (37.5, 1.0, -1.6), (37.5, 1.0, 3.65),
                                (0.114,), "Shop sprinkler riser"))
    assign(shop_parts, "Shop sprinklers")

    # 4. Rainwater: outlets, downpipes, and pipes in the ground to the attenuation tank.
    rain = []
    roof = storey("Roof")
    tank = C.box(model, "IfcTank", types["ATT-120"], b1, (18.0, 37.0, -2.9), (12.0, 5.0, 1.5), "Attenuation tank")
    rain.append(tank)
    for i, (x, y) in enumerate(((4.0, 4.0), (44.0, 4.0), (4.0, 12.8), (44.0, 12.8)), start=1):
        outlet = C.box(model, "IfcWasteTerminal", types["RW-OUTLET"], roof, (x, y, STOREYS["Roof"].elevation + 0.05),
                       (0.3, 0.3, 0.1), f"Roof outlet {i}")
        downpipe = C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (x, y, STOREYS["Roof"].elevation),
                             (x, y, COLLECTOR_Z + 0.1), (0.11,), f"Downpipe {i}")
        across = C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (x, y, COLLECTOR_Z + 0.1),
                           (x, 31.5, COLLECTOR_Z + 0.1 - S.FALL * (31.5 - y)), (0.11,), f"Rainwater pipe {i}")
        rain += [outlet, downpipe, across]
    rain.append(C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (4.0, 31.5, -2.0), (44.0, 31.5, -2.0),
                          (0.16,), "Rainwater collector"))
    rain.append(C.segment(model, "IfcPipeSegment", types["RW-DN100"], b1, (18.0, 31.5, -2.0), (18.0, 34.5, -2.06),
                          (0.16,), "Rainwater to the tank"))
    x0, y0 = D.ORIGIN_B
    hall = storey("Market hall", "Building B")
    for i, (x, y) in enumerate(((x0 + 0.3, y0 - 0.15), (x0 + D.FOOTPRINT_B[0] - 0.3, y0 - 0.15),
                                (x0 + 0.3, y0 + D.FOOTPRINT_B[1] + 0.15), (x0 + D.FOOTPRINT_B[0] - 0.3, y0 + D.FOOTPRINT_B[1] + 0.15)),
                               start=5):
        downpipe = C.segment(model, "IfcPipeSegment", types["RW-DN100"], hall, (x, y, D.EAVES_B), (x, y, -0.6), (0.11,),
                             f"Building B downpipe {i - 4}")
        rain.append(downpipe)
    rain.append(C.segment(model, "IfcPipeSegment", types["RW-DN100"], hall, (x0 + 0.3, y0 + D.FOOTPRINT_B[1] + 0.15, -0.6),
                          (24.0, 37.0, -1.4), (0.16,), "Building B rainwater to the tank"))
    assign(rain, "Rainwater")

    classify(model)
    return model


def classify(model):
    import s13_classification
    uniclass = ifcopenshell.api.classification.add_classification(model, classification="Uniclass")
    for attribute, value in zip(("Source", "Edition", "EditionDate", "Name", "Description", "Location",
                                 "ReferenceTokens"), s13_classification.UNICLASS):
        setattr(uniclass, attribute, value)
    for element_type in model.by_type("IfcTypeProduct"):
        if element_type.Name in TYPES:
            _, _, code, title = TYPES[element_type.Name]
            ifcopenshell.api.classification.add_reference(model, products=[element_type], identification=code, name=title,
                                                          classification=uniclass)
