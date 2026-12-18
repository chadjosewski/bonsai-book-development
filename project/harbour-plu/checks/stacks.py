"""Chapter 76's stack check, for the apartments' stacks: the discharge units each stack carries and
its waste water flow, Qww = K √ΣDU, and the same for everything the soil collector takes to the
sewer.

Chapter 76 walked the ports from each core stack to its fixtures. The apartments' stacks have no
ports, so this check goes by the plumbing engineer's naming instead: stack NN serves apartment NN
on both floors, 04.NN and 05.NN; the soil stack its WC, basin and shower, the kitchen waste stack
its sink.

    python stacks.py ../PLU-06-car-park-sprinklers.ifc

Licence: GPL-3.0-or-later.
"""
import re
import sys
from collections import defaultdict

import ifcopenshell
import ifcopenshell.util.element as U

K = 0.5   # frequency factor, DIN EN 12056-2: 0.5 for dwellings and offices

model = ifcopenshell.open(sys.argv[1])
units, count = defaultdict(float), defaultdict(int)
total = 0.0
for fixture in model.by_type("IfcSanitaryTerminal"):
    du = U.get_pset(fixture, "KMU_Drainage", "DischargeUnits") or 0
    total += du
    flat = re.match(r"0[45]\.0(\d) (.+)", fixture.Name)
    if flat:
        stack = f"{'kitchen waste' if flat[2] == 'kitchen sink' else 'soil'} stack 0{flat[1]}"
        units[stack] += du
        count[stack] += 1

print(f"{'Stack':<26}{'Fixtures':>9}{'ΣDU':>7}{'Qww l/s':>9}")
for stack in sorted(units, key=lambda s: (s[-2:], s)):
    print(f"{stack:<26}{count[stack]:>9}{units[stack]:>7.1f}{K * units[stack] ** 0.5:>9.2f}")
print(f"{'All fixtures, to the sewer':<26}{len(model.by_type('IfcSanitaryTerminal')):>9}{total:>7.1f}{K * total ** 0.5:>9.2f}")
