"""Check the electrical distribution as a tree: every board fed by exactly one sub-main from the
board above it, every circuit with one board and one breaker, every fire alarm loop on its panel, and each board's connected lighting
load, with the voltage drop on each lighting and emergency circuit as Chapter 77 estimated it.

    python distribution.py ../ELE-05-riser-shaft.ifc

Licence: GPL-3.0-or-later.
"""
import sys
from collections import Counter, defaultdict

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P
import ifcopenshell.util.system as S

RHO, VOLTS = 0.0225, 230.0          # copper, warm, ohm mm²/m; single-phase

model = ifcopenshell.open(sys.argv[1])
circuits = model.by_type("IfcDistributionCircuit")
boards = {b.Name: b for b in model.by_type("IfcElectricDistributionBoard")}

# 1. Every circuit: its board, by name and by membership, and one breaker.
fed_by = defaultdict(list)
problems = []
for circuit in circuits:
    data = U.get_pset(circuit, "KMU_Circuit") or {}
    members = S.get_system_elements(circuit)
    if circuit.Name.startswith("Fire alarm loop"):          # a loop from the fire alarm panel, not a board
        if not any(e.is_a("IfcUnitaryControlElement") for e in members):
            problems.append(f"{circuit.Name}: not connected to the fire alarm panel")
        continue
    in_circuit = [e.Name for e in members if e.is_a("IfcElectricDistributionBoard")]
    breakers = [e for e in members if e.is_a("IfcProtectiveDevice")]
    if data.get("Board") not in boards:
        problems.append(f"{circuit.Name}: board {data.get('Board')!r} isn't in the model")
    if len(breakers) != 1:
        problems.append(f"{circuit.Name}: {len(breakers)} breakers")
    if circuit.Name.startswith("Sub-main"):
        fed = [n for n in in_circuit if n != data.get("Board")]
        if not fed:
            problems.append(f"{circuit.Name}: feeds no board but its own")
        for name in fed:
            fed_by[name].append(circuit.Name)

# 2. Every board but the main switchboard fed by one sub-main.
for name in sorted(boards):
    if name.startswith("MSB"):
        continue
    if len(fed_by[name]) != 1:
        problems.append(f"{name}: fed by {len(fed_by[name])} sub-mains {fed_by[name]}")

print(f"{len(circuits)} circuits on {len(boards)} boards; {len(problems)} problems")
for line in problems:
    print("  " + line)

# 3. Lighting and emergency circuits: load, share of the breaker, voltage drop, by board.
load, worst = Counter(), []
for circuit in circuits:
    fittings = [e for e in S.get_system_elements(circuit) if e.is_a("IfcLightFixture")]
    if not fittings:
        continue
    data = U.get_pset(circuit, "KMU_Circuit")
    board = boards[data["Board"]]
    watts = sum(U.get_pset(f, "Pset_LightFixtureTypeCommon", "TotalWattage") or 0 for f in fittings)
    load[board.Name] += watts
    bx, by, _ = P.get_local_placement(board.ObjectPlacement)[:3, 3]
    run = max(abs(P.get_local_placement(f.ObjectPlacement)[0, 3] - bx) + abs(P.get_local_placement(f.ObjectPlacement)[1, 3] - by)
              for f in fittings) + 6.0
    current = watts / VOLTS
    drop = 2 * run * current * RHO / data["CableCrossSection"] / VOLTS
    worst.append((drop, circuit.Name, len(fittings), watts, current / data["RatedCurrent"], run))

worst.sort(reverse=True)
print(f"\n{len(worst)} lighting and emergency circuits; the longest voltage drops:")
for drop, name, n, watts, share, run in worst[:3]:
    print(f"  {name:<44}{n:>3} fittings {watts:>5.0f} W {share:>4.0%} of breaker {run:>5.1f} m  {drop:.2%}")
over = [w for w in worst if w[0] > 0.03 or w[4] > 0.8]
print(f"{len(over)} over 3 % or 80 % of the breaker")
print("\nLighting load by board:", ", ".join(f"{b} {w / 1000:.1f} kW" for b, w in load.most_common(4)), "…")
