"""Step 27: the contractor's programme, imported (Chapter 79).

The tender-stage programme of step 26 went to the contractor's planner as Microsoft Project XML;
their first issue came back with the envelope at 70 working days instead of 60. It's imported as
a second work schedule, its dates worked out again from its durations and dependencies, and the
tender programme's outputs copied to its tasks by name, so 4D and the cash flow use the
contractor's dates.

Licence: GPL-3.0-or-later.
"""
import pathlib

import ifcopenshell
import ifcopenshell.api.sequence
import ifcopenshell.util.sequence
from ifc4d.msp2ifc import MSP2Ifc

CHECKPOINT = "ARC-27-programme"
XML = pathlib.Path(__file__).resolve().parent.parent / "programme" / "RHQ-programme-contractor-1.xml"


def build(model):
    old = next(s for s in model.by_type("IfcWorkSchedule") if s.Name == "RHQ programme, tender stage")
    importer = MSP2Ifc()
    importer.xml = str(XML)
    importer.file = model
    importer.execute()
    new = next(s for s in model.by_type("IfcWorkSchedule") if s != old)
    new.Name = "RHQ programme, contractor's issue 1"
    # Fixed dates rather than the importer's now, so every rebuild matches the checkpoint.
    new.CreationDate = new.StartTime = "2027-03-22T09:00:00"
    for plan in model.by_type("IfcWorkPlan"):
        if plan.Name is None:
            plan.CreationDate = "2027-03-22T09:00:00"
    tasks = ifcopenshell.util.sequence.get_root_tasks(new)
    for task in tasks:
        ifcopenshell.api.sequence.edit_task_time(model, task_time=task.TaskTime,
                                                 attributes={"ScheduleDuration": task.TaskTime.ScheduleDuration})
    for task in tasks:
        if not task.IsSuccessorFrom:
            ifcopenshell.api.sequence.cascade_schedule(model, task=task)
    old_tasks = {t.Name: t for t in ifcopenshell.util.sequence.get_root_tasks(old)}
    for task in tasks:
        for element in ifcopenshell.util.sequence.get_task_outputs(old_tasks[task.Name]):
            ifcopenshell.api.sequence.assign_product(model, relating_product=element, related_object=task)
    return model
