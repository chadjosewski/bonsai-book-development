"""MEC, step 5: the mechanical model coordinated with the construction issues of the other
disciplines, answering MEC-04's part of the construction clash run:

- The shops' supply ducts at x 4 and x 44 run at 3.00 m, as the one at x 24 already does under
  transfer beam B: the shops' sprinkler heads and branches (PLU-05) are above them.
- A ceiling panel that a soil stack, waste stack or water riser of PLU-05 passes through is left
  out: the stack is boxed in there.
- The apartments' underfloor heating loops are laid round the stacks, opened to the nearest edge.
- An apartment's MVHR duct that a stack or riser now stands in is routed the other way round its
  corner: along y first, then x.
- On the office floors the north supply branches on grids 5 and 6 ran into the east core, which
  fills that bay, with a diffuser each in the stair and lobby: they stop short of the core wall
  and their diffusers serve the corridor instead.
- Each apartment's ventilation balances: MEC-04's supply valves were sized from the rooms and its
  extract valves from the bathroom and kitchen, and the two totals differed by up to 50 m³/h
  (checks/apartments.py). The smaller side is scaled up to the larger, so no flat runs at a
  pressure against its neighbours.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import re
from collections import defaultdict

import numpy as np
import shapely
from shapely.geometry import box

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.api.system
import ifcopenshell.util.element as U
import ifcopenshell.util.placement
import ifcopenshell.util.system

import consult as C
import coordinate
import kit
import s04_complete as M

CHECKPOINT = "MEC-05-coordinated"
PROJECT = HERE.parent.parent


def location(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)[:3, 3]


def build(model):
    types = {t.Name: t for t in model.by_type("IfcTypeProduct")}
    plumbing = coordinate.boxes(PROJECT / "harbour-plu/PLU-05-coordinated.ifc",
                                keep=lambda e: e.is_a("IfcPipeSegment") and e.Name.startswith(("Apartment ", "Stack ", "Downpipe ")))
    vertical = [b for b in plumbing if b[3][2] - b[2][2] > 3.0]               # the stacks and risers

    # 1. The shop ducts at x 4 and x 44 come down to 3.00 m.
    for duct in [d for d in model.by_type("IfcDuctSegment") if d.Name in ("Shop supply duct x 4", "Shop supply duct x 44")]:
        container, name, (x, y, z) = U.get_container(duct), duct.Name, location(duct)
        systems = [r.RelatingGroup for r in duct.HasAssignments if r.is_a("IfcRelAssignsToGroup")]
        ifcopenshell.api.root.remove_product(model, product=duct)
        new = C.segment(model, "IfcDuctSegment", types["SD-RECT-500x300"], container, (x, 1.5, 3.0), (x, 10.5, 3.0),
                        (0.6, 0.3), name)
        for s in systems:
            ifcopenshell.api.system.assign_system(model, products=[new], system=s)

    # 2. Ceiling panels a stack passes through are left out.
    mine = {g: (lo, hi) for g, _, lo, hi in coordinate.boxes(model, keep=lambda e: e.is_a("IfcSpaceHeater") or e.is_a("IfcDuctSegment"))}
    for panel in [p for p in model.by_type("IfcSpaceHeater") if "ceiling panel" in p.Name]:
        lo, hi = mine[panel.GlobalId]
        if coordinate.overlaps(lo, hi, vertical):
            ifcopenshell.api.root.remove_product(model, product=panel)

    # 3. Underfloor heating loops cut round the stacks.
    holes = shapely.union_all([box(lo[0] - 0.05, lo[1] - 0.05, hi[0] + 0.05, hi[1] + 0.05) for _, _, lo, hi in vertical])
    for loop in [p for p in model.by_type("IfcSpaceHeater") if "underfloor heating loop" in p.Name]:
        item = loop.Representation.Representations[0].Items[0]
        if item.is_a("IfcMappedItem"):
            continue
        outline = shapely.Polygon([tuple(p[:2]) for p in item.SweptArea.OuterCurve.Points.CoordList])
        if not outline.intersects(holes):
            continue
        # A loop is laid round a stack, not with a hole in it: open each hole to the loop's nearest edge.
        x0, y0, x1, y1 = outline.bounds
        slots = []
        for hole in getattr(holes, "geoms", [holes]):
            if not outline.intersects(hole):
                continue
            hx0, hy0, hx1, hy1 = hole.bounds
            reach = {(x0 - 1, hy0, hx1, hy1): hx0 - x0, (hx0, hy0, x1 + 1, hy1): x1 - hx1,
                     (hx0, y0 - 1, hx1, hy1): hy0 - y0, (hx0, hy0, hx1, y1 + 1): y1 - hy1}
            slots.append(box(*min(reach, key=reach.get)))
        cut = outline.difference(shapely.union_all(slots))
        cut = max(getattr(cut, "geoms", [cut]), key=lambda g: g.area)
        z = location(loop)[2]
        container, name = U.get_container(loop), loop.Name
        systems = [r.RelatingGroup for r in loop.HasAssignments if r.is_a("IfcRelAssignsToGroup")]
        ifcopenshell.api.root.remove_product(model, product=loop)
        new = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSpaceHeater", name=name)
        ifcopenshell.api.spatial.assign_container(model, products=[new], relating_structure=container)
        kit.place(model, new, 0.0, 0.0, z)
        ifcopenshell.api.geometry.assign_representation(model, product=new, representation=kit.extrusion(
            model, list(cut.exterior.coords)[:-1], 0.03))
        ifcopenshell.api.type.assign_type(model, related_objects=[new], relating_type=types["UFH-LOOP"])
        for s in systems:
            ifcopenshell.api.system.assign_system(model, products=[new], system=s)

    # 4. Apartment ducts a stack stands in: route the other way round the corner.
    for duct in [d for d in model.by_type("IfcDuctSegment") if d.Name.endswith("duct 1") and d.Name[:2] in ("04", "05")]:
        lo, hi = mine.get(duct.GlobalId, (None, None))
        twin = next((d for d in model.by_type("IfcDuctSegment") if d.Name == duct.Name[:-1] + "2"), None)
        clash = lo is not None and coordinate.overlaps(lo, hi, vertical)
        if twin is not None and not clash:
            tlo, thi = mine[twin.GlobalId]
            clash = coordinate.overlaps(tlo, thi, vertical)
        if not clash:
            continue
        start, corner = location(duct), location(twin) if twin is not None else None
        end = endpoint(twin) if twin is not None else endpoint(duct)
        container, base = U.get_container(duct), duct.Name[:-2]
        systems = [r.RelatingGroup for r in duct.HasAssignments if r.is_a("IfcRelAssignsToGroup")]
        size = (0.125,) if U.get_type(duct).Name == "SD-RD-125" else (0.16,)
        for d in (duct, twin):
            if d is not None:
                ifcopenshell.api.root.remove_product(model, product=d)
        bend = (start[0], end[1], start[2])
        parts = [C.segment(model, "IfcDuctSegment", types["SD-RD-125" if size == (0.125,) else "SD-RD-160"],
                           container, tuple(start), bend, size, f"{base} 1"),
                 C.segment(model, "IfcDuctSegment", types["SD-RD-125" if size == (0.125,) else "SD-RD-160"],
                           container, bend, tuple(end), size, f"{base} 2")]
        for s in systems:
            ifcopenshell.api.system.assign_system(model, products=parts, system=s)

    # 5. The north branches on grids 5 and 6 stop short of the east core's wall (grid C, 10.8 m), and
    #    their diffusers come with them. Each is shortened where it is, so its ports stay connected.
    end_y = 10.1
    for level in ("Level 1", "Level 2", "Level 3"):
        for grid in ("5", "6"):
            branch = next(d for d in model.by_type("IfcDuctSegment") if d.Name == f"{level} supply branch north {grid}")
            diffuser = next(d for d in model.by_type("IfcAirTerminal") if d.Name == f"{level} diffuser north {grid}")
            start, old_end = location(branch), endpoint(branch)
            solid = next(i for r in branch.Representation.Representations for i in r.Items
                         if i.is_a("IfcExtrudedAreaSolid"))
            solid.Depth = end_y - start[1]
            shift = end_y - old_end[1]
            for element in (diffuser,):
                matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
                matrix[1, 3] += shift
                ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=matrix, is_si=True)
            for element in (branch, diffuser):
                for port in ifcopenshell.util.system.get_ports(element):
                    matrix = ifcopenshell.util.placement.get_local_placement(port.ObjectPlacement)
                    if abs(matrix[1, 3] - old_end[1]) < 0.01:
                        matrix[1, 3] = end_y
                        ifcopenshell.api.geometry.edit_object_placement(model, product=port, matrix=matrix, is_si=True)

    # 6. Each apartment's four flows balance: the supply valves and the extract valves, the smaller
    #    side raised to the larger, and the intake and exhaust louvres set to that same flow, so
    #    the air drawn in and thrown out matches the air the rooms get and give.
    sides = defaultdict(lambda: ([], [], [], []))
    for terminal in model.by_type("IfcAirTerminal"):
        room = re.match(r"(0[45])\.(\d)\d supply valve", terminal.Name)
        flat = re.match(r"(0[45])\.0(\d) (bathroom|kitchen) extract valve", terminal.Name)
        louvre = re.match(r"(0[45]\.0\d) (intake|exhaust) louvre", terminal.Name)
        if room:
            sides[f"{room[1]}.0{room[2]}"][0].append(terminal)
        elif flat:
            sides[f"{flat[1]}.0{flat[2]}"][1].append(terminal)
        elif louvre:
            sides[louvre[1]][2 if louvre[2] == "intake" else 3].append(terminal)
    flow = lambda ts: sum(U.get_pset(t, "Pset_AirTerminalOccurrence", "AirFlowRate") for t in ts)
    for apartment, (supplies, extracts, intakes, exhausts) in sides.items():
        if not (supplies and extracts and len(intakes) == 1 and len(exhausts) == 1):
            raise ValueError(f"{apartment}: expected supply and extract valves and one louvre of each kind")
        target = max(flow(supplies), flow(extracts))
        for side in (supplies, extracts, intakes, exhausts):
            factor = target / flow(side)
            for terminal in side:
                pset = U.get_pset(terminal, "Pset_AirTerminalOccurrence")
                ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={
                    "AirFlowRate": round(pset["AirFlowRate"] * factor, 6)})
    return model


def endpoint(segment):
    """Where a straight segment made by consult.segment ends."""
    matrix = ifcopenshell.util.placement.get_local_placement(segment.ObjectPlacement)
    depth = segment.Representation.Representations[0].Items[0].Depth
    return matrix[:3, 3] + matrix[:3, 2] * depth
