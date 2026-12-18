"""Find the openings in the scan, and compare them with the model's (Chapter 96).

On each outer face of the warehouse, the scan has no points where there's an opening. Finds those
gaps, sizes each from the points around it, and matches it to the model's opening in that face.

    python openings_from_scan.py RHQ-VMW-warehouse-scan.ply ARC-08-warehouse-existing.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np
import scipy.ndimage

import ifcopenshell
import ifcopenshell.geom

from compare_scan import NEAR, faces, read_ply

CELL = 0.2              # grid cell for finding gaps, in metres: about five points per cell
MIN_CELLS = 12          # smaller gaps are chance, not openings (about half a square metre)
STRIP = 0.6             # the share of a gap's width or height used to find its edges


def model_openings(model, normal, on):
    """The model's openings in one face: (start, end, bottom, top) along the face."""
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    axis = 0 if normal[0] == 0 else 1
    found = []
    for wall in model.by_type("IfcWall"):
        if not (wall.Name or "").startswith("Warehouse wall"):
            continue
        for rel in wall.HasOpenings:
            v = np.array(ifcopenshell.geom.create_shape(settings, rel.RelatedOpeningElement).geometry.verts).reshape(-1, 3)
            lo, hi = v.min(axis=0), v.max(axis=0)
            if lo[1 - axis] - NEAR <= on @ np.abs(normal) <= hi[1 - axis] + NEAR:     # it goes through this face
                found.append((lo[axis], hi[axis], lo[2], hi[2]))
    return sorted(found)


def scan_openings(points, normal, on, lo, hi):
    """Gaps in the scan on one face, each sized from the points beside, below and above it."""
    axis = 0 if normal[0] == 0 else 1
    distance = (points - on) @ normal
    face = points[np.abs(distance) < NEAR][:, [axis, 2]]
    origin = np.array([lo[axis], lo[2]])
    shape = np.ceil((np.array([hi[axis], hi[2]]) - origin) / CELL).astype(int)
    cells = np.floor((face - origin) / CELL).astype(int)
    keep = np.all((cells >= 0) & (cells < shape), axis=1)
    filled = np.zeros(shape, bool)
    filled[cells[keep, 0], cells[keep, 1]] = True
    labels, count = scipy.ndimage.label(~filled)
    found = []
    for index, cell_slice in enumerate(scipy.ndimage.find_objects(labels), start=1):
        if (labels[cell_slice] == index).sum() < MIN_CELLS:
            continue
        z_top = origin[1] + cell_slice[1].stop * CELL
        if z_top >= hi[2] - CELL:                               # open to the top: the gable's slope, not an opening
            continue
        # The gap's middle, then the nearest points either side of it and below and above it, along
        # strips through its middle three fifths: wide strips have many points, so their nearest are close.
        cu, cz = origin + (np.array(scipy.ndimage.center_of_mass(labels == index)) + 0.5) * CELL
        half_width = (cell_slice[0].stop - cell_slice[0].start) * CELL * STRIP / 2
        half_height = (cell_slice[1].stop - cell_slice[1].start) * CELL * STRIP / 2
        row = face[np.abs(face[:, 1] - cz) < half_height]
        column = face[np.abs(face[:, 0] - cu) < half_width]
        start, end = row[row[:, 0] < cu, 0].max(), row[row[:, 0] > cu, 0].min()
        bottom, top = column[column[:, 1] < cz, 1].max(), column[column[:, 1] > cz, 1].min()
        found.append((start, end, bottom, top))
    return sorted(found)


def main(ply, ifc):
    points = read_ply(ply)
    model = ifcopenshell.open(ifc)
    worst = 0.0
    for name, (normal, on, lo, hi) in faces(model).items():
        normal, on = np.array(normal, float), np.array(on, float)
        modelled = model_openings(model, normal, on)
        scanned = scan_openings(points, normal, on, lo, hi)
        print(f"{name}: {len(scanned)} openings in the scan, {len(modelled)} in the model")
        for s in scanned:
            m = min(modelled, key=lambda m: abs(m[0] - s[0]) + abs(m[2] - s[2]), default=None)
            if m is None or abs(m[0] - s[0]) > 0.5 or abs(m[2] - s[2]) > 0.5:
                print(f"  {s[0]:6.2f} to {s[1]:6.2f}, {s[2]:.2f} to {s[3]:.2f}: not in the model  <-- check")
                continue
            d = [(s[i] - m[i]) * 1000 for i in range(4)]
            worst = max(worst, *map(abs, d))
            print(f"  {s[0]:6.2f} to {s[1]:6.2f}, {s[2]:.2f} to {s[3]:.2f}: "
                  f"{s[1] - s[0]:.2f} x {s[3] - s[2]:.2f} m, the model's {m[1] - m[0]:.2f} x {m[3] - m[2]:.2f} m")
    print(f"Largest difference at an opening's edge: {worst:.0f} mm")


if __name__ == "__main__":
    main(*sys.argv[1:3])
