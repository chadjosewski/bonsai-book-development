"""Chapter 96: how many of the scan's points do the two checks need? Thins the scan at random and
runs the wall check and the opening check on what's left.

    python thin_scan.py RHQ-VMW-warehouse-scan.ply ARC-08-warehouse-existing.ifc

For each share of the points kept: the south wall's offset and the east gable's lean, as
compare_scan.py fits them; how many of the model's openings the opening search finds, how many
gaps it reports that aren't openings, and the largest error at a found opening's edge: first with
the search's grid as it is, 0.2 m, then with the grid widened to keep about five points per cell.

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np

import ifcopenshell

from compare_scan import NEAR, faces, read_ply
import openings_from_scan as O
from openings_from_scan import model_openings, scan_openings

SHARES = (1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01)


def fit(points, normal, on, lo, hi):
    """compare_scan.py's plane fit: (offset at the bottom, lean per metre, scatter), in mm."""
    axis = 0 if normal[0] == 0 else 1
    distance = (points - on) @ normal
    inside = (points[:, axis] > lo[axis] + NEAR) & (points[:, axis] < hi[axis] - NEAR)
    mine = points[(np.abs(distance) < NEAR) & inside]
    design = np.column_stack([np.ones(len(mine)), mine[:, 2], mine[:, axis] - mine[:, axis].mean()])
    (a, b, c), *_ = np.linalg.lstsq(design, (mine - on) @ normal, rcond=None)
    scatter = np.std((mine - on) @ normal - design @ np.array([a, b, c]))
    return (a + b * mine[:, 2].min()) * 1000, b * 1000, scatter * 1000


ply, ifc = sys.argv[1:3]
everything = read_ply(ply)
model = ifcopenshell.open(ifc)
walls = {name: (np.array(n, float), np.array(o, float), lo, hi) for name, (n, o, lo, hi) in faces(model).items()}
expected = {name: model_openings(model, n, o) for name, (n, o, lo, hi) in walls.items()}
print(f"{'':>15}{'Walls':^23}{'Openings, 0.2 m grid':^26}{'Openings, widened grid':^32}")
print(f"{'Kept':>6}{'Points':>9}{'South (mm)':>12}{'East lean':>11}{'Found':>8}{'False':>7}{'Edge mm':>9}"
      f"{'Grid':>8}{'Found':>8}{'False':>7}{'Edge mm':>9}")
rng = np.random.default_rng(1928)
for share in SHARES:
    points = everything[rng.random(len(everything)) < share] if share < 1 else everything
    south, _, _ = fit(points, *walls["south"])
    _, lean, _ = fit(points, *walls["east"])
    results = []
    for cell in (0.2, 0.2 / share ** 0.5):
        O.CELL, O.MIN_CELLS = cell, max(4, round(12 * (0.2 / cell) ** 2))   # keep the smallest gap about 0.5 m²
        found = false = 0
        worst = 0.0
        for name, wall in walls.items():
            unmatched = list(expected[name])
            for s in scan_openings(points, *wall):
                m = min(unmatched, key=lambda m: abs(m[0] - s[0]) + abs(m[2] - s[2]), default=None)
                if m is None or abs(m[0] - s[0]) > 0.5 or abs(m[2] - s[2]) > 0.5:
                    false += 1
                else:
                    unmatched.remove(m)
                    found += 1
                    worst = max(worst, *(abs(s[i] - m[i]) * 1000 for i in range(4)))
        results.append((found, false, worst, cell))
    total = sum(len(v) for v in expected.values())
    (f1, x1, w1, _), (f2, x2, w2, cell) = results
    edge1 = f"{w1:.0f}" if f1 else "-"
    edge2 = f"{w2:.0f}" if f2 else "-"
    print(f"{share:>6.0%}{len(points):>9,}{south:>+12.1f}{lean:>+11.2f}{f'{f1}/{total}':>8}{x1:>7}{edge1:>9}"
          f"{cell:>7.2f}m{f'{f2}/{total}':>8}{x2:>7}{edge2:>9}")
