"""Check an issued room schedule against the issued model (Chapter 77.2).

Rebuilds every row from the model: one row per apartment (its IfcZone, the rooms' net areas summed
unrounded and rounded once) and one per other space. Then compares row by row with the schedule. It
stops on the faults that would make the comparison meaningless, before comparing any total:
- a space with no NetFloorArea (unknown is not zero),
- a room in more than one apartment (it would be counted twice),
- a schedule row number that appears twice,
- a room number used by two rows of the model (one would hide the other),
and reports rows in the model and not in the schedule, rows in the schedule and not in the model,
and every field that differs: the use, the DIN 277 and Uniclass codes, the area at the schedule's
precision, and "Counted" (a parking bay's area is already in its car park's: "in U1.07").

    python room_schedule.py ../ARC-33-construction-issue.ifc ../schedules/room-schedule.ods
    python room_schedule.py ../ARC-33-construction-issue.ifc ../schedules/room-schedule.ods --drop 04.54

--drop removes one space's NetFloorArea in memory, to see the check fail as it should.
--rename changes one space's use in memory (NUMBER=USE), to see a field other than the area fail.

Licence: GPL-3.0-or-later.
"""
import argparse
import collections
import sys

import ifcopenshell
import ifcopenshell.util.element as U
import pandas


def codes(spaces, uniclass=True):
    import ifcopenshell.util.classification as C
    return ", ".join(sorted({r.Identification for s in spaces for r in C.get_references(s)
                             if uniclass or not r.Identification.startswith("SL_")}))


def expected_rows(model):
    def area(space):
        value = U.get_pset(space, "Qto_SpaceBaseQuantities", "NetFloorArea")
        if value is None:
            raise SystemExit(f"FAIL  {space.Name} {space.LongName}: no NetFloorArea. Unknown, not zero: stopped.")
        return value

    rows, members = {}, collections.Counter()

    def add(key, row):
        if key in rows:
            raise SystemExit(f"FAIL  two rows of the model are numbered {key}: stopped.")
        rows[key] = row

    car_parks = {U.get_aggregate(s): s.Name for s in model.by_type("IfcSpace") if s.LongName == "Car park"}
    zones = [z for z in model.by_type("IfcZone") if "apartment" in (z.LongName or "")]
    for zone in zones:
        rooms = [o for rel in zone.IsGroupedBy for o in rel.RelatedObjects if o.is_a("IfcSpace")]
        members.update(rooms)
        add(zone.Name, {"Use": f"{zone.LongName} ({len(rooms)} rooms)", "Codes": codes(rooms, uniclass=False),
                        "Area": sum(area(r) for r in rooms), "Counted": "yes"})
    twice = [s.Name for s, n in members.items() if n > 1]
    if twice:
        raise SystemExit(f"FAIL  in more than one apartment: {', '.join(sorted(twice))}: stopped.")
    for space in model.by_type("IfcSpace"):
        if space not in members:
            bay = (space.LongName or "").startswith("Parking bay")
            add(space.Name, {"Use": space.LongName, "Codes": codes([space]), "Area": area(space),
                             "Counted": f"in {car_parks.get(U.get_aggregate(space))}" if bay else "yes"})
    return rows, len(zones), len(members)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("schedule")
    parser.add_argument("--drop", help="a space whose NetFloorArea to remove, in memory")
    parser.add_argument("--rename", help="NUMBER=USE: change a space's use, in memory")
    args = parser.parse_args()
    model = ifcopenshell.open(args.model)
    if args.drop:
        space = next(s for s in model.by_type("IfcSpace") if s.Name == args.drop)
        qto = model.by_id(U.get_pset(space, "Qto_SpaceBaseQuantities")["id"])
        qto.Quantities = [q for q in qto.Quantities if q.Name != "NetFloorArea"]
    if args.rename:
        number, use = args.rename.split("=", 1)
        next(s for s in model.by_type("IfcSpace") if s.Name == number).LongName = use
    rows, zones, rooms = expected_rows(model)

    table = pandas.read_excel(args.schedule, engine="odf", dtype=str)
    table = table[table["Room"].notna() & (table["Room"].str.strip() != "")]   # continuation rows have no room
    duplicates = table["Room"][table["Room"].duplicated()].tolist()
    if duplicates:
        raise SystemExit(f"FAIL  schedule rows twice: {', '.join(duplicates)}: stopped.")
    for column in ("Use", "Codes", "Area (m²)", "Counted"):
        if column not in table.columns:
            raise SystemExit(f"FAIL  the schedule has no {column} column: stopped.")
    printed = {r["Room"]: r for _, r in table.iterrows()}

    problems = []
    for name in sorted(set(rows) - set(printed)):
        problems.append(f"in the model, not the schedule: {name}")
    for name in sorted(set(printed) - set(rows)):
        problems.append(f"in the schedule, not the model: {name}")
    for name in sorted(set(rows) & set(printed)):
        model_row, row = rows[name], printed[name]
        if round(model_row["Area"], 1) != float(row["Area (m²)"]):
            problems.append(f"{name}: model {model_row['Area']:.4f} m² ({round(model_row['Area'], 1)}), "
                            f"schedule {row['Area (m²)']}")
        for field in ("Use", "Codes", "Counted"):
            if str(model_row[field]) != str(row[field]):
                problems.append(f"{name}: {field} is {model_row[field]!r} in the model, {row[field]!r} in the schedule")
    counted = sum(rows[n]["Area"] for n in rows if rows[n]["Counted"] == "yes")
    inventory = sum(rows[n]["Area"] for n in rows if rows[n]["Counted"] != "yes")
    print(f"{len(rows)} rows from the model: {zones} apartments of {rooms} rooms, {len(rows) - zones} other spaces; "
          f"{len(printed)} rows in the schedule")
    for problem in problems:
        print(f"FAIL  {problem}")
    print(f"Total of the rows counted: {counted:,.1f} m²; parking bays listed but already in their car park: "
          f"{inventory:,.1f} m², not added")
    print("PASS  every row matches the model: number, use, codes, area and whether it's counted"
          if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
