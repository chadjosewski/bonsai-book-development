"""MEC, step 6: the office risers in their shaft, and the fast ducts resized (Chapter 75.1).

MEC-05's own checks (checks/airflow.py) found the supply riser carrying 14,250 m³/h at 9.9 m/s, and
nine more ducts faster than the limit; the risers stood in the west core's lift shaft and, above the
core, in two apartments' living rooms. The architect's ARC-32 gives them a shaft against the north
façade, east of the west core, from the ground floor to the roof (inside x 16.0-19.6, y 15.25-16.415).
This issue moves into it:

- The supply and extract risers, 1400 x 500 mm each, side by side, rising past the roof slab to
  ducts over the roof into AHU-01 from above.
- On each office floor, a 900 x 300 mm supply connector from the shaft, south through the meeting
  room's ceiling, west along the corridor and into the junction it fed before; and an extract
  connector into the extract main. The extract main had never reached its riser, and ran at the
  supply branches' height, through every north branch: it now reaches its riser, 320 mm lower,
  under the branches, with its grilles.
- The heating and chilled water risers, out of the lift shaft into the shaft's east end, with a
  branch to each floor's mains under every duct. The heating mains from the substation ran
  diagonally across the car park at the sprinklers' height; they now run square to the grid, along
  the south walkway and up grid line x 19, above the sprinkler pipework.
- The floors' heating and chilled water mains 100 mm higher, over the supply branches they ran
  through.
- The ceiling panels and the two apartments' heating loops where the shaft now stands, left out
  and cut back.
- The first two stretches of each floor's supply main widened to 700 and 600 mm, as the check
  proposed.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import box

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))
sys.path.insert(0, str(HERE))

import ifcopenshell
import ifcopenshell.api.classification
import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.system
import ifcopenshell.api.type
import ifcopenshell.util.element as U
import ifcopenshell.util.placement
import ifcopenshell.util.system

import consult as C
import s02_systems as S
import s04_complete as M
from s05_coordinated import endpoint, location

CHECKPOINT = "MEC-06-riser-shaft"
J = S.JUNCTION
SUPPLY_X, EXTRACT_X, RISER_Y = 16.8, 18.3, 16.05      # riser centres in the shaft
PIPES = {"Heating flow riser west": 19.05, "Heating return riser west": 19.16,      # either side of PLU-05's
         "Chilled flow riser": 19.27, "Chilled return riser": 19.55}                # kitchen waste stack 05, x 19.41
PIPE_Y = 15.5
EXTRACT_DROP = 0.32                                   # the extract main, under the supply branches
SHAFT = box(15.75, 15.0, 19.85, 16.415)              # ARC-32's shaft, walls included
ROOF_DUCT_Z = 24.0                                    # over the chiller (top 23.1) and AHU-01 (top 23.7)
WIDER = {"supply main 1": 0.7, "supply main 2": 0.6}  # m, from airflow.py at 5 m/s


def systems_of(element):
    return [r.RelatingGroup for r in element.HasAssignments if r.is_a("IfcRelAssignsToGroup")]


def remove(model, element):
    ifcopenshell.api.root.remove_product(model, product=element)


def duct_type(model, width, depth):
    """A rectangular duct type of this size, classified as the project's other rectangular ductwork."""
    name = f"SD-RECT-{width * 1000:.0f}x{depth * 1000:.0f}"
    found = [t for t in model.by_type("IfcDuctSegmentType") if t.Name == name]
    if found:
        return found[0]
    new = C.element_type(model, "IfcDuctSegmentType", name, "RIGIDSEGMENT")
    _, _, code, title = M.TYPES["SD-RECT-500x300"]
    uniclass = next(c for c in model.by_type("IfcClassification") if c.Name == "Uniclass")
    ifcopenshell.api.classification.add_reference(model, products=[new], identification=code, name=title,
                                                  classification=uniclass)
    return new


def resize(model, segment, width, depth):
    """A segment made by consult.segment, given a new rectangular section in place."""
    solid = segment.Representation.Representations[0].Items[0]
    solid.SweptArea.OuterCurve.Points.CoordList = [[-width / 2, -depth / 2], [width / 2, -depth / 2],
                                                   [width / 2, depth / 2], [-width / 2, depth / 2]]
    ifcopenshell.api.type.assign_type(model, related_objects=[segment], relating_type=duct_type(model, width, depth))


