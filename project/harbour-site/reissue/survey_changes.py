"""Chapter 65: what changed between two issues of the surveyor's model, before you draw from it.

    python survey_changes.py ../SIT-01-survey.ifc SIT-01-survey-P02.ifc [changes.svg]

Matches elements by GlobalId, and by class and name where the GlobalIds don't match, because a
surveyor's software usually exports a fresh model with new ones. Then reports, per element, a
placement that moved, a property that changed and a body that's no longer the same, and for the
terrain, where the ground moved, by how much, and the volume between the two. With a third
argument, draws the ground's change in plan, with the buildings' outlines and the trees.

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

STEP, TOLERANCE = 0.5, 0.02          # the grid the ground is compared on, and the change that counts
old_path, new_path = sys.argv[1:3]
old, new = ifcopenshell.open(old_path), ifcopenshell.open(new_path)


def products(model):
    return [e for e in model.by_type("IfcProduct") if not e.is_a("IfcSite") and e.Representation]


by_id = {e.GlobalId: e for e in products(new)}
by_name = {(e.is_a(), e.Name): e for e in products(new)}
pairs, matched = [], {"GlobalId": 0, "class and name": 0}
for e in products(old):
    if e.GlobalId in by_id:
        pairs.append((e, by_id.pop(e.GlobalId)))
        matched["GlobalId"] += 1
    elif (e.is_a(), e.Name) in by_name:
        pairs.append((e, by_name[(e.is_a(), e.Name)]))
        matched["class and name"] += 1
    else:
        pairs.append((e, None))
seen = {n.id() for _, n in pairs if n}
added = [e for e in products(new) if e.id() not in seen]
print(f"Matched {sum(matched.values())} of {len(products(old))}: {matched['GlobalId']} by GlobalId, "
      f"{matched['class and name']} by class and name")
for e, n in pairs:
    if n is None:
        print(f"  removed  {e.is_a()} {e.Name}")
for n in added:
    print(f"  added    {n.is_a()} {n.Name}")


def tin(element):
    item = element.Representation.Representations[0].Items[0]
    xyz = np.array(item.Coordinates.CoordList) + P.get_local_placement(element.ObjectPlacement)[:3, 3]
    faces = np.array(item.CoordIndex) - 1
    return Triangulation(xyz[:, 0], xyz[:, 1], faces), xyz[:, 2]


ground = None
for e, n in pairs:
    if n is None:
        continue
    changes = []
    a, b = (P.get_local_placement(x.ObjectPlacement)[:3, 3] for x in (e, n))
    if np.linalg.norm(a - b) > 0.005:
        d = b - a
        changes.append(f"moved {np.linalg.norm(d):.2f} m (x {d[0]:+.2f}, y {d[1]:+.2f}, z {d[2]:+.2f})")
    pa, pb = U.get_psets(e), U.get_psets(n)
    for pset in sorted(set(pa) | set(pb)):
        va, vb = pa.get(pset, {}), pb.get(pset, {})
        for prop in sorted((set(va) | set(vb)) - {"id"}):
            if va.get(prop) != vb.get(prop):
                changes.append(f"{pset}.{prop} {va.get(prop)} -> {vb.get(prop)}")
    if U.get_predefined_type(e) == "TERRAIN":
        ground = (tin(e), tin(n))
    else:
        ia, ib = (x.Representation.Representations[0].Items[0] for x in (e, n))
        if ia.is_a() != ib.is_a() or str(ia.get_info(recursive=True, include_identifier=False)) != \
                str(ib.get_info(recursive=True, include_identifier=False)):
            changes.append("body changed")
    if changes:
        print(f"  {e.Name}: " + "; ".join(changes))

if ground:
    (ta, za), (tb, zb) = ground
    xs = np.arange(max(ta.x.min(), tb.x.min()), min(ta.x.max(), tb.x.max()), STEP) + STEP / 2
    ys = np.arange(max(ta.y.min(), tb.y.min()), min(ta.y.max(), tb.y.max()), STEP) + STEP / 2
    gx, gy = np.meshgrid(xs, ys)
    ha = LinearTriInterpolator(ta, za)(gx, gy)
    hb = LinearTriInterpolator(tb, zb)(gx, gy)
    diff = np.ma.filled(hb - ha, np.nan)
    moved = np.abs(diff) > TOLERANCE
    cell = STEP * STEP
    print(f"Ground: compared on a {STEP} m grid over {np.isfinite(diff).sum() * cell:,.0f} m²; "
          f"{moved.sum() * cell:,.1f} m² moved more than {TOLERANCE * 1000:.0f} mm")
    if moved.any():
        print(f"  from x {gx[moved].min():.1f} to {gx[moved].max():.1f}, y {gy[moved].min():.1f} to {gy[moved].max():.1f}; "
              f"lowest {np.nanmin(diff):+.3f} m, highest {np.nanmax(diff):+.3f} m")
        print(f"  volume between the two: {np.nansum(np.where(diff < 0, diff, 0)) * cell:+.1f} m³ lower, "
              f"{np.nansum(np.where(diff > 0, diff, 0)) * cell:+.1f} m³ higher")

if len(sys.argv) > 3 and ground:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "harbour" / "build"))
    import definitions as D

    INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
    cmap = LinearSegmentedColormap.from_list("change", ["#257de0", "#ffffff", "#ec4647"])
    limit = max(0.05, np.nanmax(np.abs(diff)))
    figure, ax = plt.subplots(figsize=(10, 5.2), layout="constrained")
    image = ax.pcolormesh(gx, gy, diff, cmap=cmap, norm=TwoSlopeNorm(0, -limit, limit), shading="nearest")
    ax.triplot(tb, color=GRID, linewidth=0.4, zorder=1)
    outlines = [("Building A", (0.0, 0.0), D.FOOTPRINT_A), ("Warehouse", D.ORIGIN_B, D.FOOTPRINT_B),
                ("Shed", (D.SHED[0], D.SHED[2]), (D.SHED[1] - D.SHED[0], D.SHED[3] - D.SHED[2]))]
    for name, (x, y), (w, h) in outlines:
        ax.add_patch(plt.Rectangle((x, y), w, h, fill=True, facecolor="white", edgecolor=INK, linewidth=1, zorder=2))
        ax.text(x + w / 2, y + h / 2, name, ha="center", va="center", fontsize=8, color=MUTED, zorder=3)
    for e, n in pairs:
        if n is not None and U.get_pset(e, "VMW_Tree"):
            a, b = (P.get_local_placement(x.ObjectPlacement)[:3, 3] for x in (e, n))
            ax.plot(*a[:2], "o", markerfacecolor="white", markeredgecolor=MUTED, markersize=7, zorder=4)
            ax.plot(*b[:2], "o", color=INK, markersize=4, zorder=5)
            label = e.Name.replace("Plane tree", "Tree")
            if np.linalg.norm(a - b) > 0.005:
                label += f", {np.linalg.norm(a - b):.2f} m east" if b[0] > a[0] else f", moved {np.linalg.norm(a - b):.2f} m"
            ax.annotate(label, b[:2], xytext=(6, -12), textcoords="offset points", fontsize=8, color=INK, zorder=5)
    ax.axhline(43, color=INK, linewidth=2)
    ax.text(ta.x.min() + 0.5, 43.6, "Quay wall", fontsize=8, color=MUTED)
    bar = figure.colorbar(image, ax=ax, shrink=0.7, label="P02 minus P01 (m)")
    bar.outline.set_visible(False)
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)", color=MUTED)
    ax.set_ylabel("y (m)", color=MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    for side in ax.spines.values():
        side.set_visible(False)
    figure.savefig(sys.argv[3], metadata={"Date": None})
    print("drew", sys.argv[3])
