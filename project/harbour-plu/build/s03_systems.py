"""PLU, step 3: the plumbing model as Chapter 76 develops it (BRIEF.md § 6).

- The sprinkler installation is raised 125 mm, so its lowest points, the heads, clear the car
  park's 2.50 m (the BCF topic of Chapter 69).
- Every element is in a system: cold water, hot water, soil and waste, sprinklers.
- Each WC and basin drains to its core's soil stack through a branch that falls at 1:50, joined
  port to port with its flow direction, and carries its discharge units.
- The sprinkler heads carry their K-factor, for the coverage and flow checks.

The discharge units and K-factor are teaching figures, not the engineer's design.

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.system
import ifcopenshell.util.element
import ifcopenshell.util.placement

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import consult as C

CHECKPOINT = "PLU-03-systems"
RAISE = 0.125
FALL = 1 / 50
DISCHARGE_UNITS = {"TOILETPAN": 2.0, "WASHHANDBASIN": 0.5}   # l/s, DIN EN 12056-2 system I (teaching)


def port(model, element, point, direction, system_type):
    p = ifcopenshell.api.system.add_port(model, element=element)
    p.FlowDirection, p.PredefinedType, p.SystemType = direction, "PIPE", system_type
    matrix = np.eye(4)
    matrix[:3, 3] = point
    ifcopenshell.api.geometry.edit_object_placement(model, product=p, matrix=matrix, is_si=True)
    return p


def join(model, a, b):
    ifcopenshell.api.system.connect_port(model, port1=a, port2=b, direction="SOURCE")


def system(model, name, predefined_type):
    s = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionSystem")
    s.Name, s.PredefinedType = name, predefined_type
    return s


def location(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3]


def raise_sprinklers(model):
    for element in model.by_type("IfcPipeSegment") + model.by_type("IfcFireSuppressionTerminal"):
        if element.Name.startswith("Sprinkler"):
            matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
            matrix[2, 3] += RAISE
            ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix, is_si=True)


def drainage(model, soil_system):
    """A branch from each WC and basin to its core's soil stack, falling at 1:50."""
    branch_type = C.element_type(model, "IfcPipeSegmentType", "SV-DN100-BRANCH", "RIGIDSEGMENT")
    small_type = C.element_type(model, "IfcPipeSegmentType", "WV-DN50-BRANCH", "RIGIDSEGMENT")
    stacks = {s.Name.split(" soil")[0]: s for s in model.by_type("IfcPipeSegment") if s.Name.endswith("soil riser")}
    elements = []
    for terminal in model.by_type("IfcSanitaryTerminal"):
        core = "West core" if "West core" in terminal.Name else "East core"
        stack = stacks[core]
        sx, sy, _ = location(stack)
        tx, ty, tz = location(terminal)
        kind = ifcopenshell.util.element.get_type(terminal).PredefinedType
        outlet_z = tz - (0.30 if kind == "TOILETPAN" else 0.55)       # the trap's outlet under the fixture
        start = np.array([tx, ty, outlet_z])
        end = np.array([sx + 0.06, sy, 0.0])                           # the stack's surface
        end[2] = outlet_z - FALL * float(np.linalg.norm(end[:2] - start[:2]))
        size = (0.11,) if kind == "TOILETPAN" else (0.055,)
        branch = C.segment(model, "IfcPipeSegment", branch_type if kind == "TOILETPAN" else small_type,
                           ifcopenshell.util.element.get_container(terminal), tuple(start), tuple(end), size,
                           f"{terminal.Name} waste branch")
        out_terminal = port(model, terminal, tuple(start), "SOURCE", "DRAINAGE")
        b_in, b_out = port(model, branch, tuple(start), "SINK", "DRAINAGE"), port(model, branch, tuple(end), "SOURCE", "DRAINAGE")
        stack_in = port(model, stack, tuple(end), "SINK", "DRAINAGE")
        join(model, out_terminal, b_in)
        join(model, b_out, stack_in)
        pset = ifcopenshell.api.pset.add_pset(model, product=terminal, name="KMU_Drainage")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"DischargeUnits": DISCHARGE_UNITS[kind]})
        elements.append(branch)
    ifcopenshell.api.system.assign_system(model, products=elements, system=soil_system)


def build(model):
    raise_sprinklers(model)
    systems = {
        "cold": system(model, "Domestic cold water", "DOMESTICCOLDWATER"),
        "hot": system(model, "Domestic hot water", "DOMESTICHOTWATER"),
        "soil": system(model, "Soil and waste", "WASTEWATER"),
        "sprinkler": system(model, "Car park sprinklers", "FIREPROTECTION"),
    }
    for element in model.by_type("IfcDistributionElement"):
        if element.is_a("IfcDistributionPort"):
            continue
        name = element.Name
        if name.startswith("Sprinkler"):
            key = "sprinkler"
        elif "cold" in name:
            key = "cold"
        elif "hot" in name:
            key = "hot"
        else:
            key = "soil"            # the soil stacks, and the WCs and basins they drain
        ifcopenshell.api.system.assign_system(model, products=[element], system=systems[key])
    drainage(model, systems["soil"])
    head_type = next(t for t in model.by_type("IfcFireSuppressionTerminalType") if t.Name == "SPR-HEAD-K80")
    pset = ifcopenshell.api.pset.add_pset(model, product=head_type, name="Pset_FireSuppressionTerminalTypeSprinkler")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"DischargeCoefficient": 80.0, "CoverageArea": 12.0})
    return model
