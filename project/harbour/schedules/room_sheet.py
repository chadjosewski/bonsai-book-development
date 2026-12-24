"""Chapter 64: a room data sheet, drawn from the model: the room in plan with its doors and windows,
and its data beside it.

    python room_sheet.py ARC-24-schedules.ifc 05.01 room-05.01.svg
    python room_sheet.py ARC-24-schedules.ifc all rooms/      # every room, and the daylight check

Everything on the sheet is read from the model: the space's quantities and classifications, the doors
and windows in the walls round it (found by plan geometry, within 0.4 m of its outline), and those
walls' types. A door whose Pset_DoorCommon has a GlazingAreaFraction, such as a balcony door, counts
towards the room's openings like a window. Prints the same data, for checking against the drawing.

Licence: GPL-3.0-or-later.
"""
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
import ifcopenshell.util.element as U  # noqa: E402

MIN_GLASS = 0.10  # LBO Baden-Württemberg § 34 (2): openings of at least a tenth of the floor area
INK, MUTED, ROOM, GLASS, DOOR = "#1f1f1f", "#6b6b6b", "#eef4fd", "#257de0", "#ec4647"
path, number, out = sys.argv[1:4]
model = ifcopenshell.open(path)
if number == "all":                          # one sheet per room, into the folder named by out
    import os
    import subprocess
    os.makedirs(out, exist_ok=True)
    for s in sorted(model.by_type("IfcSpace"), key=lambda s: s.Name):
        result = subprocess.run([sys.executable, __file__, path, s.Name, os.path.join(out, f"room-{s.Name}.svg")],
                                capture_output=True, text=True)
        lines = result.stdout.splitlines()
        field = {ln[:16].strip(): ln[16:] for ln in lines}
        ratio = float(field.get("Glass to floor", "nan%").rstrip("%")) / 100
        habitable = any(c in field.get("Classification", "") for c in ("NUF 1", "NUF 2"))
        verdict = ("ok" if ratio >= MIN_GLASS else "BELOW 1/10") if habitable else "not checked"
        print(f"{s.Name:<7}{(s.LongName or '')[:28]:<29}{ratio:>6.1%}  {verdict}")
    sys.exit()
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def plan(element):
    geometry = ifcopenshell.geom.create_shape(settings, element).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    triangles = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in triangles if t.area > 1e-6])


space = next(s for s in model.by_type("IfcSpace") if s.Name == number)
storey = U.get_container(space) or U.get_aggregate(space)
outline = plan(space)
near = outline.buffer(0.4)
contents = U.get_decomposition(storey)
walls = [(w, plan(w)) for w in contents if w.is_a("IfcWall") and w.Representation]
walls = [(w, p) for w, p in walls if p.intersects(near)]
openings = [(e, plan(e)) for e in contents if (e.is_a("IfcDoor") or e.is_a("IfcWindow")) and e.Representation]
openings = [(e, p) for e, p in openings if p.intersects(near)]
q = U.get_pset(space, "Qto_SpaceBaseQuantities")
codes = sorted(r.RelatingClassification.Identification for r in space.HasAssociations
               if r.is_a("IfcRelAssociatesClassification"))
doors = [e for e, _ in openings if e.is_a("IfcDoor")]
windows = [e for e, _ in openings if e.is_a("IfcWindow")]
# A glazed door, such as a balcony door, lights the room like a window, and its rough opening counts.
glazed = [d for d in doors if (U.get_pset(d, "Pset_DoorCommon", "GlazingAreaFraction") or 0) > 0]
glass = sum(e.OverallWidth * e.OverallHeight for e in windows + glazed)
# A curtain wall's glass isn't a window: its panels are IfcPlates, CURTAIN_PANEL, parts of the curtain wall.
panels = []
for e in contents:
    if e.is_a("IfcPlate") and U.get_predefined_type(e) == "CURTAIN_PANEL" and e.Representation:
        p = plan(e)
        if p.intersects(near):
            v = np.array(ifcopenshell.geom.create_shape(settings, e).geometry.verts).reshape(-1, 3)
            size = v.max(0) - v.min(0)
            panels.append((e, p, max(size[0], size[1]) * size[2]))
curtain = sum(a for *_, a in panels)
wall_types = {}
for w, _ in walls:
    t = U.get_type(w)
    wall_types[t.Name if t else "untyped"] = wall_types.get(t.Name if t else "untyped", 0) + 1
data = [
    ("Room", f"{space.Name}  {space.LongName or ''}"),
    ("Storey", storey.Name),
    ("Classification", ", ".join(codes) or "none"),
    ("Net floor area", f"{q['NetFloorArea']:.1f} m²"),
    ("Clear height", f"{q['Height']:.2f} m"),
    ("Volume", f"{q['NetVolume']:.0f} m³"),
    ("Perimeter", f"{q['GrossPerimeter']:.1f} m"),
    ("Doors", ", ".join(sorted(f"{d.Tag or d.Name} ({U.get_type(d).Name if U.get_type(d) else '?'})" for d in doors)) or "none"),
    ("Windows", f"{len(windows)}" + (f" and {len(glazed)} glazed door" + "s" * (len(glazed) > 1) if glazed else "")
     + f", {glass:.1f} m² of opening"),
    ("Curtain wall", f"{len(panels)} panels, {curtain:.1f} m² of glass" if panels else "none"),
    ("Glass to floor", f"{(glass + curtain) / q['NetFloorArea']:.1%}"),
    ("Walls round it", ", ".join(f"{n} × {t}" for t, n in sorted(wall_types.items()))),
]
for label, value in data:
    print(f"{label:<16}{value}")

figure, (drawing, table) = plt.subplots(1, 2, figsize=(10, 4.6), width_ratios=[1.25, 1], layout="constrained")
for polygon in getattr(outline, "geoms", [outline]):
    drawing.fill(*polygon.exterior.xy, color=ROOM, linewidth=0)
frame = outline.buffer(0.6, join_style=2)                       # walls only where they bound the room
for _, p in walls:
    p = p.intersection(frame)
    for polygon in getattr(p, "geoms", [p]):
        if polygon.geom_type != "Polygon":
            continue
        drawing.fill(*polygon.exterior.xy, color=INK, linewidth=0)
for e, p, _ in panels:
    for polygon in getattr(p, "geoms", [p]):
        drawing.fill(*polygon.exterior.xy, color=GLASS, linewidth=0)
for e, p in openings:
    for polygon in getattr(p, "geoms", [p]):
        drawing.fill(*polygon.exterior.xy, color=DOOR if e.is_a("IfcDoor") else GLASS, linewidth=0)
    c = p.centroid
    label = e.Tag or ""
    if label:
        drawing.annotate(label, (c.x, c.y), xytext=(4, 4), textcoords="offset points", fontsize=6.5, color=MUTED)
centre = outline.representative_point()
drawing.text(centre.x, centre.y, f"{space.Name}\n{q['NetFloorArea']:.1f} m²", ha="center", va="center", fontsize=9,
             color=INK)
drawing.set_aspect("equal")
drawing.axis("off")
table.axis("off")
for i, (label, value) in enumerate(data):
    y = 1 - i * 0.085
    table.text(0, y, label, fontsize=8, color=MUTED, va="top", transform=table.transAxes)
    table.text(0.33, y, value, fontsize=8, color=INK, va="top", wrap=True, transform=table.transAxes)
figure.suptitle(f"Room data sheet: {space.Name} {space.LongName or ''}", x=0.01, ha="left", fontsize=11, color=INK)
figure.savefig(out, metadata={"Date": None})
print("drew", out)
