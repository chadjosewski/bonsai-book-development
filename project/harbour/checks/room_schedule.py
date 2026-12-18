"""Check an issued room schedule against the issued model (Chapter 77.2).

Rebuilds every row from the model: one row per apartment (its IfcZone, the rooms' net areas summed
unrounded and rounded once) and one per other space. Then compares row by row with the schedule. It
stops on the faults that would make the comparison meaningless, before comparing any total:
- a space with no NetFloorArea (unknown is not zero),
- a room in more than one apartment (it would be counted twice),
- a schedule row number that appears twice,
and reports rows in the model and not in the schedule, rows in the schedule and not in the model,
and every area that differs at the schedule's precision.

    python room_schedule.py ../ARC-33-construction-issue.ifc ../schedules/room-schedule.ods
    python room_schedule.py ../ARC-33-construction-issue.ifc ../schedules/room-schedule.ods --drop 04.54

--drop removes one space's NetFloorArea in memory, to see the check fail as it should.

Licence: GPL-3.0-or-later.
"""
import argparse
import collections
import sys

import ifcopenshell
import ifcopenshell.util.element as U
import pandas


def expected_rows(model):
    def area(space):
        value = U.get_pset(space, "Qto_SpaceBaseQuantities", "NetFloorArea")
        if value is None:
            raise SystemExit(f"FAIL  {space.Name} {space.LongName}: no NetFloorArea. Unknown, not zero: stopped.")
        return value

    rows, members = {}, collections.Counter()
    zones = [z for z in model.by_type("IfcZone") if "apartment" in (z.LongName or "")]
    for zone in zones:
        rooms = [o for rel in zone.IsGroupedBy for o in rel.RelatedObjects if o.is_a("IfcSpace")]
        members.update(rooms)
        rows[zone.Name] = (f"{len(rooms)} rooms", sum(area(r) for r in rooms))
    twice = [s.Name for s, n in members.items() if n > 1]
    if twice:
        raise SystemExit(f"FAIL  in more than one apartment: {', '.join(sorted(twice))}: stopped.")
    for space in model.by_type("IfcSpace"):
        if space not in members:
            rows[space.Name] = (space.LongName, area(space))
    return rows, len(zones), len(members)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("schedule")
    parser.add_argument("--drop", help="a space whose NetFloorArea to remove, in memory")
    args = parser.parse_args()
    model = ifcopenshell.open(args.model)
    if args.drop:
        space = next(s for s in model.by_type("IfcSpace") if s.Name == args.drop)
        qto = model.by_id(U.get_pset(space, "Qto_SpaceBaseQuantities")["id"])
        qto.Quantities = [q for q in qto.Quantities if q.Name != "NetFloorArea"]
    rows, zones, rooms = expected_rows(model)

    table = pandas.read_excel(args.schedule, engine="odf", dtype=str)
    table = table[table["Room"].notna() & (table["Room"].str.strip() != "")]   # continuation rows have no room
    duplicates = table["Room"][table["Room"].duplicated()].tolist()
    if duplicates:
        raise SystemExit(f"FAIL  schedule rows twice: {', '.join(duplicates)}: stopped.")
    printed = {r["Room"]: float(r["Area (m²)"]) for _, r in table.iterrows()}

    problems = []
    for name in sorted(set(rows) - set(printed)):
        problems.append(f"in the model, not the schedule: {name}")
    for name in sorted(set(printed) - set(rows)):
        problems.append(f"in the schedule, not the model: {name}")
    for name in sorted(set(rows) & set(printed)):
        if round(rows[name][1], 1) != printed[name]:
            problems.append(f"{name}: model {rows[name][1]:.4f} m² ({round(rows[name][1], 1)}), schedule {printed[name]}")
    print(f"{len(rows)} rows from the model: {zones} apartments of {rooms} rooms, {len(rows) - zones} other spaces; "
          f"{len(printed)} rows in the schedule")
    for problem in problems:
        print(f"FAIL  {problem}")
    print("PASS  every row matches" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
