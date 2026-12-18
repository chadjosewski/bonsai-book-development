"""Count a model's curtain-wall parts by storey, type and job, and look for overlaps."""
import collections, itertools, sys
import ifcopenshell, ifcopenshell.geom, ifcopenshell.util.element as element
import numpy as np

model = ifcopenshell.open(sys.argv[1])
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

def box(part):
    v = np.array(ifcopenshell.geom.create_shape(settings, part).geometry.verts).reshape(-1, 3)
    return v.min(0), v.max(0)

for wall in model.by_type("IfcCurtainWall"):
    parts = element.get_decomposition(wall)
    count = collections.Counter()
    for p in parts:
        t = element.get_type(p)
        job = "transom" if "transom" in p.Name else p.is_a()[3:].lower()
        count[f"{t.Name} {t.PredefinedType} ({job})"] += 1
    boxes = [box(p) for p in parts]
    overlaps = sum(1 for (a0, a1), (b0, b1) in itertools.combinations(boxes, 2)
                   if (np.minimum(a1, b1) - np.maximum(a0, b0) > 0.001).all())
    print(f"{wall.Name}: {len(parts)} parts, {overlaps} overlapping")
    for k, n in sorted(count.items()):
        print(f"  {n:3} {k}")
