"""ELE, step 3: the electrical model as Chapter 77 develops it (BRIEF.md § 6).

- The distribution boards from Chapter 67's patch get their types: the main switchboard and the
  floor boards.
- The light fittings are on lighting circuits: one per board and side of the floor, each an
  IfcDistributionCircuit in the lighting system, with its board, its circuit breaker and its data.
- The roof carries a photovoltaic array: thirty 400 W panels facing south at 15°, and an inverter,
  in a system of their own.

The ratings and outputs are teaching figures, not the engineer's design.

Licence: GPL-3.0-or-later.
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.type
import ifcopenshell.util.element
import ifcopenshell.util.placement

import consult as C
import definitions as D
import kit

CHECKPOINT = "ELE-02-circuits"
PANEL = (1.13, 1.72, 0.04)      # width, length up the slope, thickness
TILT = 15.0


def system(model, ifc_class, name, predefined_type):
    s = ifcopenshell.api.system.add_system(model, ifc_class=ifc_class)
    s.Name, s.PredefinedType = name, predefined_type
    return s


def location(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3]


def boards(model):
    floor = C.element_type(model, "IfcElectricDistributionBoardType", "DB-FLOOR", "DISTRIBUTIONBOARD")
    main = C.element_type(model, "IfcElectricDistributionBoardType", "MSB", "SWITCHBOARD")
    for board in model.by_type("IfcElectricDistributionBoard"):
        is_main = board.Name.startswith("MSB")
        ifcopenshell.api.type.assign_type(model, related_objects=[board], relating_type=main if is_main else floor)
        pset = ifcopenshell.api.pset.add_pset(model, product=board, name="Pset_ElectricDistributionBoardOccurrence")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsMain": is_main})


def lighting(model):
    lighting_system = system(model, "IfcDistributionSystem", "Lighting", "LIGHTING")
    breaker_type = C.element_type(model, "IfcProtectiveDeviceType", "MCB-B10", "CIRCUITBREAKER")
    by_board = {}
    for fitting in model.by_type("IfcLightFixture"):
        level = fitting.Name.split(" luminaire")[0]
        x, y, _ = location(fitting)
        core = "west" if x < 26 else "east"
        side = "S" if y < 8 else "N"
        by_board.setdefault((level, core, side), []).append(fitting)
    for (level, core, side), fittings in sorted(by_board.items()):
        board = next(b for b in model.by_type("IfcElectricDistributionBoard") if b.Name == f"{level} DB {core}")
        code = f"{level.replace('Level ', 'L')}-{core[0].upper()}-{side}"
        circuit = system(model, "IfcDistributionCircuit", f"Lighting {code}", "LIGHTING")
        ifcopenshell.api.aggregate.assign_object(model, products=[circuit], relating_object=lighting_system)
        ifcopenshell.api.system.assign_system(model, products=fittings + [board], system=circuit)
        pset = ifcopenshell.api.pset.add_pset(model, product=circuit, name="Pset_DistributionSystemTypeElectrical")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "ElectricalSystemType": "TN_S", "NumberOfLiveConductors": 2, "MaximumAllowedVoltageDrop": 0.03})
        own = ifcopenshell.api.pset.add_pset(model, product=circuit, name="KMU_Circuit")
        ifcopenshell.api.pset.edit_pset(model, pset=own, properties={
            "Board": board.Name, "Breaker": "B10", "RatedCurrent": 10.0, "CableCrossSection": 1.5})
        breaker = C.box(model, "IfcProtectiveDevice", breaker_type, ifcopenshell.util.element.get_container(board),
                        tuple(location(board) + (0, 0, 1.0)), (0.02, 0.07, 0.09), f"{code} B10")
        ifcopenshell.api.aggregate.assign_object(model, products=[breaker], relating_object=board)
        ifcopenshell.api.system.assign_system(model, products=[breaker], system=circuit)
    for fitting_type in model.by_type("IfcLightFixtureType"):
        pset = ifcopenshell.api.pset.add_pset(model, product=fitting_type, name="Pset_LightFixtureTypeCommon")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"NumberOfSources": 1, "TotalWattage": 32.0})


def photovoltaics(model):
    roof = C.storey(model, "Roof")
    z = next(s.elevation for s in D.STOREYS_A if s.name == "Roof") + 0.30      # on its frame, above the green roof
    panel_type = C.element_type(model, "IfcSolarDeviceType", "PV-400", "SOLARPANEL")
    pset = ifcopenshell.api.pset.add_pset(model, product=panel_type, name="Pset_SolarDeviceTypeCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"CellEfficiency": 0.21})
    own = ifcopenshell.api.pset.add_pset(model, product=panel_type, name="KMU_PV")
    ifcopenshell.api.pset.edit_pset(model, pset=own, properties={"PeakPower": 400.0})
    pv = system(model, "IfcDistributionSystem", "Photovoltaics", "ELECTRICAL")
    panels = []
    tilt = math.radians(TILT)
    for row in range(3):
        y = 1.5 + row * 2.6                                   # rows far enough apart not to shade each other
        for col in range(10):
            x = 18.6 + col * 1.2
            panel = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSolarDevice", name=f"PV panel {row + 1}.{col + 1}",
                                                        predefined_type="SOLARPANEL")
            ifcopenshell.api.spatial.assign_container(model, products=[panel], relating_structure=roof)
            matrix = np.eye(4)
            matrix[:3, :3] = [[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]]
            matrix[:3, 3] = (x, y, z)
            ifcopenshell.api.geometry.edit_object_placement(model, product=panel, matrix=matrix, is_si=True)
            w, l, t = PANEL
            ifcopenshell.api.geometry.assign_representation(model, product=panel, representation=kit.extrusion(
                model, [(-w / 2, 0), (w / 2, 0), (w / 2, l), (-w / 2, l)], t))
            ifcopenshell.api.type.assign_type(model, related_objects=[panel], relating_type=panel_type)
            panels.append(panel)
    inverter_type = C.element_type(model, "IfcTransformerType", "INV-12kW", "INVERTER")
    inverter = C.box(model, "IfcTransformer", inverter_type, roof, (11.0, 13.0, z - 0.30), (0.5, 0.3, 0.7), "PV inverter")
    ifcopenshell.api.system.assign_system(model, products=panels + [inverter], system=pv)


def build(model):
    boards(model)
    lighting(model)
    photovoltaics(model)
    return model

