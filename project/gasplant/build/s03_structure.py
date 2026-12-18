"""MBR-STR: the Moorbrück gas plant's steel (BRIEF.md § 5 and § 7, Chapter 103).

The pipe rack: twelve portal frames of HEB 300 columns at 6 m, IPE 300 beams at the two tiers
(top of steel +5.0 and +7.0), HEA 200 stringers between the frames, and bracing in the end bays.
Grating platforms with posts, guard rails and ladders at the vessels that need them, and a pipe
shoe under every rack line at every frame it crosses, read from the routes.

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell.api.geometry
import ifcopenshell.api.material

import definitions as D
import plant as P
import routing as RT

CHECKPOINT = "MBR-STR"
PROFILES = {   # name: (h, b, tw, tf, r) in mm, EN 10365
    "HEB 300": (300, 300, 11, 19, 27), "IPE 300": (300, 150, 7.1, 10.7, 15), "HEA 200": (190, 200, 6.5, 10, 18),
    "IPE 160": (160, 82, 5, 7.4, 9), "HEA 160": (152, 160, 6, 9, 15)}
SPAN = {   # largest DN: longest span between supports (m), ASME B31.1's suggested spans for steel pipe
    "liquid": [(25, 2.1), (50, 3.0), (80, 3.7), (100, 4.3), (150, 5.2), (200, 5.8), (250, 6.4), (300, 7.0), (400, 8.2)],
    "gas": [(25, 2.7), (50, 4.0), (80, 4.6), (100, 5.2), (150, 6.4), (200, 7.3), (250, 8.2), (300, 9.1), (400, 10.7)]}
LIQUID = {"CO", "PW", "TG", "DR"}


def span(line):
    return next(s for dn, s in SPAN["liquid" if line.service in LIQUID else "gas"] if line.dn <= dn)


AREA = {"1": "Inlet", "2": "Compression", "3": "Dehydration", "4": "Metering and export", "5": "Metering and export",
        "6": "Liquids", "7": "Relief", "8": "Utilities", "9": "Utilities"}


class Steel:
    def __init__(self, model):
        self.model = model
        self.steel = P.material(model, "Steel S355", "steel")
        self.types = {}

    def type_(self, ifc_class, name, predefined, profile_name):
        key = (ifc_class, name)
        if key in self.types:
            return self.types[key]
        t = P.element_type(self.model, ifc_class, name, predefined)
        if profile_name in PROFILES:
            h, b, tw, tf, r = (v / 1000 for v in PROFILES[profile_name])
            profile = self.model.createIfcIShapeProfileDef("AREA", profile_name, None, b, h, tw, tf, r)
        elif profile_name.startswith("Rod M"):   # a hanger rod
            profile = self.model.createIfcCircleProfileDef("AREA", profile_name, None, int(profile_name[5:]) / 2000)
        else:   # an angle, L 80 × 8
            profile = self.model.createIfcLShapeProfileDef("AREA", profile_name, None, 0.08, 0.08, 0.008, 0.01)
        profiles = ifcopenshell.api.material.add_material_set(self.model, name=name, set_type="IfcMaterialProfileSet")
        ifcopenshell.api.material.add_profile(self.model, profile_set=profiles, profile=profile, material=self.steel)
        ifcopenshell.api.material.assign_material(self.model, products=[t], type="IfcMaterialProfileSet", material=profiles)
        self.types[key] = (t, profile)
        return self.types[key]

    def member(self, ifc_class, type_name, predefined, profile_name, start, end, container, name, x_hint=None):
        t, profile = self.type_(ifc_class + "Type", type_name, predefined, profile_name)
        e = P.element(self.model, ifc_class, name, container, predefined, t)
        start, end = np.array(start, float), np.array(end, float)
        P.place(self.model, e, start, end - start, x_hint)
        rep = ifcopenshell.api.geometry.add_profile_representation(self.model, context=P.body(self.model),
                                                                     profile=profile, depth=float(np.linalg.norm(end - start)))
        ifcopenshell.api.geometry.assign_representation(self.model, product=e, representation=rep)
        return e


def platform(model, steel, tag, level, extent, container):
    x0, y0, x1, y1 = extent
    deck = P.element(model, "IfcSlab", f"{tag} platform", container, "FLOOR",
                     P.element_type(model, "IfcSlabType", "Grating 30 mm", "FLOOR",
                                    psets={"MBR_Grating": {"Type": "Pressed steel grating, galvanised", "Depth": 0.03}}))
    deck.ObjectType = "Grating"
    P.place(model, deck, ((x0 + x1) / 2, (y0 + y1) / 2, level - 0.03))
    P.represent(model, deck, [P.cuboid(model, (0, 0, 0), (x1 - x0, y1 - y0, 0.03))])
    P.assign_material(model, [deck], P.material(model, "Steel, galvanised", "steel"))
    for i, (x, y) in enumerate([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], start=1):
        steel.member("IfcMember", "Platform post L 80×8", "POST", "L 80 x 8", (x, y, 0.0), (x, y, level - 0.03),
                     container, f"{tag} platform post {i}", x_hint=(1, 0, 0))
    rail = P.element(model, "IfcRailing", f"{tag} platform guard rail", container, "GUARDRAIL",
                     P.element_type(model, "IfcRailingType", "Guard rail 1.10 m", "GUARDRAIL"))
    P.place(model, rail, (x0, y0, level))
    w, d = x1 - x0, y1 - y0
    items = []
    sides = {"S": ((w / 2, 0), (w, 0.04)), "N": ((w / 2, d), (w, 0.04)), "E": ((w, d / 2), (0.04, d)),
             "W": ((0, d / 2), (0.04, d))}
    # No rail on the ladder's side, nor on the side against the vessel the platform serves.
    vx, vy = D.TAGS[tag].at[:2]
    gaps = {"S": abs(vy - y0), "N": abs(vy - y1), "W": abs(vx - x0), "E": abs(vx - x1)}
    open_sides = {D.LADDER_SIDE.get(tag, "W"), min(gaps, key=gaps.get)}
    for z in (0.5, 1.1):
        items += [P.cuboid(model, (*at, z - 0.04), (*size, 0.04)) for side, (at, size) in sides.items()
                  if side not in open_sides]
    P.represent(model, rail, items)
    ladder = P.element(model, "IfcStairFlight", f"{tag} platform ladder", container, "LADDER")
    if D.LADDER_SIDE.get(tag) == "S":   # on the south side, rungs along x
        P.place(model, ladder, ((x0 + x1) / 2, y0 - 0.2, 0.0))
        P.represent(model, ladder, [P.cuboid(model, (-0.25, 0, 0), (0.06, 0.06, level + 1.1)),
                                    P.cuboid(model, (0.25, 0, 0), (0.06, 0.06, level + 1.1))] +
                    [P.cuboid(model, (0, 0, z), (0.5, 0.03, 0.03)) for z in np.arange(0.3, level, 0.3)])
    else:
        P.place(model, ladder, (x0 - 0.2, (y0 + y1) / 2, 0.0))
        P.represent(model, ladder, [P.cuboid(model, (0, -0.25, 0), (0.06, 0.06, level + 1.1)),
                                    P.cuboid(model, (0, 0.25, 0), (0.06, 0.06, level + 1.1))] +
                    [P.cuboid(model, (0, 0, z), (0.03, 0.5, 0.03)) for z in np.arange(0.3, level, 0.3)])
    P.assign_material(model, [rail, ladder], P.material(model, "Steel, galvanised", "steel"))


def _keep_out():
    """Plan rectangles a support post may not stand in: equipment, roads, buildings, the rack."""
    boxes = []
    for e in D.EQUIPMENT:
        x, y = e.at[:2]
        if e.shape in ("hvessel", "barrel"):
            d, length = e.size
            horizontal_x = abs(e.nozzles[0].at[1] - y) < 1e-6 if e.nozzles else True
            half = (length / 2, d / 2) if horizontal_x else (d / 2, length / 2)
        elif e.shape == "box":   # skids and packages: a wider margin for their nozzles and bases
            half = (e.size[0] / 2 + 0.4, e.size[1] / 2 + 0.4)
        else:
            half = (e.size[0] / 2, e.size[0] / 2)
        boxes.append((x - half[0] - 0.4, y - half[1] - 0.4, x + half[0] + 0.4, y + half[1] + 0.4))
    boxes += [(x0, y0, x1, y1) for x0, y0, x1, y1 in D.ROADS]
    boxes.append(D.CONTROL_ROOM)
    boxes.append((D.RACK_X[0] - 0.5, D.RACK_Y[0] - 0.5, D.RACK_X[1] + 0.5, D.RACK_Y[1] + 0.5))
    boxes += [(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3) for _, (x0, y0, x1, y1) in D.PLATFORMS.values()]
    return boxes


def _pipes_between(x, y, z0, z1, legs, gap=0.25):
    """Does any pipe pass within its radius and a gap of the vertical line at (x, y) between z0 and z1?"""
    for p, q, radius in legs:
        if max(p[2], q[2]) + radius < z0 or min(p[2], q[2]) - radius > z1:
            continue
        a, b = np.array(p[:2]), np.array(q[:2])
        t = 0.0 if np.allclose(a, b) else float(np.clip(np.dot([x, y] - a, b - a) / np.dot(b - a, b - a), 0, 1))
        if np.linalg.norm(a + t * (b - a) - [x, y]) < radius + gap:
            return True
    return False


def _support_at(x, y, z, radius, legs, keep_out):
    """How a line at height z can be held at (x, y), or None: a post from grade; in the compressor shelter,
    a post on its roof for a line above it or a rod hanger from the roof for a line under it; across the
    rack, a post on its top stringer or a hanger from the stringer above."""
    x0, y0, x1, y1, roof = D.SHELTER
    if x0 + 0.2 <= x <= x1 - 0.2 and y0 + 0.2 <= y <= y1 - 0.2:
        if z - radius > roof + 0.3 and not _pipes_between(x, y, roof, z - radius - 0.05, legs):
            return "roof post", roof
        if z + radius < roof - 0.5 and not _pipes_between(x, y, z + radius + 0.05, roof - 0.2, legs, gap=0.1):
            return "hanger", roof - 0.2
        return None
    if x0 - 0.3 <= x <= x1 + 0.3 and y0 - 0.3 <= y <= y1 + 0.3:
        return None                                   # the shelter's edge and columns
    if D.RACK_X[0] <= x <= D.RACK_X[1] and D.RACK_Y[0] - 0.6 <= y <= D.RACK_Y[1] + 0.6:
        # Crossing the rack: held by its stringers, standing on the top one or hanging from the one above.
        if min(abs(y - ys) for ys in D.RACK_Y) > 0.12:
            return None
        top = max(D.TIERS.values())
        if z - radius > top + 0.1 and not _pipes_between(x, y, top, z - radius - 0.05, legs):
            return "rack post", top
        above = [t - 0.19 for t in sorted(D.TIERS.values()) if t - 0.19 > z + radius + 0.15]
        if above and not _pipes_between(x, y, z + radius + 0.05, above[0], legs, gap=0.1):
            return "hanger", above[0]
        return None
    if any(bx0 <= x <= bx1 and by0 <= y <= by1 for bx0, by0, bx1, by1 in keep_out):
        return None
    if _pipes_between(x, y, 0.0, z - radius - 0.05, legs):
        return None
    return "post", 0.0


def supports(model, steel, routes):
    """Construction issue: a support under every line off the rack, at least every span of its size: a post
    with a head and a shoe, or in the compressor shelter a post on its roof or a rod hanger from it."""
    legs = [(p, q, RT.od(r.line.dn) / 2) for r in routes for p, q in zip(r.points, r.points[1:])]
    keep_out = _keep_out()
    shoe_type = P.element_type(model, "IfcMemberType", "Pipe shoe", "PIPESHOE",
                               psets={"MBR_Support": {"Type": "Welded shoe, 100 mm, guided"}})
    count = 0
    for r in routes:
        span_ = span(r.line)
        od = RT.od(r.line.dn)
        container = P.area(model, AREA[r.line.sequence[0]])
        n = 0
        for p, q in zip(r.points, r.points[1:]):
            on_rack = r.tier and abs(p[2] - (D.TIERS[r.tier] + od / 2)) < 1e-6
            if abs(p[2] - q[2]) > 1e-6 or p[2] < 0.3 or on_rack:
                continue
            length = float(np.linalg.norm(q - p))
            if length < 1.5:
                continue
            along = (q - p) / length
            # Greedy along the leg: each support as far from the last as the span allows and the ground permits.
            def feasible(d):
                at = p + along * d
                if any(i.position is not None and i.kind != "inst" and
                       np.linalg.norm(i.position - at) < RT.valve_length(r.line.dn) / 2 + 0.3 for i in r.inline):
                    return None
                return _support_at(at[0], at[1], at[2], od / 2, legs, keep_out)
            last = 0.0
            while length - last > span_:
                found = None
                for d in np.arange(min(last + span_, length - 0.6), last + 0.3, -0.1):
                    found = feasible(d)
                    if found:
                        break
                if not found:   # an obstacle longer than the span: the next place past it
                    for d in np.arange(last + span_, length - 0.6, 0.1):
                        found = feasible(d)
                        if found:
                            break
                if not found:
                    break
                last = d
                at = p + along * d
                if not found:
                    continue
                kind, base = found
                n += 1
                count += 1
                across = np.cross(along, (0, 0, 1))
                name = f"{r.line.number} support {n}"
                if kind == "hanger":
                    top = at[2] + od / 2
                    hanger = steel.member("IfcMember", "Pipe hanger, rod M20 with clamp", "MEMBER", "Rod M20",
                                          (at[0], at[1], top), (at[0], at[1], base), container, f"{name} hanger")
                    P.pset(model, hanger, "MBR_Support", {"LineNumber": r.line.number, "Type": "Rod hanger from the shelter roof" if base == D.SHELTER[4] - 0.2 else "Rod hanger from a rack stringer"})
                    continue
                bottom = at[2] - od / 2
                steel.member("IfcMember", "Pipe support post HEA 160", "POST", "HEA 160", (at[0], at[1], base),
                             (at[0], at[1], bottom - 0.02 - 0.16), container, f"{name} post", x_hint=tuple(along))
                steel.member("IfcBeam", "Pipe support head IPE 160", "BEAM", "IPE 160",
                             at - across * 0.35 - (0, 0, od / 2 + 0.02 + 0.08), at + across * 0.35 - (0, 0, od / 2 + 0.02 + 0.08),
                             container, f"{name} head", x_hint=(0, 0, 1))
                shoe = P.element(model, "IfcMember", f"{r.line.number} shoe at support {n}", container, "PIPESHOE", shoe_type)
                P.place(model, shoe, (at[0], at[1], bottom - 0.02))
                P.represent(model, shoe, [P.cuboid(model, (0, 0, 0), (0.3, max(0.1, od * 0.6), 0.02))] if abs(along[0]) > 0.5
                            else [P.cuboid(model, (0, 0, 0), (max(0.1, od * 0.6), 0.3, 0.02))])
                P.pset(model, shoe, "MBR_Support", {"LineNumber": r.line.number, "Type": {"post": "Post from grade", "roof post": "Post on the compressor shelter roof",
                                                             "rack post": "Post on the rack's top stringer"}[kind]})
    return count


def build(model=None):
    model = P.new_model("Moorbrück gas plant: steel structures", "Steel (MBR-STR)")
    steel = Steel(model)
    rack = P.area(model, "Pipe rack")
    xs = np.arange(D.RACK_X[0], D.RACK_X[1] + 0.01, D.RACK_BAY)
    y0, y1 = D.RACK_Y
    tops = {name: z for name, z in D.TIERS.items()}
    for i, x in enumerate(xs, start=1):
        for side, y in (("S", y0), ("N", y1)):
            steel.member("IfcColumn", "Rack column HEB 300", "COLUMN", "HEB 300", (x, y, 0.0), (x, y, tops["upper"]),
                         rack, f"Rack frame {i} column {side}", x_hint=(0, 1, 0))
        for tier, z in tops.items():
            steel.member("IfcBeam", "Rack beam IPE 300", "BEAM", "IPE 300", (x, y0, z - 0.15), (x, y1, z - 0.15), rack,
                         f"Rack frame {i} {tier} beam", x_hint=(0, 0, 1))
    for i, (xa, xb) in enumerate(zip(xs, xs[1:]), start=1):
        for side, y in (("S", y0), ("N", y1)):
            for tier, z in tops.items():
                steel.member("IfcBeam", "Rack stringer HEA 200", "BEAM", "HEA 200", (xa, y, z - 0.095),
                             (xb, y, z - 0.095), rack, f"Rack bay {i} {tier} stringer {side}", x_hint=(0, 0, 1))
            if i in (1, len(xs) - 1):
                steel.member("IfcMember", "Rack bracing L 80×8", "BRACE", "L 80 x 8", (xa, y, 0.3),
                             (xb, y, tops["lower"] - 0.3), rack, f"Rack bay {i} bracing {side}", x_hint=(0, 1, 0))
    for tag, (level, extent) in D.PLATFORMS.items():
        platform(model, steel, tag, level, extent, P.area(model, P.AREA_OF[tag]))
    # Pipe shoes: under every rack line at every frame along its run on the tier.
    shoe_type = P.element_type(model, "IfcMemberType", "Pipe shoe", "PIPESHOE",
                               psets={"MBR_Support": {"Type": "Welded shoe, 100 mm, guided"}})
    for r in RT.route_all():
        if not r.tier:
            continue
        z = D.TIERS[r.tier]
        od = RT.od(r.line.dn)
        for p, q in zip(r.points, r.points[1:]):
            if abs(p[2] - q[2]) > 1e-6 or abs(p[2] - (z + od / 2)) > 1e-6 or abs(p[1] - q[1]) > 1e-6:
                continue
            for x in xs:
                if min(p[0], q[0]) + 0.3 < x < max(p[0], q[0]) - 0.3:
                    shoe = P.element(model, "IfcMember", f"{r.line.number} shoe at frame {list(xs).index(x) + 1}", rack,
                                     "PIPESHOE", shoe_type)
                    P.place(model, shoe, (x, p[1], z - 0.02))
                    P.represent(model, shoe, [P.cuboid(model, (0, 0, 0), (0.3, max(0.1, od * 0.6), 0.02))])
                    P.pset(model, shoe, "MBR_Support", {"LineNumber": r.line.number})
    if D.ISSUE != "P01":
        supports(model, steel, RT.route_all())
    return model
