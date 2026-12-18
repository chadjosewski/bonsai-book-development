"""Check every drainage pipe's fall from its geometry: soil, waste and rainwater, in any issue.

Chapter 76's check read the fall from each pipe's ports, which the first issues' branches had. The
construction issue's stacks, connections and collectors are drawn as straight segments without
ports, so this one takes each segment's two ends from its placement and its length: anything that
isn't vertical and falls less than 1 % is listed, and so is anything that rises in the direction the
water runs.

    python falls.py ../PLU-06-car-park-sprinklers.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.placement
import ifcopenshell.util.system as S

MINIMUM = 0.01

model = ifcopenshell.open(sys.argv[1])
checked = problems = 0
for system in model.by_type("IfcDistributionSystem"):
    if system.PredefinedType not in ("WASTEWATER", "RAINWATER"):
        continue
    for pipe in S.get_system_elements(system):
        if not pipe.is_a("IfcPipeSegment"):
            continue
        matrix = ifcopenshell.util.placement.get_local_placement(pipe.ObjectPlacement)
        start = matrix[:3, 3]
        end = start + matrix[:3, 2] * pipe.Representation.Representations[0].Items[0].Depth
        run, fall = np.hypot(*(end - start)[:2]), start[2] - end[2]
        if run < 0.05 or abs(fall) / run > 1.0:          # vertical, or a drop: no fall to check
            continue
        checked += 1
        if fall / run < MINIMUM - 1e-9:
            problems += 1
            print(f"{system.Name}: {pipe.Name} falls {fall / run:.2%} over {run:.1f} m")
print(f"{checked} sloping pipes, {problems} with less than {MINIMUM:.0%}")