def build(model):
    types = {t.Name: t for t in model.by_type("IfcTypeProduct")}
    roof = C.storey(model, "Roof")
    by_name = lambda cls, name: next(e for e in model.by_type(cls) if e.Name == name)

    # 1. The risers: the old ones go, new ones in the shaft, up past the roof.
    risers = {}
    for name, x in (("Supply riser", SUPPLY_X), ("Extract riser", EXTRACT_X)):
        old = by_name("IfcDuctSegment", name)
        bottom, systems = location(old)[2], systems_of(old)
        remove(model, old)
        # consult.segment lays a vertical run's width along -y: (0.5, 1.4) is 1400 along x, 500 along y.
        new = C.segment(model, "IfcDuctSegment", duct_type(model, 1.4, 0.5), roof, (x, RISER_Y, bottom),
                        (x, RISER_Y, ROOF_DUCT_Z + 0.5), (0.5, 1.4), name)
        for s in systems:
            ifcopenshell.api.system.assign_system(model, products=[new], system=s)
        risers[name] = (new, systems)

    # Over the roof into the air handling unit, from above.
    for name, x, y, into_x in (("Supply", SUPPLY_X, 13.4, 14.0), ("Extract", EXTRACT_X, 12.2, 12.0)):
        riser, systems = risers[f"{name} riser"]
        z = ROOF_DUCT_Z + 0.25
        parts = [C.segment(model, "IfcDuctSegment", duct_type(model, 1.0, 0.5), roof, (x, RISER_Y - 0.25, z),
                           (x, y, z), (1.0, 0.5), f"{name} roof duct 1"),
                 C.segment(model, "IfcDuctSegment", duct_type(model, 1.0, 0.5), roof, (x, y, z), (into_x, y, z),
                           (1.0, 0.5), f"{name} roof duct 2"),
                 C.segment(model, "IfcDuctSegment", duct_type(model, 1.0, 0.5), roof, (into_x, y, z),
                           (into_x, y, 23.7), (0.5, 1.0), f"{name} roof duct 3")]
        for s in systems:
            ifcopenshell.api.system.assign_system(model, products=parts, system=s)

    # 2. Each office floor: supply connector, extract connector, the extract main's dip.
    supply_riser = risers["Supply riser"][0]
    for level in ("Level 1", "Level 2", "Level 3"):
        container = C.storey(model, level)
        z = M.STOREYS[level].elevation + M.STOREYS[level].height - 0.55
        old_takeoff = by_name("IfcDuctFitting", f"{level} supply takeoff")
        old_connector = by_name("IfcDuctSegment", f"{level} supply connector")
        supply = systems_of(old_connector)
        inlet = next(ifcopenshell.util.system.get_connected_port(p) for p in ifcopenshell.util.system.get_ports(old_connector)
                     if p.FlowDirection == "SOURCE")                       # the junction's port it fed
        remove(model, old_connector)
        remove(model, old_takeoff)

        takeoff = C.box(model, "IfcDuctFitting", types["DF-JUNCTION-500"], container, (SUPPLY_X, 15.5, z - 0.15),
                        (1.0, 0.6, 0.3), f"{level} supply takeoff")
        S.join(model, S.port(model, supply_riser, (SUPPLY_X, RISER_Y - 0.25, z), "SOURCE"),
               S.port(model, takeoff, (SUPPLY_X, RISER_Y - 0.25, z), "SINK"))
        # South from the shaft, a bend west along the corridor, a bend south into the old junction.
        runs = [((SUPPLY_X, 15.2, z), (SUPPLY_X, 9.8 + J, z)),
                ((SUPPLY_X - J, 9.8, z), (14.4 + J, 9.8, z)),
                ((14.4, 9.8 - J, z), (14.4, 8.0 + J, z))]
        corners = [(SUPPLY_X, 9.8), (14.4, 9.8)]
        upstream = S.port(model, takeoff, runs[0][0], "SOURCE")
        parts = [takeoff]
        for i, (a, b) in enumerate(runs, start=1):
            run = C.segment(model, "IfcDuctSegment", duct_type(model, 0.9, 0.3), container, a, b, (0.9, 0.3),
                            f"{level} supply connector {i}")
            S.join(model, upstream, S.port(model, run, a, "SINK"))
            out = S.port(model, run, b, "SOURCE")
            parts.append(run)
            if i < len(runs):
                cx, cy = corners[i - 1]
                bend = C.box(model, "IfcDuctFitting", types["DF-BEND-500"], container, (cx, cy, z - 0.15),
                             (0.9, 0.9, 0.3), f"{level} supply connector bend {i}")
                S.join(model, out, S.port(model, bend, b, "SINK"))
                upstream = S.port(model, bend, runs[i][0], "SOURCE")
                parts.append(bend)
            else:
                S.join(model, out, inlet)
        for s in supply:
            ifcopenshell.api.system.assign_system(model, products=parts, system=s)

        # The extract main, 320 mm lower, under the supply branches it used to cut through, and joined
        # to its riser; its grilles come down with it.
        east = by_name("IfcDuctSegment", f"{level} extract main")
        west = by_name("IfcDuctSegment", f"{level} extract main west")
        extract, kind = systems_of(east), U.get_type(east)
        x0, y = min(location(west)[0], endpoint(west)[0]), location(west)[1]
        x1 = max(location(east)[0], endpoint(east)[0])
        remove(model, east)
        remove(model, west)
        low = z - EXTRACT_DROP
        parts = [C.segment(model, "IfcDuctSegment", kind, container, (x0, y, low), (14.4, y, low), (0.5, 0.3),
                           f"{level} extract main west"),
                 C.segment(model, "IfcDuctSegment", kind, container, (14.4, y, low), (x1, y, low), (0.5, 0.3),
                           f"{level} extract main"),
                 C.segment(model, "IfcDuctSegment", duct_type(model, 0.6, 0.45), container, (18.7, RISER_Y - 0.25, low),
                           (18.7, y + 0.25, low), (0.6, 0.45), f"{level} extract connector")]   # beside branch north 1
        for s in extract:
            ifcopenshell.api.system.assign_system(model, products=parts, system=s)
        for grille in [t for t in model.by_type("IfcAirTerminal") if t.Name.startswith(f"{level} extract grille")]:
            matrix = ifcopenshell.util.placement.get_local_placement(grille.ObjectPlacement)
            matrix[2, 3] -= EXTRACT_DROP
            ifcopenshell.api.geometry.edit_object_placement(model, product=grille, matrix=matrix, is_si=True)

        # The supply main's first two stretches, wider.
        for suffix, width in WIDER.items():
            resize(model, by_name("IfcDuctSegment", f"{level} {suffix}"), width, 0.3)

    # The ceiling panels and heating loops the shaft now takes the place of.
    for heater in [h for h in model.by_type("IfcSpaceHeater") if "ceiling panel" in h.Name or "underfloor" in h.Name]:
        solid = heater.Representation.Representations[0].Items[0]
        if not solid.is_a("IfcExtrudedAreaSolid") or not solid.SweptArea.is_a("IfcArbitraryClosedProfileDef"):
            continue
        matrix = ifcopenshell.util.placement.get_local_placement(heater.ObjectPlacement)
        outline = shapely.affinity.translate(shapely.Polygon(solid.SweptArea.OuterCurve.Points.CoordList),
                                             matrix[0, 3], matrix[1, 3])
        if outline.intersection(SHAFT).area < 1e-6:
            continue
        if "ceiling panel" in heater.Name:
            remove(model, heater)
            continue
        rest = outline.difference(SHAFT)
        rest = max(getattr(rest, "geoms", [rest]), key=lambda g: g.area)
        solid.SweptArea.OuterCurve.Points.CoordList = [[round(px - matrix[0, 3], 6), round(py - matrix[1, 3], 6)]
                                                       for px, py in list(rest.exterior.coords)[:-1]]
        solid.SweptArea.OuterCurve.Segments = [model.createIfcLineIndex(list(range(1, len(rest.exterior.coords))) + [1])]

    # The floors' heating and chilled water mains ran at the supply branches' height: 100 mm up, over them.
    for main in [p for p in model.by_type("IfcPipeSegment")
                 if p.Name.endswith(("heating flow main", "heating return main", "chilled flow main", "chilled return main"))]:
        matrix = ifcopenshell.util.placement.get_local_placement(main.ObjectPlacement)
        matrix[2, 3] += 0.10
        ifcopenshell.api.geometry.edit_object_placement(model, product=main, matrix=matrix, is_si=True)

    # 3. The heating and chilled water risers into the shaft, with a branch to each floor's mains.
    for name, x in PIPES.items():
        old = by_name("IfcPipeSegment", name)
        bottom, top, systems, kind = location(old)[2], endpoint(old)[2], systems_of(old), U.get_type(old)
        container = U.get_container(old)
        remove(model, old)
        if name.startswith("Chilled"):
            bottom = M.STOREYS["Level 1"].elevation + M.STOREYS["Level 1"].height - 0.9
        else:                                          # where the main from the substation comes in
            bottom = -0.60 if "flow" in name else -0.35   # under and over the water mains at -0.5
        parts = [C.segment(model, "IfcPipeSegment", kind, container, (x, PIPE_Y, bottom), (x, PIPE_Y, top), (0.09,), name)]
        main_y = {"Heating flow": 7.2, "Heating return": 7.35, "Chilled flow": 7.5, "Chilled return": 7.65}[
            " ".join(name.split()[:2])]
        for level in ("Level 1", "Level 2", "Level 3"):
            zm = M.STOREYS[level].elevation + M.STOREYS[level].height - 0.35     # the mains' centre, raised
            zb = zm - 0.75                                                       # under every duct
            short = name.replace(" riser", "").replace(" west", "")
            parts += [C.segment(model, "IfcPipeSegment", kind, container, (x, PIPE_Y, zb), (x, main_y, zb), (0.09,),
                                f"{level} {short.lower()} branch"),
                      C.segment(model, "IfcPipeSegment", kind, container, (x, main_y, zb), (x, main_y, zm), (0.09,),
                                f"{level} {short.lower()} drop")]
        if name.startswith("Heating"):            # from the substation, square to the grid, over the sprinklers
            main = by_name("IfcPipeSegment", name.replace(" riser west", " from the substation"))
            remove(model, main)
            sx, zr = (43.6 if "flow" in name else 44.4), bottom
            route = [(sx, 2.5, -1.6), (sx, 2.5, zr), (x, 2.5, zr), (x, PIPE_Y, zr)]
            parts += [C.segment(model, "IfcPipeSegment", kind, container, a, b, (0.09,),
                                f"{name.replace(' riser west', ' from the substation')} {i}")
                      for i, (a, b) in enumerate(zip(route, route[1:]), start=1)]
        for s in systems:
            ifcopenshell.api.system.assign_system(model, products=parts, system=s)
    return model
