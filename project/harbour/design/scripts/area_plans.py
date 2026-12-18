"""Chapter 56: Building A's area plans by DIN 277 usage group, and its gross floor area from the slabs.

    python area_plans.py ARC-16-areas.ifc area-plans.svg

For each storey: the spaces, coloured by their DIN 277 code, and the gross floor area (BGF) as the
outline of the storey's floor slab, walls and curtain walls with its holes filled, since BGF is
measured to the outside of the enclosing construction and includes shafts. Prints BGF, NRF and their ratio per storey and in total.
The roof isn't a floor, so it has no BGF; the basement's is the raft's outline.

Licence: GPL-3.0-or-later.
"""
import collections
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402
import shapely.geometry  # noqa: E402
import shapely.ops  # noqa: E402

import ifcopenshell  # noqa: E402
import ifcopenshell.geom  # noqa: E402
import ifcopenshell.util.classification as C  # noqa: E402
import ifcopenshell.util.element as U  # noqa: E402

INK, MUTED = "#1f1f1f", "#6b6b6b"
COLOURS = {"NUF 1": "#9ec5f4", "NUF 2": "#257de0", "NUF 4": "#e3c46a", "NUF 7": "#b9b9b9", "VF 9": "#f2a35e",
           "TF 8": "#d9d9d9"}
NAMES = {"NUF 1": "living", "NUF 2": "office work", "NUF 4": "storage and sales", "NUF 7": "other uses",
         "VF 9": "circulation", "TF 8": "plant"}
FLOORS = {"B1": "B1 raft", "Ground floor": "Ground floor slab"}         # else "<storey> slab"
SHOWN = ("Ground floor", "Level 1", "Level 5")

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def plan(element):
    geometry = ifcopenshell.geom.create_shape(settings, element).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in triangles if t.area > 1e-6])


def filled(shape):
    """The outline with its holes filled: openings and shafts are part of BGF."""
    return shapely.ops.unary_union([shapely.geometry.Polygon(p.exterior) for p in getattr(shape, "geoms", [shape])])


def din277(space):
    return next((r.Identification for r in C.get_references(space)
                 if C.get_classification(r).Name == "DIN 277"), "?")


building = next(b for b in model.by_type("IfcBuilding") if b.Name == "Building A")
rows, drawn = [], {}
storeys = [s for s in building.IsDecomposedBy[0].RelatedObjects if s.is_a("IfcBuildingStorey")]
for storey in sorted(storeys, key=lambda s: s.Elevation or 0):
    if storey.Name == "Roof":
        continue
    contents = U.get_decomposition(storey)
    slab_name = FLOORS.get(storey.Name, f"{storey.Name} slab")
    slab = next(e for e in contents if e.is_a("IfcSlab") and e.Name == slab_name)
    enclosing = [plan(e) for e in contents if e.Representation and (       # a curtain wall is its parts
        e.is_a("IfcWall") or (e.is_a("IfcMember") or e.is_a("IfcPlate")) and U.get_aggregate(e)
        and U.get_aggregate(e).is_a("IfcCurtainWall"))]
    floor = plan(slab)
    reach = floor.buffer(0.5)                                         # only where it encloses this floor
    outline = filled(shapely.ops.unary_union([floor] + [e.intersection(reach) for e in enclosing]))
    spaces = [(din277(s), s.Name, plan(s), U.get_pset(s, "Qto_SpaceBaseQuantities", "NetFloorArea") or 0.0)
              for s in contents if s.is_a("IfcSpace")]
    nrf = sum(a for *_, a in spaces)
    rows.append((storey.Name, outline.area, nrf))
    if storey.Name in SHOWN:
        drawn[storey.Name] = (outline, spaces, [plan(w) for w in contents if w.is_a("IfcWall")])

print(f"{'Storey':<14}{'BGF':>9}{'NRF':>9}{'NRF/BGF':>9}")
for name, bgf, nrf in rows:
    print(f"{name:<14}{bgf:9.1f}{nrf:9.1f}{nrf / bgf:9.0%}")
bgf, nrf = sum(r[1] for r in rows), sum(r[2] for r in rows)
print(f"{'Building A':<14}{bgf:9.1f}{nrf:9.1f}{nrf / bgf:9.0%}")

used = collections.OrderedDict()
figure, panels = plt.subplots(len(SHOWN), 1, figsize=(9, 3.1 * len(SHOWN)), layout="constrained")
for axes, name in zip(panels, SHOWN):
    outline, spaces, walls = drawn[name]
    for code, number, shape, area in spaces:
        used[code] = True
        for polygon in getattr(shape, "geoms", [shape]):
            axes.fill(*polygon.exterior.xy, color=COLOURS.get(code, "#ffffff"), linewidth=0)
        if area >= 20:
            centre = shape.representative_point()
            axes.text(centre.x, centre.y, f"{number}\n{area:.0f} m²", ha="center", va="center", fontsize=6.5,
                      color=INK)
    for wall in walls:
        for polygon in getattr(wall, "geoms", [wall]):
            axes.fill(*polygon.exterior.xy, color=INK, linewidth=0)
    for polygon in getattr(outline, "geoms", [outline]):
        axes.plot(*polygon.exterior.xy, color=MUTED, linewidth=0.8, linestyle=(0, (4, 2)))
    total = sum(a for *_, a in spaces)
    axes.set_title(f"{name}: BGF {outline.area:.0f} m² (dashed), NRF {total:.0f} m²", loc="left", fontsize=9,
                   color=INK)
    axes.set_aspect("equal")
    axes.axis("off")
handles = [plt.Rectangle((0, 0), 1, 1, color=COLOURS.get(c, "#ffffff")) for c in used]
panels[0].legend(handles, [f"{c}, {NAMES.get(c, '?')}" for c in used], loc="upper right", bbox_to_anchor=(1, 1.35),
                 ncols=len(used), fontsize=7, frameon=False)
figure.savefig(sys.argv[2], metadata={"Date": None})
print("drew", sys.argv[2])
