"""MBR-PIP: the Moorbrück gas plant's piping (BRIEF.md § 6 and § 9, Chapter 104).

Every line in lines.csv, routed by routing.py, built as pipe segments of its class and size, long-
radius bends at every change of direction, tees where branches join, and the valves and instrument
connections the line list gives. Every joint is a pair of connected ports, with the flow's direction.
A line's ends at equipment are ports left open here: the equipment is in its own model, MBR-EQP, and
Chapter 104 matches them to the nozzles by position. Battery limits and header ends are fittings of
their own, so nothing else is left open, except the planted faults (BRIEF.md § 10).

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.system
import ifcopenshell.api.type

import definitions as D
import plant as P
import routing as RT

CHECKPOINT = "MBR-PIP"
AREA = {"1": "Inlet", "2": "Compression", "3": "Dehydration", "4": "Metering and export", "5": "Metering and export",
        "6": "Liquids", "7": "Relief", "8": "Utilities", "9": "Utilities"}
VALVE = {"gate": ("Gate", "ISOLATING"), "ball": ("Ball", "ISOLATING"), "check": ("Check", "CHECK"),
         "gate-cl300": ("Gate", "ISOLATING")}


class Builder:
    def __init__(self, model):
        self.model = model
        self.classes = D.pipe_classes()
        self.systems = {}
        self.carbon = P.material(model, "Carbon steel", "steel")
        self.galvanised = P.material(model, "Carbon steel, galvanised", "steel")
        self.control_valves = {}
        self.tee_ports = {}

    # --- types -----------------------------------------------------------------------------
    def segment_type(self, cls, dn):
        name = f"PIPE-{cls}-DN{dn}"
        found = [t for t in self.model.by_type("IfcPipeSegmentType") if t.Name == name]
        if found:
            return found[0]
        c = self.classes[cls]
        t = P.element_type(self.model, "IfcPipeSegmentType", name, "RIGIDSEGMENT", psets={"MBR_PipeClass": {
            "PipeClass": cls, "Rating": c.rating, "Material": c.material, "NominalDiameter": f"DN{dn}",
            "OutsideDiameter": round(D.OD[dn] / 1000, 4), "WallThickness": round(D.wall(c, dn) / 1000, 5),
            "Schedule": c.schedule_small if dn <= 40 else c.schedule_large, "CorrosionAllowance": round(c.corrosion / 1000, 4)}})
        profile = self.model.createIfcCircleHollowProfileDef("AREA", f"DN{dn} {cls}", None, D.OD[dn] / 2000,
                                                             D.wall(c, dn) / 1000)
        profile_set = ifcopenshell.api.material.add_material_set(self.model, name=name, set_type="IfcMaterialProfileSet")
        ifcopenshell.api.material.add_profile(self.model, profile_set=profile_set, profile=profile,
                                              material=self.galvanised if cls == "G1" else self.carbon)
        ifcopenshell.api.material.assign_material(self.model, products=[t], type="IfcMaterialProfileSet",
                                                  material=profile_set)
        return t

    def fitting_type(self, kind, cls, dn, branch_dn=None):
        name = f"{kind}-{cls}-DN{dn}" + (f"x{branch_dn}" if branch_dn else "")
        predefined = {"BEND": "BEND", "TEE": "JUNCTION", "CAP": "OBSTRUCTION", "BATTERYLIMIT": "BATTERYLIMIT"}[kind]
        c = self.classes[cls]
        t = P.element_type(self.model, "IfcPipeFittingType", name, predefined, psets={"MBR_PipeClass": {
            "PipeClass": cls, "Rating": c.rating, "NominalDiameter": f"DN{dn}"}})
        if not t.HasAssociations:
            P.assign_material(self.model, [t], self.carbon)
        r, ri = D.OD[dn] / 2000, D.OD[dn] / 2000 - D.wall(c, dn) / 1000
        if kind == "BEND":    # a long-radius elbow: the pipe's section swept along a quarter arc (Chapter 104)
            P.type_representation(self.model, t, [P.elbow(self.model, RT.bend_radius(dn), r, ri)], "AdvancedSweptSolid")
        elif kind == "TEE":   # the run along +Z, the branch out along +X from its middle
            half = 0.5 * D.OD[dn] / 1000 + 0.15
            P.type_representation(self.model, t, [P.cylinder(self.model, (0, 0, 0), (0, 0, 1), 2 * r, 2 * half, 2 * ri),
                                                  P.cylinder(self.model, (0, 0, half), (1, 0, 0), 1.8 * r, half, 1.8 * ri)])
        return t

    def valve_type(self, kind, cls, dn):
        label, predefined = VALVE[kind]
        rating = "Class 300" if kind == "gate-cl300" else self.classes[cls].rating
        name = f"{label.upper()}-{rating.replace('Class ', 'CL')}-DN{dn}"
        t = P.element_type(self.model, "IfcValveType", name, predefined, psets={"MBR_Valve": {
            "ValveType": label, "Rating": rating, "NominalDiameter": f"DN{dn}", "EndConnection": "Flanged, RF"}})
        if not t.HasAssociations:
            P.assign_material(self.model, [t], self.carbon)
        return t

    def system(self, service):
        if service not in self.systems:
            s = ifcopenshell.api.system.add_system(self.model, ifc_class="IfcDistributionSystem")
            s.Name, s.LongName, s.PredefinedType = service, D.SERVICES[service], D.SYSTEM_TYPE[service]
            self.systems[service] = s
        return self.systems[service]

    # --- elements --------------------------------------------------------------------------
    def _new(self, ifc_class, name, line, predefined=None, type_=None, tag=None):
        e = P.element(self.model, ifc_class, name, P.area(self.model, AREA[line.sequence[0]]), predefined, type_, tag=tag)
        P.pset(self.model, e, "MBR_Line", {"LineNumber": line.number, "Service": D.SERVICES[line.service],
                                           "PipeClass": line.class_, "NominalDiameter": f"DN{line.dn}",
                                           "Insulation": {"N": "None", "H": "Hot, 50 mm mineral wool"}[line.insulation]})
        ifcopenshell.api.system.assign_system(self.model, products=[e], system=self.system(line.service))
        return e

    def _local(self, origin, z, x_hint=None):
        x, y, zz = P.frame(z, x_hint)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, zz, origin
        return m, np.linalg.inv(m)

    def _place(self, e, origin, z, x_hint=None):
        P.place(self.model, e, origin, z, x_hint)
        return self._local(origin, z, x_hint)[1]

    def segment(self, line, p, q):
        length = float(np.linalg.norm(q - p))
        e = self._new("IfcPipeSegment", f"{line.number} pipe", line, "RIGIDSEGMENT",
                      self.segment_type(line.class_, line.dn))
        self._place(e, p, q - p)
        profile = self.segment_type(line.class_, line.dn).HasAssociations[0].RelatingMaterial.MaterialProfiles[0].Profile
        rep = ifcopenshell.api.geometry.add_profile_representation(self.model, context=P.body(self.model),
                                                                     profile=profile, depth=length)
        ifcopenshell.api.geometry.assign_representation(self.model, product=e, representation=rep)
        return e, p, q, _unit(q - p), _unit(q - p)

    def bend(self, line, corner, d_in, d_out):
        """An elbow of the line's class and size, placed with its inlet at a, along d_in, turning to d_out:
        the type's quarter-arc sweep, mapped, so every elbow of a size is the same part."""
        R = RT.bend_radius(line.dn)
        a, b = corner - d_in * R, corner + d_out * R
        e = self._new("IfcPipeFitting", f"{line.number} bend", line, "BEND",
                      self.fitting_type("BEND", line.class_, line.dn))
        P.place(self.model, e, a, np.cross(d_in, d_out), x_hint=d_out)    # x along d_in, y along d_out
        return e, a, b, d_in, d_out

    def valve(self, line, item):
        length = RT.valve_length(line.dn)
        p = item.position - item.axis * length / 2
        q = item.position + item.axis * length / 2
        label = VALVE[item.kind][0]
        e = self._new("IfcValve", f"{line.number} {label.lower()} valve", line, VALVE[item.kind][1],
                      self.valve_type(item.kind, line.class_, line.dn))
        inv = self._place(e, p, item.axis)
        od = D.OD[line.dn] / 1000
        items = [P.cylinder(self.model, (0, 0, 0), (0, 0, 1), od * 1.8, 0.05),
                 P.cylinder(self.model, (0, 0, 0.05), (0, 0, 1), od * 1.3, length - 0.1),
                 P.cylinder(self.model, (0, 0, length - 0.05), (0, 0, 1), od * 1.8, 0.05)]
        up = (inv[:3, :3] @ np.array([0, 0, 1.0])) if abs(item.axis[2]) < 0.9 else (inv[:3, :3] @ np.array([1.0, 0, 0]))
        if label != "Check":
            stem = np.array([0, 0, length / 2]) + up * od * 0.65
            items.append(P.cylinder(self.model, stem, up, 0.04, od + 0.2))
            items.append(P.cylinder(self.model, stem + up * (od + 0.2), up, max(0.25, od * 1.2), 0.03))
        P.represent(self.model, e, items)
        return e, p, q, item.axis, item.axis

    def tee(self, line, item):
        half = 0.5 * D.OD[line.dn] / 1000 + 0.15
        p, q = item.position - item.axis * half, item.position + item.axis * half
        e = self._new("IfcPipeFitting", f"{line.number} tee", line, "JUNCTION",
                      self.fitting_type("TEE", line.class_, line.dn))
        branch = np.array(item.branch, float)
        P.place(self.model, e, p, item.axis, x_hint=np.cross(item.axis, branch))   # z along the run, x out the branch
        self.tee_ports[item.name] = (e, item.position + branch * half, branch)
        return e, p, q, item.axis, item.axis

    def end_fitting(self, line, kind, name, point, outward, at_start):
        """A cap or a battery limit: one port, facing along the line."""
        e = self._new("IfcPipeFitting", f"{line.number} {name}", line, kind,
                      self.fitting_type(kind, line.class_, line.dn), tag=name)
        if kind == "BATTERYLIMIT":
            P.pset(self.model, e, "MBR_BatteryLimit", {"Name": name, "Note": "The line continues outside the plant"})
        # The design issue drew the fitting over the pipe's last 150 mm, so it clashed with it; from the
        # construction issue on it sits beyond the pipe's end.
        self._place(e, point - outward * 0.15 if D.ISSUE == "P01" else point, outward)
        od = D.OD[line.dn] / 1000
        P.represent(self.model, e, [P.cylinder(self.model, (0, 0, 0), (0, 0, 1), od * (1.8 if kind == "BATTERYLIMIT" else 1.05), 0.15)])
        port = P.port(self.model, e, point, outward, "SOURCE" if at_start else "SINK", D.SYSTEM_TYPE[line.service])
        return e, port

    def control_valve(self, line, name):
        if name in self.control_valves:
            return self.control_valves[name]
        centre, flow, duty = D.CONTROL_VALVES[name]
        centre, flow = np.array(centre, float), np.array(flow, float)
        length = RT.valve_length(line.dn)
        e = self._new("IfcValve", f"{name} {duty} control valve", line, "REGULATING",
                      P.element_type(self.model, "IfcValveType", f"CONTROL-{line.class_}-DN{line.dn}", "REGULATING",
                                     psets={"MBR_Valve": {"ValveType": "Globe, control", "Rating": self.classes[line.class_].rating,
                                                          "NominalDiameter": f"DN{line.dn}"}}), tag=name)
        self._place(e, centre - flow * length / 2, flow)
        od = D.OD[line.dn] / 1000
        P.represent(self.model, e, [P.cylinder(self.model, (0, 0, 0), (0, 0, 1), od * 1.4, length),
                                    P.cylinder(self.model, (0, od * 0.7, length / 2), (0, 1, 0) if abs(flow[2]) < 0.9 else (1, 0, 0), 0.05, 0.3)])
        inlet = P.port(self.model, e, centre - flow * length / 2, -flow, "SINK", D.SYSTEM_TYPE[line.service])
        outlet = P.port(self.model, e, centre + flow * length / 2, flow, "SOURCE", D.SYSTEM_TYPE[line.service])
        P.pset(self.model, e, "MBR_SpecBreak", {"Upstream": line.class_, "Note": "Pipe class changes at this valve"})
        self.control_valves[name] = (e, inlet, outlet)
        return self.control_valves[name]

    def relief_valve(self, line, name, outlet, axis):
        nz = D.nozzle(D.RELIEF_VALVES[name])
        inlet = np.array(nz.at, float)
        e = self._new("IfcValve", f"{name} relief valve on {D.RELIEF_VALVES[name].split('/')[0]}", line, "PRESSURERELIEF",
                      P.element_type(self.model, "IfcValveType", f"PSV-DN{nz.dn}x{line.dn}", "PRESSURERELIEF",
                                     psets={"MBR_Valve": {"ValveType": "Relief, spring loaded",
                                                          "SetPressure": "see the relief valve data sheet"}}), tag=name)
        vessel_class = {"PSV-3011": "B1"}.get(name, "C1")
        P.pset(self.model, e, "MBR_Valve", {"ValveType": "Relief, spring loaded", "Rating":
               f"{self.classes[vessel_class].rating} inlet, Class 150 outlet", "SetPressure": "see the relief valve data sheet"})
        inv = self._place(e, inlet, (0, 0, 1))
        to_local = lambda v: (inv @ np.append(v, 1))[:3]
        od = D.OD[nz.dn] / 1000
        start, end = to_local(inlet + [0, 0, 0.4]), to_local(outlet)
        P.represent(self.model, e, [P.cylinder(self.model, (0, 0, 0), (0, 0, 1), od * 1.4, 0.55),
                                    P.cylinder(self.model, start, end - start, D.OD[line.dn] / 1000, float(np.linalg.norm(end - start)))])
        P.port(self.model, e, inlet, (0, 0, -1), "SINK", "EXHAUST", name=f"{name} inlet")
        return e, P.port(self.model, e, outlet, axis, "SOURCE", "EXHAUST", name=f"{name} outlet")

    def instrument(self, line, item):
        tag = item.name
        kind = {"PT": "PRESSURESENSOR", "FT": "FLOWSENSOR", "TT": "TEMPERATURESENSOR", "LT": "LEVELSENSOR"}[tag[:2]]
        e = self._new("IfcSensor", f"{tag} on {line.number}", line, kind, tag=tag)
        up = np.array([0.0, 0.0, 1.0]) if abs(item.axis[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        base = item.position + up * (D.OD[line.dn] / 2000)
        P.place(self.model, e, base, up)
        P.represent(self.model, e, [P.cylinder(self.model, (0, 0, 0), (0, 0, 1), 0.03, 0.2),
                                    P.cuboid(self.model, (0, 0, 0.2), (0.12, 0.12, 0.15))])
        P.pset(self.model, e, "MBR_Instrument", {"Tag": tag, "Connection": "DN20 nipple, isolating valve"})
        return e

    # --- one line --------------------------------------------------------------------------
    def build_line(self, r: RT.Route):
        line, pts = r.line, r.points
        legs = list(zip(pts, pts[1:]))
        parts = []                                  # (element, start, end, direction in, direction out), in flow order
        R = RT.bend_radius(line.dn)
        for k, (p, q) in enumerate(legs):
            L = np.linalg.norm(q - p)
            axis = _unit(q - p)
            s0 = R if k > 0 else 0.0
            e0 = L - R if k < len(legs) - 1 else L
            on_leg = []
            for item in r.inline:
                if item.kind == "inst" or item.position is None:
                    continue
                t_ = float(np.dot(item.position - p, axis))
                if np.linalg.norm(item.position - (p + axis * t_)) < 1e-6 and -1e-6 <= t_ <= L + 1e-6:
                    half = RT.valve_length(line.dn) / 2 if item.kind != "tee" else 0.5 * D.OD[line.dn] / 1000 + 0.15
                    on_leg.append((t_ - half, t_ + half, item))
            cursor = s0
            for a, b, item in sorted(on_leg, key=lambda o: o[0]):
                if a - cursor > 0.001:
                    parts.append(self.segment(line, p + axis * cursor, p + axis * a))
                parts.append(self.tee(line, item) if item.kind == "tee" else self.valve(line, item))
                cursor = b
            if e0 - cursor > 0.001:
                parts.append(self.segment(line, p + axis * cursor, p + axis * e0))
            if k < len(legs) - 1:
                parts.append(self.bend(line, q, axis, _unit(legs[k + 1][1] - legs[k + 1][0])))
        system_type = D.SYSTEM_TYPE[line.service]
        ports = [(P.port(self.model, e, a, -d_in, "SINK", system_type), P.port(self.model, e, b, d_out, "SOURCE", system_type))
                 for e, a, b, d_in, d_out in parts]
        for (_, out), (into, _) in zip(ports, ports[1:]):
            P.join(self.model, out, into)
        for item in r.inline:
            if item.kind == "inst":
                self.instrument(line, item)
            elif item.kind == "tee":
                tee, point, branch = self.tee_ports[item.name]
                self.tee_ports[item.name] = (tee, P.port(self.model, tee, point, branch, "SOURCEANDSINK", system_type,
                                                         name=item.name))
        first_in, last_out = ports[0][0], ports[-1][1]
        # The line's ends.
        if r.start.kind == "cap" or r.start.kind == "bl":
            _, port = self.end_fitting(line, "CAP" if r.start.kind == "cap" else "BATTERYLIMIT", r.start.ref,
                                       r.start.point, -r.start.outward, True)
            P.join(self.model, port, first_in)
        elif r.start.kind == "cv":
            _, _, outlet = self.control_valve(line, r.start.ref)
            P.join(self.model, outlet, first_in)
        elif r.start.kind == "psv":
            _, outlet = self.relief_valve(line, r.start.ref, r.start.point, r.start.outward)
            P.join(self.model, outlet, first_in)
        if r.end.kind == "cap" or r.end.kind == "bl":
            _, port = self.end_fitting(line, "CAP" if r.end.kind == "cap" else "BATTERYLIMIT", r.end.ref,
                                       r.end.point, -r.end.outward, False)
            P.join(self.model, last_out, port)
        elif r.end.kind == "cv":
            _, inlet, _ = self.control_valve(line, r.end.ref)
            P.join(self.model, last_out, inlet)
        return first_in, last_out


def _unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def build(model=None):
    model = P.new_model("Moorbrück gas plant: piping", "Piping (MBR-PIP)")
    b = Builder(model)
    routes = RT.route_all()
    headers = [r for r in routes if any(i.kind == "tee" for i in r.inline)]
    ends = {}
    for r in headers + [r for r in routes if r not in headers]:
        ends[r.line.number] = (r, *b.build_line(r))
    # Branches meet their tees: a branch that starts at a tee leaves it; one that ends at a tee arrives.
    for number, (r, first_in, last_out) in ends.items():
        if r.start.kind == "tee":
            tee, port = b.tee_ports[r.start.ref]
            port.FlowDirection = "SOURCE"
            P.join(model, port, first_in)
        if r.end.kind == "tee" and "unconnected@end" not in r.faults:
            tee, port = b.tee_ports[r.end.ref]
            port.FlowDirection = "SINK"
            P.join(model, last_out, port)
    return model
