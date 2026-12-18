"""ELE, step 5: the electrical model coordinated with the construction issues of the other
disciplines (V2-PLAN phase 6), answering ELE-03's part of the construction clash run:

- The office light fittings are laid out again on the coordinated ceiling: two in each 4 m bay,
  1 m either side of the supply branches, in four rows clear of the ceiling panels, the diffusers
  and the corridor bay's mains (y 2.0, 6.4, 9.6 and 13.1). Their circuits are made again with them.
- Every other ceiling, wall and floor device that touches a duct, pipe, panel, stack or beam of
  MEC-05, PLU-05 or STR-02 moves to the nearest place in its room that is clear.
- The market hall's pendants hang 3 m below the roof, under the ducts; the lights under the gallery
  hang below its beams.
- The west core's cable ladder in the basement runs beside the plumbing risers, not through them.
- The office floors' corridor trays rise 60 mm, over the supply connector from the west core's
  riser; the PV inverter on the roof stands beside AHU-01, not inside it.
- The boards, consumer units and inverter carry the electrical contractor's handover data, as the
  mechanical equipment has since MEC-03: maker, model and article number on each type, serial
  number and bar code on each one installed. The services IDS (Chapter 98) passes with it.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
from shapely.geometry import Point, box

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.api.aggregate
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.util.element as U
import ifcopenshell.util.placement

import consult as C
import coordinate
import s04_construction as E

MAKERS = {   # type name: (manufacturer, model, article number), the electrical contractor's submittals
    "MSB": ("Schaltanlagen Neckar GmbH", "SN-HV 1600", "SNHV1600-4"),
    "DB-FLOOR": ("Schaltanlagen Neckar GmbH", "SN-UV 250", "SNUV250-48"),
    "CU-APT": ("Elektro Verteiler AG", "EV Wohnung 3x12", "EVW312"),
    "INV-12kW": ("Sonnenstrom Wandler GmbH", "SW 12 TL", "SW12TL-3P"),
}
CHECKPOINT = "ELE-04-coordinated"
PROJECT = HERE.parent.parent
ROWS = (2.0, 6.4, 9.6, 13.1)
DEVICES = ("IfcLightFixture", "IfcSensor", "IfcAlarm", "IfcOutlet", "IfcUnitaryControlElement")


def location(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3]


def build(model):
    spaces = E.rooms()
    lighting = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Lighting")
    panel_type = next(t for t in model.by_type("IfcLightFixtureType") if t.Name == "LED panel 600")

    # 1. The office fittings, laid out again.
    offices = [s for s in spaces if s[1] in ("Level 1", "Level 2", "Level 3")
               and s[3] in ("Office west", "Office east", "Meeting room")]
    for fitting in [f for f in model.by_type("IfcLightFixture") if U.get_type(f) == panel_type]:
        ifcopenshell.api.root.remove_product(model, product=fitting)
    for circuit in model.by_type("IfcDistributionCircuit"):
        members = [o for rel in circuit.IsGroupedBy for o in rel.RelatedObjects]
        if circuit.PredefinedType == "LIGHTING" and not any(o.is_a("IfcLightFixture") for o in members):
            for o in members:
                if o.is_a("IfcProtectiveDevice"):
                    ifcopenshell.api.root.remove_product(model, product=o)
            ifcopenshell.api.root.remove_product(model, product=circuit)
    boards = {}
    for board in model.by_type("IfcElectricDistributionBoard"):
        if " DB " in board.Name and board.Name.startswith("Level"):
            boards.setdefault(U.get_container(board).Name, []).append(board)
    breaker_type = next(t for t in model.by_type("IfcProtectiveDeviceType") if t.Name == "MCB-B10")
    groups = {}
    for building, level, number, name, outline, floor, height in offices:
        inner = outline.buffer(-0.35)
        container = U.get_container(boards[level][0])
        for branch in range(2, 48, 4):
            for x in (branch - 1.0, branch + 1.0):
                for y in ROWS:
                    if inner.contains(box(x - 0.3, y - 0.3, x + 0.3, y + 0.3)):
                        board = min(boards[level], key=lambda b: abs(location(b)[0] - x))
                        fitting = C.box(model, "IfcLightFixture", panel_type, container, (x, y, floor + height - 0.08),
                                        (0.6, 0.6, 0.05), f"{number} luminaire {x:.0f}/{y:.1f}")
                        groups.setdefault((board, name), []).append(fitting)
    for (board, name), fittings in sorted(groups.items(), key=lambda kv: (kv[0][0].Name, kv[0][1])):
        for i in range(0, len(fittings), 16):
            chunk = fittings[i:i + 16]
            circuit = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionCircuit")
            circuit.Name, circuit.PredefinedType = f"{board.Name} {name.lower()} lighting {i // 16 + 1}", "LIGHTING"
            ifcopenshell.api.aggregate.assign_object(model, products=[circuit], relating_object=lighting)
            breaker = C.box(model, "IfcProtectiveDevice", breaker_type, U.get_container(board),
                            tuple(location(board) + (0, 0, 1.0)), (0.02, 0.07, 0.09), f"{circuit.Name} B10")
            ifcopenshell.api.aggregate.assign_object(model, products=[breaker], relating_object=board)
            ifcopenshell.api.system.assign_system(model, products=chunk + [board, breaker], system=circuit)
            own = ifcopenshell.api.pset.add_pset(model, product=circuit, name="KMU_Circuit")
            ifcopenshell.api.pset.edit_pset(model, pset=own, properties={
                "Board": board.Name, "Breaker": "B10", "RatedCurrent": 10.0, "CableCrossSection": 1.5})

    # 2. The market hall's pendants and the lights under the gallery come down.
    for fitting in model.by_type("IfcLightFixture"):
        if fitting.Name.startswith("B-00.01 light"):
            shift(model, fitting, dz=-3.0 + 2.0)                      # was 2 m down: now 3 m
        elif fitting.Name.startswith("B-00.02 light"):
            shift(model, fitting, dz=-0.7)

    # 3. The west riser's ladder beside the plumbing risers.
    ladder = next(t for t in model.by_type("IfcCableCarrierSegmentType") if t.Name == "LAD-300")
    power = next(s for s in model.by_type("IfcDistributionSystem") if s.Name == "Power")
    for name, a, b in (("B1 cable ladder 3", (12.0, 17.2, -1.0), (10.2, 17.2, -1.0)),
                       ("B1 cable ladder 4", (10.2, 17.2, -1.0), (10.2, 11.6, -1.0)),
                       ("west core riser", (10.2, 11.6, -1.0), (10.2, 11.6, 14.3))):
        old = next(s for s in model.by_type("IfcCableCarrierSegment") if s.Name == name)
        container = U.get_container(old)
        ifcopenshell.api.root.remove_product(model, product=old)
        new = C.segment(model, "IfcCableCarrierSegment", ladder, container, a, b, (0.3, 0.06), name)
        ifcopenshell.api.system.assign_system(model, products=[new], system=power)

    # The corridor trays over the supply connector; the inverter out of the air-handling unit.
    for tray in [t for t in model.by_type("IfcCableCarrierSegment") if t.Name in ("Level 1 cable tray", "Level 2 cable tray",
                                                                                   "Level 3 cable tray")]:
        shift(model, tray, dz=0.06)
    inverter = next(e for e in model.by_type("IfcTransformer") if e.Name == "PV inverter")
    matrix = ifcopenshell.util.placement.get_local_placement(inverter.ObjectPlacement)
    matrix[1, 3] += 1.6
    ifcopenshell.api.geometry.edit_object_placement(model, product=inverter, matrix=matrix, is_si=True)

    # 4. Everything else that touches another discipline moves, within its room.
    obstacles = coordinate.Obstacles(
        coordinate.boxes(PROJECT / "harbour-mec/MEC-05-coordinated.ifc")
        + coordinate.boxes(PROJECT / "harbour-plu/PLU-05-coordinated.ifc")
        + coordinate.boxes(PROJECT / "harbour-str/STR-02-analysis.ifc", keep=lambda e: e.is_a() in ("IfcBeam", "IfcColumn")))
    mine = {g: (lo, hi) for g, _, lo, hi in coordinate.boxes(model, keep=lambda e: e.is_a() in DEVICES)}
    moved = stuck = 0
    for element in [e for cls in DEVICES for e in model.by_type(cls)]:
        lo, hi = mine.get(element.GlobalId, (None, None))
        if lo is None or not obstacles.hit(lo, hi):
            continue
        x, y = (lo[:2] + hi[:2]) / 2
        level = U.get_container(element).Name
        room = next((s[4] for s in spaces if s[1] == level and s[4].contains(Point(x, y))), None)
        step = obstacles.clear(lo, hi, inside=room.buffer(-0.05) if room is not None else None)
        if step is None:
            stuck += 1
            continue
        matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
        matrix[0, 3] += step[0]
        matrix[1, 3] += step[1]
        ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix, is_si=True)
        moved += 1
    print(f"    moved {moved} devices clear; {stuck} found no clear place in their rooms")

    # 5. The electrical contractor's handover data.
    for t in model.by_type("IfcTypeProduct"):
        if t.Name in MAKERS:
            maker, label, article = MAKERS[t.Name]
            pset = ifcopenshell.api.pset.add_pset(model, product=t, name="Pset_ManufacturerTypeInformation")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
                "Manufacturer": maker, "ModelLabel": label, "ArticleNumber": article})
    equipment = sorted((e for cls in ("IfcElectricDistributionBoard", "IfcTransformer") for e in model.by_type(cls)),
                       key=lambda e: e.Name)
    for n, element in enumerate(equipment, start=1):
        pset = ifcopenshell.api.pset.add_pset(model, product=element, name="Pset_ManufacturerOccurrence")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "SerialNumber": f"SN-2027-E{n:03d}", "BarCode": f"RHQ-E-{n:04d}", "AssemblyPlace": "FACTORY"})
    return model


def shift(model, element, dz):
    matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
    matrix[2, 3] += dz
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix, is_si=True)
