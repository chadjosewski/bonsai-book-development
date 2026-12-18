"""MEC, step 2: the mechanical model as Chapter 75 develops it (BRIEF.md § 6).

- Every element is in a distribution system: office supply and extract, shop supply, car park
  extract, apartment ventilation.
- Level 1's office supply is a connected network: the riser takeoff, a connecting duct and bend
  to the main, the main split at each branch with a junction fitting, the branches, and the
  diffusers, every joint a pair of connected ports with its flow direction.
- Each diffuser has its design airflow, so the network can be summed and checked.

The duct through transfer beam B (Chapter 68) is left as it is: it's the engineer's to reroute.
The airflows are teaching figures, not the engineer's design.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.util.system

import consult as C
import definitions as D

CHECKPOINT = "MEC-02-systems"
DIFFUSER_FLOW = 250 / 3600          # m³/s: 250 m³/h per office diffuser (teaching figure)
JUNCTION = 0.30                     # half the junction fitting's size along each run


def port(model, element, point, direction):
    """A port on element at the world point, with its flow direction."""
    p = ifcopenshell.api.system.add_port(model, element=element)
    p.FlowDirection = direction
    p.PredefinedType = "DUCT"
    p.SystemType = "VENTILATION"
    matrix = np.eye(4)
    matrix[:3, 3] = point
    ifcopenshell.api.geometry.edit_object_placement(model, product=p, matrix=matrix, is_si=True)
    return p


def join(model, a, b):
    """Connect port a (where the air leaves) to port b (where it arrives)."""
    ifcopenshell.api.system.connect_port(model, port1=a, port2=b, direction="SOURCE")


def system(model, name, predefined_type):
    s = ifcopenshell.api.system.add_system(model, ifc_class="IfcDistributionSystem")
    s.Name, s.PredefinedType = name, predefined_type
    return s


def level1_supply(model, supply_system):
    """Rebuild Level 1's office supply as a connected network."""
    storeys = {s.name: s for s in D.STOREYS_A}
    container = C.storey(model, "Level 1")
    z = storeys["Level 2"].elevation - (0.25 + 0.30)
    for element in list(model.by_type("IfcDuctSegment") + model.by_type("IfcAirTerminal")):
        if element.Name.startswith("Level 1 supply") or element.Name.startswith("Level 1 diffuser"):
            ifcopenshell.api.root.remove_product(model, product=element)

    types = {t.Name: t for t in model.by_type("IfcTypeObject")}
    junction_type = C.element_type(model, "IfcDuctFittingType", "DF-JUNCTION-500", "JUNCTION")
    bend_type = C.element_type(model, "IfcDuctFittingType", "DF-BEND-500", "BEND")
    riser = next(e for e in model.by_type("IfcDuctSegment") if e.Name == "Supply riser")
    rx, ry = 14.4, 15.4
    elements = []

    # Riser takeoff: a port on the riser at level 1, and a junction fitting beside it
    takeoff = C.box(model, "IfcDuctFitting", junction_type, container, (rx, ry - 0.55, z - 0.15), (0.6, 0.6, 0.3),
                    "Level 1 supply takeoff")
    out_riser = port(model, riser, (rx, ry - 0.25, z), "SOURCE")
    in_takeoff, out_takeoff = port(model, takeoff, (rx, ry - 0.25, z), "SINK"), port(model, takeoff, (rx, ry - 0.85, z), "SOURCE")
    join(model, out_riser, in_takeoff)

    # Connecting duct south to a bend, then the main east
    connector = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (rx, ry - 0.85, z),
                          (rx, 8.0 + JUNCTION, z), (0.5, 0.3), "Level 1 supply connector")
    bend = C.box(model, "IfcDuctFitting", bend_type, container, (rx, 8.0, z - 0.15), (0.6, 0.6, 0.3), "Level 1 supply bend")
    a, b = port(model, connector, (rx, ry - 0.85, z), "SINK"), port(model, connector, (rx, 8.0 + JUNCTION, z), "SOURCE")
    join(model, out_takeoff, a)
    c, d = port(model, bend, (rx, 8.0 + JUNCTION, z), "SINK"), port(model, bend, (rx + JUNCTION, 8.0, z), "SOURCE")
    join(model, b, c)
    elements += [takeoff, connector, bend]

    upstream = d
    xs = list(range(18, 46, 4))           # the branches, as in step 1
    previous_x = rx
    for i, x in enumerate(xs, start=1):
        main = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (previous_x + JUNCTION, 8.0, z),
                         (x - JUNCTION, 8.0, z), (0.5, 0.3), f"Level 1 supply main {i}")
        m_in, m_out = port(model, main, (previous_x + JUNCTION, 8.0, z), "SINK"), port(model, main, (x - JUNCTION, 8.0, z), "SOURCE")
        join(model, upstream, m_in)
        junction = C.box(model, "IfcDuctFitting", junction_type, container, (x, 8.0, z - 0.15), (0.6, 0.6, 0.3),
                         f"Level 1 supply junction {i}")
        j_in = port(model, junction, (x - JUNCTION, 8.0, z), "SINK")
        join(model, m_out, j_in)
        elements += [main, junction]
        for side, y_end, sign in (("south", 2.5, -1), ("north", 13.5, 1)):
            branch = C.segment(model, "IfcDuctSegment", types["SD-RECT-300x200"], container, (x, 8.0 + sign * JUNCTION, z),
                               (x, y_end, z), (0.3, 0.2), f"Level 1 supply branch {side} {i}")
            diffuser = C.box(model, "IfcAirTerminal", types["AT-DIFF-600"], container, (x, y_end, z - 0.25),
                             (0.6, 0.6, 0.05), f"Level 1 diffuser {side} {i}")
            j_out = port(model, junction, (x, 8.0 + sign * JUNCTION, z), "SOURCE")
            b_in, b_out = port(model, branch, (x, 8.0 + sign * JUNCTION, z), "SINK"), port(model, branch, (x, y_end, z), "SOURCE")
            t_in = port(model, diffuser, (x, y_end, z), "SINK")
            join(model, j_out, b_in)
            join(model, b_out, t_in)
            elements += [branch, diffuser]
        if x != xs[-1]:
            upstream = port(model, junction, (x + JUNCTION, 8.0, z), "SOURCE")
        previous_x = x
    ifcopenshell.api.system.assign_system(model, products=elements, system=supply_system)


