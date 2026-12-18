"""Chapter 36: work schedules and 4D. A planned construction programme starting 1 March 2027: a
5-day-week calendar, a summary task "Shell and core" with ten construction tasks, their durations,
finish-to-start links and outputs (the elements each task builds), then Re-calculate Schedule:
dates worked forward from A10 over working days, float and the critical path."""
import ifcopenshell.api.control
import ifcopenshell.api.pset
import ifcopenshell.api.sequence
import ifcopenshell.util.selector

CHECKPOINT = "36-work-schedule"

START = "2027-03-01"
START_TIME = "2027-03-01T08:00:00"  # Bonsai stores a date as 08:00 that day
CREATED = "2026-12-04T00:00:00"     # Bonsai stamps the creation time; fixed here

# Identification, name, working days, outputs (IfcOpenShell selector), predecessors.
TASKS = [
    ("A10", "Ground floor slab", 5, 'IfcSlab, location="Ground Floor"', []),
    ("A20", "Ground floor walls and frame", 15,
     'IfcWall, location="Ground Floor" + IfcColumn + IfcBeam + IfcStairFlight', ["A10"]),
    ("A30", "Level 1 slab", 5, 'IfcSlab, location="Level 1"', ["A20"]),
    ("A40", "Level 1 walls", 10, 'IfcWall, location="Level 1"', ["A30"]),
    ("A50", "Level 2 slab", 5, 'IfcSlab, location="Level 2"', ["A40"]),
    ("A60", "Level 2 walls", 10, 'IfcWall, location="Level 2"', ["A50"]),
    ("A70", "Roof slab", 5, 'IfcSlab, location="Roof"', ["A60"]),
    ("A80", "Roof covering", 5, 'IfcCovering, type="RF-260"', ["A70"]),
    ("A90", "Windows and doors", 10, "IfcWindow + IfcDoor", ["A60"]),
    ("A100", "Floor finishes and railing", 10, 'IfcCovering, type="FL-80" + IfcRailing', ["A80", "A90"]),
]


def build(model):
    schedule = ifcopenshell.api.sequence.add_work_schedule(model, name="Construction programme", predefined_type="PLANNED")
    ifcopenshell.api.sequence.edit_work_schedule(model, work_schedule=schedule, attributes={"StartTime": START_TIME})
    schedule.CreationDate = CREATED

    calendar = ifcopenshell.api.sequence.add_work_calendar(model, name="5-day week")
    work_time = ifcopenshell.api.sequence.add_work_time(model, work_calendar=calendar)
    pattern = ifcopenshell.api.sequence.assign_recurrence_pattern(model, parent=work_time, recurrence_type="WEEKLY")
    ifcopenshell.api.sequence.edit_recurrence_pattern(model, recurrence_pattern=pattern,
                                                      attributes={"WeekdayComponent": [1, 2, 3, 4, 5]})

    summary = ifcopenshell.api.sequence.add_task(model, work_schedule=schedule, name="Shell and core", identification="A")
    ifcopenshell.api.control.assign_control(model, relating_control=calendar, related_objects=[summary])

    tasks = {}
    for identification, name, days, outputs, _ in TASKS:
        task = ifcopenshell.api.sequence.add_task(model, parent_task=summary, name=name, predefined_type="CONSTRUCTION")
        task.Identification = identification   # the API numbers child tasks A.1, A.2…; the chapter renames them
        time = ifcopenshell.api.sequence.add_task_time(model, task=task)
        attributes = {"ScheduleDuration": f"P{days}D"}
        if identification == "A10":
            attributes["ScheduleStart"] = START
        ifcopenshell.api.sequence.edit_task_time(model, task_time=time, attributes=attributes)
        # Bonsai also records the duration as the task's standard work, in days.
        qto = ifcopenshell.api.pset.add_qto(model, product=task, name="Qto_TaskBaseQuantities")
        # A time quantity, as Bonsai writes it (edit_qto alone would guess a length).
        qto.Quantities = [model.createIfcQuantityTime("StandardWork", None, None, float(days))]
        for element in sorted(ifcopenshell.util.selector.filter_elements(model, outputs), key=lambda e: e.id()):
            ifcopenshell.api.sequence.assign_product(model, relating_product=element, related_object=task)
        tasks[identification] = task

    for identification, _, _, _, predecessors in TASKS:
        for predecessor in predecessors:
            ifcopenshell.api.sequence.assign_sequence(model, relating_process=tasks[predecessor],
                                                      related_process=tasks[identification])

    ifcopenshell.api.sequence.cascade_schedule(model, task=tasks["A10"])
    ifcopenshell.api.sequence.recalculate_schedule(model, work_schedule=schedule)
    return model
