"""MBR-CIV: the Moorbrück gas plant's civil works, kept simple (BRIEF.md § 5 and § 8, Chapter 103).

The gravel pad, the ring road and the gate, pad footings under the rack's columns, a foundation
block under every item of equipment that stands on the pad, the fence, the compressor shelter's roof
on four columns, and the control room and electrical building as a plain block.

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell.api.aggregate
import ifcopenshell.api.root

import definitions as D
import plant as P

CHECKPOINT = "MBR-CIV"


def block(model, ifc_class, name, container, predefined, centre, size, material, type_=None):
    e = P.element(model, ifc_class, name, container, predefined, type_)
    P.place(model, e, centre)
    P.represent(model, e, [P.cuboid(model, (0, 0, 0), size)])
    P.assign_material(model, [e], material)
    return e


def build(model=None):
    model = P.new_model("Moorbrück gas plant: civil works", "Civil (MBR-CIV)")
    roads = P.area(model, "Buildings and roads")
    gravel = P.material(model, "Gravel", "gravel")
    asphalt = P.material(model, "Asphalt", "asphalt")
    concrete = P.material(model, "Concrete C30/37", "concrete")
    steel = P.material(model, "Steel, galvanised", "steel")
    w, d = D.FENCE
    block(model, "IfcSlab", "Gravel pad", roads, "PAVING", (w / 2, d / 2, -0.3), (w, d, 0.3), gravel)
    for i, (x0, y0, x1, y1) in enumerate(D.ROADS, start=1):
        block(model, "IfcPavement", f"Ring road {i}", roads, "FLEXIBLE", ((x0 + x1) / 2, (y0 + y1) / 2, -0.05),
              (x1 - x0, y1 - y0, 0.05), asphalt)
    gate = (24.0, 30.0)
    for name, (cx, cy, sx, sy) in {"south, west of the gate": (gate[0] / 2, 0, gate[0], 0.05),
                                   "south, east of the gate": ((gate[1] + w) / 2, 0, w - gate[1], 0.05),
                                   "north": (w / 2, d, w, 0.05), "west": (0, d / 2, 0.05, d), "east": (w, d / 2, 0.05, d)}.items():
        block(model, "IfcRailing", f"Fence, {name}", roads, "FENCE", (cx, cy, 0.0), (sx, sy, 2.4), steel)
    rack = P.area(model, "Pipe rack")
    for i, x in enumerate(np.arange(D.RACK_X[0], D.RACK_X[1] + 0.01, D.RACK_BAY), start=1):
        for side, y in (("S", D.RACK_Y[0]), ("N", D.RACK_Y[1])):
            block(model, "IfcFooting", f"Rack frame {i} footing {side}", rack, "PAD_FOOTING", (x, y, -1.2), (1.4, 1.4, 1.2), concrete)
    for e in D.EQUIPMENT:
        if e.tag in ("V-801", "FL-701") or e.ifc_class == "IfcPipeFitting":
            if e.tag == "FL-701":
                block(model, "IfcFooting", "FL-701 stack foundation", P.area(model, "Relief"), "PAD_FOOTING",
                      (e.at[0], e.at[1], -2.0), (4.0, 4.0, 2.0), concrete)
            continue
        if e.shape in ("hvessel",):   # a footing under each saddle
            for n, f in ((1, -0.25), (2, 0.25)):
                block(model, "IfcFooting", f"{e.tag} saddle footing {n}", P.area(model, P.AREA_OF[e.tag]), "PAD_FOOTING",
                      (e.at[0] + f * e.size[1], e.at[1], -0.5), (1.0, e.size[0] * 0.9, 0.5), concrete)
            continue
        elif e.shape in ("vvessel", "tank"):
            size = (e.size[0] + 0.6, e.size[0] + 0.6, 0.5)
        else:
            size = (e.size[0] + 0.4, e.size[1] + 0.4, 0.5)
        block(model, "IfcFooting", f"{e.tag} foundation", P.area(model, P.AREA_OF[e.tag]), "PAD_FOOTING",
              (e.at[0], e.at[1], -0.5), size, concrete)
    x0, y0, x1, y1, roof = D.SHELTER
    shelter = P.area(model, "Compression")
    for i, (x, y) in enumerate([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], start=1):
        block(model, "IfcColumn", f"Compressor shelter column {i}", shelter, "COLUMN", (x, y, 0.0), (0.3, 0.3, roof - 0.2), steel)
    block(model, "IfcSlab", "Compressor shelter roof", shelter, "ROOF", ((x0 + x1) / 2, (y0 + y1) / 2, roof - 0.2),
          (x1 - x0, y1 - y0, 0.2), steel)
    site = model.by_type("IfcSite")[0]
    building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name="Control room and electrical building")
    ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
    P.place(model, building)
    storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name="Ground floor")
    storey.Elevation = 0.0
    ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)
    P.place(model, storey)
    bx0, by0, bx1, by1 = D.CONTROL_ROOM
    for name, (cx, cy, sx, sy) in {"south": ((bx0 + bx1) / 2, by0 + 0.15, bx1 - bx0, 0.3),
                                   "north": ((bx0 + bx1) / 2, by1 - 0.15, bx1 - bx0, 0.3),
                                   "west": (bx0 + 0.15, (by0 + by1) / 2, 0.3, by1 - by0 - 0.6),
                                   "east": (bx1 - 0.15, (by0 + by1) / 2, 0.3, by1 - by0 - 0.6)}.items():
        block(model, "IfcWall", f"Control room wall {name}", storey, "SOLIDWALL", (cx, cy, 0.0), (sx, sy, 4.0), concrete)
    block(model, "IfcSlab", "Control room roof", storey, "ROOF", ((bx0 + bx1) / 2, (by0 + by1) / 2, 4.0),
          (bx1 - bx0, by1 - by0, 0.25), concrete)
    block(model, "IfcSlab", "Control room floor", storey, "FLOOR", ((bx0 + bx1) / 2, (by0 + by1) / 2, -0.25),
          (bx1 - bx0, by1 - by0, 0.25), concrete)
    return model