def build(model):
    systems = {
        "Office supply air": system(model, "Office supply air", "VENTILATION"),
        "Office extract air": system(model, "Office extract air", "EXHAUST"),
        "Shop supply air": system(model, "Shop supply air", "VENTILATION"),
        "Car park extract": system(model, "Car park extract", "EXHAUST"),
        "Apartment ventilation": system(model, "Apartment ventilation", "VENTILATION"),
    }
    level1_supply(model, systems["Office supply air"])

    def which(e):
        n = e.Name
        if n.startswith("Car park"):
            return "Car park extract"
        if n.startswith("Shop"):
            return "Shop supply air"
        if "MVHR" in n:
            return "Apartment ventilation"
        if "extract" in n.lower():
            return "Office extract air"
        return "Office supply air"

    for element in model.by_type("IfcDistributionElement"):
        if element.is_a("IfcDistributionPort") or ifcopenshell.util.system.get_element_systems(element):
            continue
        if element.Name == "AHU-01":
            for s in ("Office supply air", "Office extract air"):
                ifcopenshell.api.system.assign_system(model, products=[element], system=systems[s])
            continue
        ifcopenshell.api.system.assign_system(model, products=[element], system=systems[which(element)])

    for terminal in model.by_type("IfcAirTerminal"):
        if terminal.Name.startswith("Level"):
            pset = ifcopenshell.api.pset.add_pset(model, product=terminal, name="Pset_AirTerminalOccurrence")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"AirFlowRate": DIFFUSER_FLOW})
    return model

