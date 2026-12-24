"""Step 26: the construction programme and the cost plan (Chapter 78).

- Every element is quantified with IfcOpenShell's base quantity rules.
- A work schedule, the contractor's first programme: site set-up, Building A's basement, its
  frame storey by storey, its envelope and fit-out, Building B's strip-out and refurbishment, and
  the external works, linked finish to start, each task with the elements it builds.
- A cost plan by DIN 276, cost group 300, each item's quantity taken from the elements it counts,
  with a unit rate.

The durations and rates are teaching figures, not a contractor's programme or a quantity
surveyor's estimate.

Licence: GPL-3.0-or-later.
"""
import math

import ifc5d.qto
import ifcopenshell
import ifcopenshell.api.control
import ifcopenshell.api.cost
import ifcopenshell.api.pset
import ifcopenshell.api.sequence
import ifcopenshell.api.unit
import ifcopenshell.util.element
import ifcopenshell.util.selector

CHECKPOINT = "ARC-26-costs"
START = "2027-04-05"

# (identification, name, duration in working days, predecessors, selector of the elements it builds)
TASKS = [
    ("A0", "Site set-up", 10, [], None),
    ("A1", "Building A basement", 40, ["A0"], "B1"),
    ("A2", "Building A frame: ground floor", 15, ["A1"], "Ground floor"),
    ("A3", "Building A frame: level 1", 15, ["A2"], "Level 1"),
    ("A4", "Building A frame: level 2", 15, ["A3"], "Level 2"),
    ("A5", "Building A frame: level 3", 15, ["A4"], "Level 3"),
    ("A6", "Building A frame: level 4", 15, ["A5"], "Level 4"),
    ("A7", "Building A frame: level 5 and roof", 20, ["A6"], "Level 5,Roof"),
    ("A8", "Building A envelope", 60, ["A4"], "envelope"),
    ("A9", "Building A fit-out", 80, ["A7", "A8"], "fit-out"),
    ("B1", "Building B strip-out and demolition", 20, ["A0"], "demolish"),
    ("B2", "Building B new structure and roof", 30, ["B1"], "B new structure"),
    ("B3", "Building B arched steel windows", 30, ["B2"], "B envelope"),
    ("B4", "Building B fit-out", 30, ["B3"], "B fit-out"),
    ("X1", "External works", 15, ["A9", "B4"], "external"),
]

ENVELOPE = ("IfcCurtainWall", "IfcWindow", "IfcPlate", "IfcMember", "IfcRailing")
FIT_OUT = ("IfcDoor", "IfcTransportElement", "IfcCovering", "IfcFurniture")
ENVELOPE_TYPES = {"EW-385", "D-135-250"}     # the render walls, and the balcony doors set with the windows
FRAME_TYPES = {"EW-385", "IW-100"}           # walls the frame tasks leave for the envelope and fit-out

# DIN 276 cost group 300 (teaching rates, euros): code, name, unit rate, query, quantity
COSTS = [
    ("320", "Gründung", None, None, None),
    ("322", "Flachgründungen (raft)", 380, "IfcSlab, type=RF-400", "NetVolume"),
    ("330", "Außenwände", None, None, None),
    ("331", "Tragende Außenwände (basement)", 290, "IfcWall, type=BW-300", "NetSideArea"),
    ("335", "Außenwandbekleidungen (external walls)", 420, "IfcWall, type=EW-385", "NetSideArea"),
    # A balcony door stands in the place of a French window, at its rate.
    ("334", "Außenwandöffnungen (windows)", 1450,
     "IfcWindow, Pset_WindowCommon.Status!=DEMOLISH + IfcDoor, type=D-135-250", ""),
    ("337", "Elementierte Außenwände (curtain walls)", 850, "IfcPlate, type=GL-40", "NetArea"),
    ("340", "Innenwände", None, None, None),
    ("341", "Tragende Innenwände (cores)", 240, "IfcWall, type=CW-250", "NetSideArea"),
    ("342", "Nichttragende Innenwände", 95, "IfcWall, type=IW-100", "NetSideArea"),
    ("343", "Innenstützen", 650, "IfcColumn, type=CO-400", "NetVolume"),
    # The bespoke exterior assemblies need a separate quotation (warehouse.py).
    # Exclude both removed loading leaves and the new entrance assemblies from the generic door rate,
    # and the balcony doors, which are priced with the windows.
    ("344", "Innenwandöffnungen (doors)", 1100,
     "IfcDoor, Pset_DoorCommon.Status!=DEMOLISH, Name!=/Market hall entrance .*/, "
     "Name!=/.* balcony door .*/", ""),
    ("350", "Decken", None, None, None),
    ("351", "Deckenkonstruktionen", 190, "IfcSlab, type=SL-250 + IfcSlab, type=LD-250 + IfcSlab, type=BF-200", "NetArea"),
    ("359", "Decken, sonstiges (bridge steelwork)", 40000,
     "IfcBeam, type=HEB-200 + IfcMember, type=SHS-120 + IfcColumn, Name=/Bridge.*/", "NetVolume"),
    ("360", "Dächer", None, None, None),
    ("361", "Dachkonstruktionen", 230, "IfcSlab, type=RS-280 + IfcSlab, type=RM-300 + IfcSlab, type=BR-200", "NetArea"),
]


