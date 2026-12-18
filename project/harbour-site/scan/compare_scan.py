"""Scan against model: how far each warehouse wall's face is from where the model has it (Chapter 96).

Fits a plane to the scan's points on each outer face of the warehouse, and reports how far the
fitted face is from the modelled one at the bottom and the top, outward positive.

    python compare_scan.py RHQ-VMW-warehouse-scan.ply ARC-08-warehouse-existing.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.geom

TOLERANCE = 0.020           # what the design team asks to hear about, in metres
NEAR = 0.15                 # points this close to a modelled face belong to it


def read_ply(path):
    with open(path, "rb") as stream:
        count = 0
        while (line := stream.readline().decode("ascii").strip()) != "end_header":
            if line.startswith("element vertex"):
                count = int(line.split()[-1])
        return np.frombuffer(stream.read(count * 12), dtype="<f4").reshape(-1, 3).astype(float)


def faces(model):
    """Each outer face of the warehouse: its outward normal, a point on it, and its extent."""
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    verts = np.vstack([np.array(ifcopenshell.geom.create_shape(settings, w).geometry.verts).reshape(-1, 3)
                       for w in model.by_type("IfcWall") if (w.Name or "").startswith("Warehouse wall")])
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    return {"south": ((0, -1, 0), (0, lo[1], 0), lo, hi), "north": ((0, 1, 0), (0, hi[1], 0), lo, hi),
            "west": ((-1, 0, 0), (lo[0], 0, 0), lo, hi), "east": ((1, 0, 0), (hi[0], 0, 0), lo, hi)}


def main(ply, ifc):
    points = read_ply(ply)
    model = ifcopenshell.open(ifc)
    print(f"{len(points):,} points")
    for name, (normal, on, lo, hi) in faces(model).items():
        normal, on = np.array(normal, float), np.array(on, float)
        distance = (points - on) @ normal                       # outward from the modelled face
        axis = 0 if normal[0] == 0 else 1                      # the horizontal direction along the face
        inside = (points[:, axis] > lo[axis] + NEAR) & (points[:, axis] < hi[axis] - NEAR)   # clear of the corners
        mine = points[(np.abs(distance) < NEAR) & inside]
        # Least squares: the face's distance from the model as a + b·z + c·(position along it).
        along = mine[:, axis]
        design = np.column_stack([np.ones(len(mine)), mine[:, 2], along - along.mean()])
        (a, b, c), *_ = np.linalg.lstsq(design, (mine - on) @ normal, rcond=None)
        residual = np.std((mine - on) @ normal - design @ np.array([a, b, c]))
        bottom, top = a + b * mine[:, 2].min(), a + b * mine[:, 2].max()
        flag = "  <-- check" if max(abs(bottom), abs(top)) > TOLERANCE else ""
        print(f"{name:<6} {len(mine):>6} points: {bottom * 1000:+5.0f} mm at the bottom, {top * 1000:+5.0f} mm at "
              f"{mine[:, 2].max():.1f} m; lean {b * 1000:+.1f} mm/m; scatter {residual * 1000:.1f} mm{flag}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
