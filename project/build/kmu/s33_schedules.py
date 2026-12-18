"""Chapter 33: schedules. A door and window schedule and a room schedule, each exported as a
spreadsheet (schedules/*.ods), then both placed on sheet A-601."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import drawings  # noqa: E402

CHECKPOINT = "33-schedules"

SCHEDULES = ["door-and-window-schedule", "room-schedule"]


def build(model):
    schedules = [drawings.add_schedule(model, name, f"schedules/{name}.ods") for name in SCHEDULES]
    sheet = drawings.add_sheet(model, "A-601", "SCHEDULES", "KMU-A3", revision="P01", status="DRAFT")
    for schedule in schedules:
        drawings.add_schedule_to_sheet(model, sheet, schedule)
    return model