def quantify(model):
    elements = {e for e in model.by_type("IfcElement") if not e.is_a("IfcOpeningElement")}
    ifc5d.qto.edit_qtos(model, ifc5d.qto.quantify(model, elements, ifc5d.qto.rules["IFC4QtoBaseQuantities"]))
    # A projected mesh can count the bars over the pane twice. Measure the rough opening.
    for window in model.by_type("IfcWindow"):
        kind = ifcopenshell.util.element.get_type(window)
        if not kind or not kind.Name.startswith(("W-EX-160-", "W-ST-160-")):
            continue
        width, height = window.OverallWidth, window.OverallHeight
        area = width * (height - width / 2) + math.pi * width ** 2 / 8
        quantities = ifcopenshell.util.element.get_pset(window, "Qto_WindowBaseQuantities")
        qto = model.by_id(quantities["id"])
        ifcopenshell.api.pset.edit_qto(model, qto=qto, properties={
            "Width": width, "Height": height, "Area": area,
        })


def status(element):
    value = ifcopenshell.util.element.get_pset(element, f"Pset_{element.is_a()[3:]}Common", "Status")
    return value[0] if isinstance(value, list) else value


def building(element):
    container = ifcopenshell.util.element.get_container(element)
    if container is None and ifcopenshell.util.element.get_aggregate(element):
        container = ifcopenshell.util.element.get_container(ifcopenshell.util.element.get_aggregate(element))
    if container is None:
        return None, None
    parent = ifcopenshell.util.element.get_aggregate(container)
    return (parent.Name if parent else container.Name), container.Name


def outputs_of(model, key):
    """The elements a task builds."""
    chosen = []
    for element in model.by_type("IfcElement"):
        if element.is_a("IfcOpeningElement") or ifcopenshell.util.element.get_aggregate(element):
            continue                                    # parts go with their whole
        name, storey = building(element)
        kind = ifcopenshell.util.element.get_type(element)
        kind = kind.Name if kind else None
        if name == "Building A":
            if key == "envelope":
                ok = element.is_a() in ENVELOPE or kind in ENVELOPE_TYPES
            elif key == "fit-out":
                ok = (element.is_a() in FIT_OUT or kind == "IW-100") and kind not in ENVELOPE_TYPES
            else:
                ok = storey in key.split(",") and element.is_a() not in ENVELOPE + FIT_OUT and kind not in FRAME_TYPES
        elif name == "Building B":
            s = status(element)
            ok = {"demolish": s == "DEMOLISH",
                  "B new structure": s == "NEW" and element.is_a() not in ("IfcWindow", "IfcDoor", "IfcCovering", "IfcRailing",
                                                                         "IfcTransportElement", "IfcStairFlight"),
                  "B envelope": s == "NEW" and element.is_a("IfcWindow"),
                  "B fit-out": s == "NEW" and element.is_a() in ("IfcDoor", "IfcRailing", "IfcTransportElement", "IfcStairFlight"),
                  }.get(key, False)
        else:
            ok = key == "external"
        if ok:
            chosen.append(element)
    return chosen


