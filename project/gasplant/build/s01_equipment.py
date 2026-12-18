"""MBR-EQP: the Moorbrück gas plant's equipment (BRIEF.md § 4 and § 8, Chapter 103).

Every item of equipment, of the IFC class in the brief, with its tag, a type carrying its design
data, simple geometry to its size, and its nozzles as ports, placed where the layout puts it.
The TEG regeneration package is an element assembly of typed parts. The flare is a burner on a stack.

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell.api.aggregate

import definitions as D
import plant as P

CHECKPOINT = "MBR-EQP"
SINKS = {"in", "suction", "gas in", "liquid in", "rich in", "lean TEG", "fuel"}
MATERIAL = {"IfcTank": "Carbon steel", "IfcPipeFitting": "Carbon steel", "IfcCompressor": "Steel, painted",
            "IfcHeatExchanger": "Steel, painted", "IfcFlowMeter": "Carbon steel", "IfcPump": "Steel, painted",
            "IfcBurner": "Stainless steel", "IfcElementAssembly": "Steel, painted"}


def shell(model, e: D.Equipment, origin):
    """The equipment's body, in coordinates local to origin."""
    o = np.array(e.at, float) - origin
    items = []
    head = 0.22   # a head's depth, as a fraction of the diameter: shell plus heads make the size in the brief
    if e.shape in ("hvessel", "barrel"):
        d, length = e.size
        start = o - np.array([length / 2, 0, 0])
        if e.shape == "hvessel":
            shell_start = start + [head * d, 0, 0]
            items.append(P.cylinder(model, shell_start, (1, 0, 0), d, length - 2 * head * d))
            items += (P.sphere_cap(model, shell_start, (-1, 0, 0), d) +
                      P.sphere_cap(model, start + [length - head * d, 0, 0], (1, 0, 0), d))
            if o[2] - d / 2 > 0.05:   # saddles down to the pad
                for f in (0.25, 0.75):
                    x = start[0] + f * length
                    items.append(P.cuboid(model, (x, o[1], -origin[2]), (0.3, d * 0.8, o[2] - d / 2 + d * 0.15 + origin[2])))
        else:   # a pig trap: the barrel on two supports
            items.append(P.cylinder(model, start, (1, 0, 0), d, length))
            for f in (0.2, 0.8):
                items.append(P.cuboid(model, (start[0] + f * length, o[1], -origin[2]), (0.2, 0.4, o[2] + origin[2])))
    elif e.shape in ("vvessel", "tank"):
        d, h = e.size
        if e.shape == "vvessel":
            items.append(P.cylinder(model, o, (0, 0, 1), d, h - head * d))
            items += P.sphere_cap(model, o + [0, 0, h - head * d], (0, 0, 1), d)
        else:   # a tank with a low cone roof
            items.append(P.cylinder(model, o, (0, 0, 1), d, h - 0.3))
            items.append(P.cylinder(model, o + [0, 0, h - 0.3], (0, 0, 1), d * 0.6, 0.3))
    elif e.shape == "box":
        items.append(P.cuboid(model, o, e.size))
        if e.ifc_class == "IfcCompressor" and e.tag.startswith("K-"):   # the fuel gas train at the package's west end
            fuel = next(n for n in e.nozzles if n.name == "fuel")
            west = o[0] - e.size[0] / 2
            f = np.array(fuel.at, float) - origin
            items.append(P.cuboid(model, ((f[0] + west) / 2, f[1], 0.0), (west - f[0], 0.6, f[2] + 0.3)))
    elif e.shape == "stack":
        d, h = e.size
        items.append(P.cylinder(model, o, (0, 0, 1), d, h))
    for n in e.nozzles:   # a short stub behind every nozzle face
        od = D.OD[n.dn] / 1000
        face = np.array(n.at, float) - origin
        items.append(P.cylinder(model, face - np.array(n.direction) * 0.3, n.direction, od, 0.3))
    return items


