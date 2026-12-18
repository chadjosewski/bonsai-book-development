"""Check each apartment's ventilation and heating against the architect's apartments and rooms.

Ventilation: an MVHR unit draws outside air through the intake louvre, supplies the living room
and bedrooms, extracts from the bathroom and kitchen, and throws the air out through the exhaust
louvre. All four flows must agree, or the flat is pressurised or depressurised against its
neighbours. The apartments come from the architecture model (its apartment zones), not from the
mechanical model, so a flat with no terminals at all is reported, not skipped.

Heating: every room of every apartment needs an underfloor heating loop, and the share of the room
the loop covers is the area of loop inside the room over the room's area. Loop area outside its
room is reported as spill.

    python apartments.py MEC-05-coordinated.ifc ../harbour/ARC-31-basement-and-hall.ifc [--tolerance 1]

Exits with 1 if any apartment is missing a flow, has a duplicate, or doesn't balance within the
tolerance (m³/h, 1 by default). The model's values are what's compared: this is model QA for a
teaching example, not a statement of how the installed system performs.

Licence: GPL-3.0-or-later.
"""
import argparse
import re
import sys
from collections import defaultdict

import shapely

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.shape

ROLES = ("intake", "supply", "extract", "exhaust")


def footprint(element, settings):
    """The element's outline in plan, from its triangulated shape."""
    shape = ifcopenshell.geom.create_shape(settings, element)
    v = ifcopenshell.util.shape.get_vertices(shape.geometry)
    f = ifcopenshell.util.shape.get_faces(shape.geometry)
    return shapely.union_all([p for p in (shapely.Polygon(v[t][:, :2]) for t in f) if p.area > 1e-9])


def role(name):
    """(apartment, role) for an apartment air terminal's name, or None."""
    if m := re.fullmatch(r"(0[45])\.(\d)\d supply valve", name or ""):
        return f"{m[1]}.0{m[2]}", "supply"
    if m := re.fullmatch(r"(0[45]\.0\d) (bathroom|kitchen) extract valve", name or ""):
        return m[1], "extract"
    if m := re.fullmatch(r"(0[45]\.0\d) (intake|exhaust) louvre", name or ""):
        return m[1], m[2]
    return None


def check_air(mechanical, apartments, tolerance):
    """Rows of (apartment, flows by role in m³/h, problems)."""
    flows = defaultdict(lambda: defaultdict(list))
    for terminal in mechanical.by_type("IfcAirTerminal"):
        found = role(terminal.Name)
        if found:
            value = U.get_pset(terminal, "Pset_AirTerminalOccurrence", "AirFlowRate")
            flows[found[0]][found[1]].append((terminal.Name, value))
    rows = []
    for apartment in apartments:
        problems, totals = [], {}
        for r in ROLES:
            terminals = flows[apartment][r]
            if not terminals:
                problems.append(f"no {r} terminal")
                continue
            missing = [name for name, value in terminals if value is None]
            if missing:
                problems.append(f"no AirFlowRate on {', '.join(missing)}")
                continue
            if r in ("intake", "exhaust") and len(terminals) != 1:
                problems.append(f"{len(terminals)} {r} louvres, expected 1")
            totals[r] = sum(value for _, value in terminals) * 3600
        if len(totals) == len(ROLES):
            reference = totals["supply"]
            for r in ("extract", "intake", "exhaust"):
                if abs(totals[r] - reference) > tolerance:
                    problems.append(f"{r} {totals[r] - reference:+.0f} against supply")
        rows.append((apartment, totals, problems))
    unknown = sorted(set(flows) - set(apartments))
    return rows, unknown


def check_heat(mechanical, architecture, apartment_rooms, settings):
    loops = defaultdict(list)
    for loop in mechanical.by_type("IfcSpaceHeater"):
        if (loop.Name or "").endswith("underfloor heating loop"):
            loops[loop.Name.split()[0]].append(loop)
    duplicates = sorted(name for name, found in loops.items() if len(found) > 1)
    spaces = {s.Name: s for s in architecture.by_type("IfcSpace")}
    results = []
    for name in apartment_rooms:
        if name not in loops:
            results.append((name, None, None))
            continue
        room, loop = footprint(spaces[name], settings), footprint(loops[name][0], settings)
        inside = loop.intersection(room).area
        results.append((name, inside / room.area, loop.area - inside))
    return results, duplicates


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mechanical")
    parser.add_argument("architecture")
    parser.add_argument("--tolerance", type=float, default=1.0, help="m³/h")
    args = parser.parse_args()
    mechanical, architecture = ifcopenshell.open(args.mechanical), ifcopenshell.open(args.architecture)
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    zones = [z for z in architecture.by_type("IfcZone") if "apartment" in (z.LongName or "")]
    apartments = sorted(z.Name for z in zones)
    if len(apartments) != len(set(apartments)):
        sys.exit("Two apartment zones share a number")
    rooms = sorted(s.Name for z in zones for s in U.get_grouped_by(z) if s.is_a("IfcSpace"))
    if len(rooms) != len(set(rooms)):
        sys.exit("A room is in two apartments")

    failed = False
    rows, unknown = check_air(mechanical, apartments, args.tolerance)
    print(f"{len(apartments)} apartments in the architecture model; flows in m³/h, tolerance {args.tolerance:g}")
    print(f"{'Apartment':<10}" + "".join(f"{r.capitalize():>9}" for r in ROLES) + "  Result")
    for apartment, totals, problems in rows:
        cells = "".join(f"{totals[r]:>9.0f}" if r in totals else f"{'-':>9}" for r in ROLES)
        print(f"{apartment:<10}{cells}  {'; '.join(problems) or 'balanced'}")
        failed |= bool(problems)
    if unknown:
        print(f"Terminals named for apartments the architecture doesn't have: {', '.join(unknown)}")
        failed = True

    heat, duplicates = check_heat(mechanical, architecture, rooms, settings)
    without = [name for name, share, _ in heat if share is None]
    covered = sorted((share, name, spill) for name, share, spill in heat if share is not None)
    print(f"\n{len(rooms)} apartment rooms, {len(rooms) - len(without)} with a loop; without: {without or 'none'}")
    print("Least covered:", ", ".join(f"{name} {share:.1%}" for share, name, _ in covered[:4]))
    spill = [(name, s) for _, name, s in covered if s > 0.01]
    print(f"Loop area outside its room: {', '.join(f'{n} {s:.2f} m²' for n, s in spill) or 'none'}")
    if duplicates:
        print(f"Two loops with one room's name: {', '.join(duplicates)}")
    failed |= bool(without or duplicates or spill)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
