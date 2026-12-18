"""ARC, step 32: a services shaft for the office risers (Chapter 75.1; decided by Chad, 2026-12-17).

The mechanical engineer's construction issue found the office supply riser too small for every
floor's air: it needs 1400 x 500 mm, the extract riser as much, and both ran inside the west core's
lift shaft on the office floors and through the living rooms of apartments 04.05 and 05.05 above
the core, with nothing round them. Of the three places proposed for a shaft, the client chose the
one against the north façade just east of the west core: from the ground floor to the roof, inside
3.60 x 1.17 m, between the core's east wall and a new 250 mm concrete wall, the same CW-250 the
cores are built of, with the façade as its north side.

On every storey from the ground floor up, two new walls (south and east) enclose it; on levels 4
and 5, where the core has stopped, a third takes the core's east wall's place. Each floor slab, the
ground floor's included (the heating water comes up into the shaft from the basement), and the roof
slab get an opening for it. The rooms it takes floor from on each storey lose that area,
and are quantified again.

Licence: GPL-3.0-or-later.
"""
import ifc5d.qto
import ifcopenshell.api.geometry
import ifcopenshell.util.element
import shapely
from shapely.geometry import box

import definitions as D
import kit
import s04_cores as cores

CHECKPOINT = "ARC-32-riser-shaft"
WALL = D.thickness("CW-250")
X0 = D.GRID_X["3"] - WALL                  # the west core's east wall's outer face, x 15.75
X1 = X0 + WALL + 3.60 + WALL               # the new east wall's outer face
Y0 = 15.0                                  # the new south wall's outer face
Y1 = D.GRID_Y["D"] - D.thickness("EW-385")  # the north façade's inner face
INSIDE = box(X0 + WALL, Y0 + WALL, X1 - WALL, Y1)
OUTSIDE = box(X0, Y0, X1, Y1)


def build(model):
    names = [s.name for s in D.STOREYS_A]
    changed = []
    for index, spec in enumerate(D.STOREYS_A):
        if spec.name == "B1":
            continue
        container = kit.storey(model, spec.name)
        if spec.height is None:                                  # the roof: an opening in its slab
            host = cores._slab(model, spec)
            kit.void(model, host, list(INSIDE.exterior.coords)[:-1], spec.elevation - 0.5, spec.elevation + 0.1,
                     name="Riser shaft")
            continue
        above = D.STOREYS_A[index + 1]
        height = spec.height - D.thickness("RS-280" if above.height is None else "SL-250")
        south = kit.wall(model, "CW-250", container, (X0, Y0), (X1, Y0), height, name=f"{spec.name} riser shaft wall south")
        east = kit.wall(model, "CW-250", container, (X1, Y0), (X1, Y1), height, name=f"{spec.name} riser shaft wall east")
        walls = [south, east]
        if index > names.index(D.CORE_TOPS["West core"]):         # above the core: its own west wall
            walls.insert(0, kit.wall(model, "CW-250", container, (X0, Y1), (X0, Y0), height,
                                     name=f"{spec.name} riser shaft wall west"))
        for a, b in zip(walls, walls[1:]):
            kit.join(model, a, b)
        kit.regenerate(model, walls, height)
        kit.void(model, cores._slab(model, spec), list(INSIDE.exterior.coords)[:-1],
                 spec.elevation - 0.5, spec.elevation + 0.1, name="Riser shaft")

        for room in [s for s in ifcopenshell.util.element.get_decomposition(container) if s.is_a("IfcSpace")]:
            solid = room.Representation.Representations[0].Items[0]
            outline = shapely.Polygon(solid.SweptArea.OuterCurve.Points.CoordList)
            if not outline.intersects(OUTSIDE) or outline.intersection(OUTSIDE).area < 1e-6:
                continue
            rest = outline.difference(OUTSIDE)
            rest = shapely.geometry.polygon.orient(max(getattr(rest, "geoms", [rest]), key=lambda g: g.area).simplify(1e-6), 1.0)
            body = kit.extrusion(model, [(round(x, 6), round(y, 6)) for x, y in list(rest.exterior.coords)[:-1]],
                                 solid.Depth)
            old = room.Representation.Representations[0]
            ifcopenshell.api.geometry.unassign_representation(model, product=room, representation=old)
            ifcopenshell.api.geometry.remove_representation(model, representation=old)
            ifcopenshell.api.geometry.assign_representation(model, product=room, representation=body)
            changed.append(room)
            print(f"    {room.Name} {room.LongName}: {outline.area:.2f} -> {rest.area:.2f} m²")
    ifc5d.qto.edit_qtos(model, ifc5d.qto.quantify(model, set(changed), ifc5d.qto.rules["IFC4QtoBaseQuantities"]))
    return model