def build(model=None):
    model = P.new_model("Moorbrück gas plant: equipment", "Equipment (MBR-EQP)")
    for e in D.EQUIPMENT:
        container = P.area(model, P.AREA_OF[e.tag])
        line_class = {"V-101": "C1", "V-102": "C1", "V-103": "C1", "V-201A": "C1", "V-201B": "C1", "K-201A": "B1",
                      "K-201B": "B1", "E-201A": "B1", "E-201B": "B1", "C-301": "B1", "E-301": "B1", "FT-401A": "B1",
                      "FT-401B": "B1", "V-501": "B1", "V-902": "A1"}.get(e.tag, "A1")
        pressure, temperature = D.DESIGN[line_class]
        type_class = e.ifc_class + "Type" if e.ifc_class != "IfcElementAssembly" else "IfcElementAssemblyType"
        type_ = P.element_type(model, type_class, f"{e.tag} {e.name}", e.predefined, psets={"MBR_Equipment": {
            "Tag": e.tag, "Service": e.name, "DesignPressure": pressure, "DesignTemperature": temperature,
            "Size": " × ".join(f"{v:g}" for v in e.size) + " m"}})
        origin = np.array([e.at[0], e.at[1], 0.0])
        if e.ifc_class == "IfcElementAssembly":
            assembly = P.element(model, "IfcElementAssembly", f"{e.tag} {e.name}", container, "USERDEFINED",
                                 type_, tag=e.tag)
            assembly.ObjectType = "PACKAGE"
            P.place(model, assembly, origin)
            x, y = e.at[0], e.at[1]
            parts = [("IfcPlate", "Skid", "BASE_PLATE", [P.cuboid(model, (0, 0, 0), (10.0, 4.0, 0.3))]),
                     ("IfcBurner", "Reboiler", None, [P.cylinder(model, (1.0, 0.5, 1.0), (1, 0, 0), 1.2, 4.0)]),
                     ("IfcTank", "Still column", "PRESSUREVESSEL", [P.cylinder(model, (3.0, 0, 2.2), (0, 0, 1), 0.5, 2.5)]),
                     ("IfcTank", "Surge drum", "PRESSUREVESSEL", [P.cylinder(model, (-3.5, 0.6, 1.0), (1, 0, 0), 1.0, 3.0)]),
                     ("IfcPump", "Lean TEG pump A", "RECIPROCATING", [P.cuboid(model, (-4.2, -1.0, 0.3), (1.0, 0.6, 0.6))]),
                     ("IfcPump", "Lean TEG pump B", "RECIPROCATING", [P.cuboid(model, (-2.8, -1.0, 0.3), (1.0, 0.6, 0.6))]),
                     ("IfcFilter", "Glycol filter", "WATERFILTER", [P.cylinder(model, (-4.4, 1.2, 0.3), (0, 0, 1), 0.4, 1.2)])]
            made = {}
            for cls, name, pre, items in parts:
                part = P.element(model, cls, f"{e.tag} {name}", container, pre, tag=e.tag)
                P.place(model, part, origin)
                P.represent(model, part, items)
                made[name] = part
            ifcopenshell.api.aggregate.assign_object(model, products=list(made.values()), relating_object=assembly)
            owner = {"lean out": "Lean TEG pump A", "rich in": "Still column", "fuel": "Reboiler", "vent": "Still column"}
            for n in e.nozzles:
                P.port(model, made[owner[n.name]], n.at, n.direction, "SINK" if n.name in SINKS else "SOURCE",
                       name=f"{e.tag}/{n.name}")
            P.assign_material(model, list(made.values()), P.material(model, "Steel, painted", "steel"))
            continue
        item = P.element(model, e.ifc_class, f"{e.tag} {e.name}", container, e.predefined, type_, tag=e.tag)
        if e.tag == "FL-701":   # the tip on its stack; the gas enters at the stack's foot
            stack = P.element(model, "IfcColumn", "FL-701 Flare stack", container, "COLUMN", tag="FL-701")
            P.place(model, stack, origin)
            P.represent(model, stack, [P.cylinder(model, (0, 0, 0), (0, 0, 1), e.size[0], e.size[1]),
                                       P.cylinder(model, (0, 0, 1.0), (0, -1, 0), D.OD[300] / 1000, 0.3)])
            P.assign_material(model, [stack], P.material(model, "Carbon steel", "steel"))
            P.place(model, item, origin + [0, 0, e.size[1]])
            P.represent(model, item, [P.cylinder(model, (0, 0, 0), (0, 0, 1), 0.8, 1.5)])
        else:
            P.place(model, item, origin)
            P.represent(model, item, shell(model, e, origin))
        P.assign_material(model, [item], P.material(model, MATERIAL[e.ifc_class], "steel"))
        for n in e.nozzles:
            P.port(model, item, n.at, n.direction, "SINK" if n.name in SINKS else "SOURCE", name=f"{e.tag}/{n.name}")
    # Instruments on the vessels themselves (the construction issue's level transmitters).
    for tag, (vessel, at, facing, duty) in D.VESSEL_INSTRUMENTS.items():
        sensor = P.element(model, "IfcSensor", f"{tag} {duty}", P.area(model, P.AREA_OF[vessel]), "LEVELSENSOR", tag=tag)
        P.place(model, sensor, at, facing)
        P.represent(model, sensor, [P.cylinder(model, (0, 0, 0), (0, 0, 1), 0.06, 0.25),
                                    P.cuboid(model, (0, 0, 0.25), (0.15, 0.15, 0.18))])
        P.pset(model, sensor, "MBR_Instrument", {"Tag": tag, "Vessel": vessel,
                                                 "Connection": "Guided-wave radar in a DN50 flanged nozzle"})
    return model
