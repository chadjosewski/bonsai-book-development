"""ARC, step 24: schedules, and the ironmonger's hardware sets back on the door types (BRIEF.md § 9).

Writes the door schedule (one row per door type, with the marks of its doors) and the room schedule (every space
with its DIN 277 group and area) as spreadsheets in schedules/, and puts both on sheet A-601. The
door types' KMU_Door.HardwareSet comes back from the ironmonger, Beschlag Hoffmann, in the sheet
exchange/RHQ-hardware-from-ironmonger.ods (written here as they returned it) and is applied to the
types. Chapter 64 does it with Spreadsheet Import/Export.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell.api.pset
import ifcopenshell.util.classification
import ifcopenshell.util.element
import pandas

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402
import layouts  # noqa: E402
import s22_titleblock  # noqa: E402

CHECKPOINT = "ARC-24-schedules"
HARDWARE = {"D-100-210": "HS-01", "D-129-230": "HS-02", "D-135-230": "HS-03", "DP-100-210": "HS-04", "D-220-260": "HS-05",
            "D-360-315": "HS-06", "D-135-250": "HS-07"}


def write_schedules(model, root):
    """The door and room schedules, from the model as it is now (step 33 writes them again at the issue).

    Doors: one row per type, with the marks of its doors and its hardware set. Rooms: a row per space,
    except that an apartment divided into rooms (step 29) is one row, its IfcZone: its rooms' net
    areas added, at one decimal, so the schedule and the area check (Chapter 57) give the same figure."""
    door_types = sorted((t for t in model.by_type("IfcDoorType") if any(
        d.Tag for rel in t.Types for d in rel.RelatedObjects)), key=lambda t: t.Name)
    doors = pandas.DataFrame([{
        "Type": t.Name,
        "Marks": ", ".join(sorted(d.Tag for d in t.Types[0].RelatedObjects if d.Tag)),
        "Width (m)": round(t.Types[0].RelatedObjects[0].OverallWidth, 2),
        "Fire rating": ifcopenshell.util.element.get_pset(t, "Pset_DoorCommon", "FireRating"),
        "Security": ", ".join(ifcopenshell.util.element.get_pset(t, "KMU_Door", "SecurityClass") or []),
        "Hardware set": ifcopenshell.util.element.get_pset(t, "KMU_Door", "HardwareSet") or HARDWARE.get(t.Name)}
        for t in door_types])
    # Each column as wide as its longest entry, and a type's marks over continuation rows: in one cell,
    # D-100-210's forty-odd marks ran under the columns beside it.
    drawings.write_schedule(doors, root / "schedules" / "door-schedule.ods", wrap=["Marks"], limit=30)

    def area(space):
        value = ifcopenshell.util.element.get_pset(space, "Qto_SpaceBaseQuantities", "NetFloorArea")
        if value is None:   # unmeasured is an error, not a zero
            raise ValueError(f"{space.Name} {space.LongName} has no NetFloorArea: quantify it before the schedule")
        return value

    def codes(spaces, uniclass=True):
        return ", ".join(sorted({r.Identification for s in spaces for r in ifcopenshell.util.classification.get_references(s)
                                 if uniclass or not r.Identification.startswith("SL_")}))

    # Only the apartments' zones become rows (step 29 names them by the apartment's number, with
    # its long name); a room in two of them would be counted twice, so that stops the schedule.
    # A parking bay is a space of its own (step 31) inside the car park's: it's listed, for the bay
    # inventory, but its area is already in the car park's, so the "Counted" column says where. Add
    # only the rows marked "yes" for a total.
    car_parks = {ifcopenshell.util.element.get_aggregate(s): s for s in model.by_type("IfcSpace") if s.LongName == "Car park"}

    def counted(space):
        if (space.LongName or "").startswith("Parking bay"):
            parent = car_parks.get(ifcopenshell.util.element.get_aggregate(space))
            if parent is None:
                raise ValueError(f"{space.Name} is a parking bay with no car park on its storey")
            return f"in {parent.Name}"
        return "yes"

    rows, grouped = [], set()
    for zone in model.by_type("IfcZone"):
        if "apartment" not in (zone.LongName or ""):
            continue
        rooms = [o for rel in zone.IsGroupedBy for o in rel.RelatedObjects if o.is_a("IfcSpace")]
        if not rooms:
            continue
        if twice := grouped.intersection(rooms):
            raise ValueError(f"{', '.join(r.Name for r in twice)} in more than one apartment")
        grouped.update(rooms)
        rows.append({"Room": zone.Name, "Use": f"{zone.LongName} ({len(rooms)} rooms)",
                     "Codes": codes(rooms, uniclass=False), "Area (m²)": round(sum(area(r) for r in rooms), 1),
                     "Counted": "yes"})   # summed unrounded, rounded once
    for space in model.by_type("IfcSpace"):
        if space not in grouped:
            rows.append({"Room": space.Name, "Use": space.LongName, "Codes": codes([space]),
                         "Area (m²)": round(area(space), 1), "Counted": counted(space)})
    # An apartment's row has its rooms' DIN 277 groups only: their Uniclass codes, one per room type, made
    # a list of seven codes on every apartment row. The rooms keep theirs in the model.
    drawings.write_schedule(pandas.DataFrame(sorted(rows, key=lambda r: r["Room"])),
                            root / "schedules" / "room-schedule.ods", wrap=["Codes"], limit=30)


def build(model):
    root = layouts.ROOT
    door_types = sorted((t for t in model.by_type("IfcDoorType") if any(
        d.Tag for rel in t.Types for d in rel.RelatedObjects)), key=lambda t: t.Name)

    # The ironmonger's reply: the sheet KMU sent, GlobalId and type, with the hardware set filled in.
    reply = pandas.DataFrame([{"GlobalId": t.GlobalId, "Type": t.Name, "Hardware set": HARDWARE[t.Name]}
                              for t in door_types])
    reply.to_excel(root / "exchange" / "RHQ-hardware-from-ironmonger.ods", index=False, engine="odf")
    for t in door_types:
        pset = ifcopenshell.util.element.get_pset(t, "KMU_Door")
        ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"HardwareSet": HARDWARE[t.Name]})

    write_schedules(model, root)

    door_schedule = drawings.add_schedule(model, "door-schedule", "schedules/door-schedule.ods")
    room_schedule = drawings.add_schedule(model, "room-schedule", "schedules/room-schedule.ods")
    sheet = drawings.add_sheet(model, "A-601", "SCHEDULES", "KMU-A1")
    s22_titleblock.stamp(model, sheet, [("P01", "2026-12-22", "Schedules added")])
    # Leave space for C01's final basement doors and parking rows above the view titles.
    items = [("SCHEDULE", drawings.add_schedule_to_sheet(model, sheet, door_schedule), door_schedule, 40.0, 40.0, 245.0, 270.0),
             ("SCHEDULE", drawings.add_schedule_to_sheet(model, sheet, room_schedule), room_schedule, 300.0, 40.0, 240.0, 500.0)]
    layouts.write(sheet, "KMU-A1", "A1", items)
    return model