def programme(model):
    plan = ifcopenshell.api.sequence.add_work_plan(model, name="RHQ construction")
    schedule = ifcopenshell.api.sequence.add_work_schedule(model, name="RHQ programme, tender stage", work_plan=plan)
    ifcopenshell.api.sequence.edit_work_schedule(model, work_schedule=schedule, attributes={"PredefinedType": "PLANNED"})
    # Fixed dates rather than the API's default of now, so every rebuild matches the checkpoint.
    plan.CreationDate = schedule.CreationDate = schedule.StartTime = "2027-01-11T09:00:00"
    calendar = ifcopenshell.api.sequence.add_work_calendar(model, name="Monday to Friday")
    work_time = ifcopenshell.api.sequence.add_work_time(model, work_calendar=calendar, time_type="WorkingTimes")
    pattern = ifcopenshell.api.sequence.assign_recurrence_pattern(model, parent=work_time, recurrence_type="WEEKLY")
    ifcopenshell.api.sequence.edit_recurrence_pattern(model, recurrence_pattern=pattern,
                                                      attributes={"WeekdayComponent": [1, 2, 3, 4, 5]})
    tasks = {}
    for ident, name, days, _, key in TASKS:
        task = ifcopenshell.api.sequence.add_task(model, work_schedule=schedule, name=name, identification=ident)
        ifcopenshell.api.control.assign_control(model, relating_control=calendar, related_objects=[task])
        time = ifcopenshell.api.sequence.add_task_time(model, task=task)
        ifcopenshell.api.sequence.edit_task_time(model, task_time=time, attributes={
            "ScheduleStart": START, "ScheduleDuration": f"P{days}D", "DurationType": "WORKTIME"})
        if key:
            for element in outputs_of(model, key):
                ifcopenshell.api.sequence.assign_product(model, relating_product=element, related_object=task)
        tasks[ident] = task
    for ident, _, _, before, _ in TASKS:
        for p in before:
            ifcopenshell.api.sequence.assign_sequence(model, relating_process=tasks[p], related_process=tasks[ident],
                                                      sequence_type="FINISH_START")
    ifcopenshell.api.sequence.cascade_schedule(model, task=tasks["A0"])
    return schedule


def cost_plan(model):
    ifcopenshell.api.unit.assign_unit(model, units=[ifcopenshell.api.unit.add_monetary_unit(model, currency="EUR")])
    schedule = ifcopenshell.api.cost.add_cost_schedule(model, name="RHQ cost plan, DIN 276", predefined_type="COSTPLAN")
    top = ifcopenshell.api.cost.add_cost_item(model, cost_schedule=schedule)
    ifcopenshell.api.cost.edit_cost_item(model, cost_item=top, attributes={"Identification": "300",
                                                                           "Name": "Bauwerk – Baukonstruktionen"})
    value = ifcopenshell.api.cost.add_cost_value(model, parent=top)
    ifcopenshell.api.cost.edit_cost_value(model, cost_value=value, attributes={"Category": "*"})
    groups = {}
    for code, name, rate, query, quantity in COSTS:
        parent = top if rate is None else groups[code[:2] + "0"]
        item = ifcopenshell.api.cost.add_cost_item(model, cost_item=parent)
        ifcopenshell.api.cost.edit_cost_item(model, cost_item=item, attributes={"Identification": code, "Name": name})
        if rate is None:
            groups[code] = item
            value = ifcopenshell.api.cost.add_cost_value(model, parent=item)
            ifcopenshell.api.cost.edit_cost_value(model, cost_value=value, attributes={"Category": "*"})
            continue
        elements = ifcopenshell.util.selector.filter_elements(model, query)
        ifcopenshell.api.cost.assign_cost_item_quantity(
            model, cost_item=item, products=list(elements), prop_name=quantity,
            ifc_class="IfcQuantityCount" if not quantity else "IfcQuantityLength")
        value = ifcopenshell.api.cost.add_cost_value(model, parent=item)
        ifcopenshell.api.cost.edit_cost_value_formula(model, cost_value=value, formula=str(rate))
    return schedule


def build(model):
    quantify(model)
    programme(model)
    cost_plan(model)
    return model
