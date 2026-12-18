"""The cash flow by month under each programme in the model, as a chart (Chapters 78 and 79).

The same method as Chapter 78's script: each cost item's total divided among its elements by their
share of its quantity, and each element's cost spread over the working days of the task that builds it.

    python cash_flow_chart.py ARC-27-programme.ifc cash-flow.svg

Licence: GPL-3.0-or-later.
"""
import datetime
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import ifcopenshell
import ifcopenshell.util.cost as C
import ifcopenshell.util.date as D
import ifcopenshell.util.element as U
import ifcopenshell.util.sequence as S

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
COLOURS = ["#257de0", "#ec4647"]

model = ifcopenshell.open(sys.argv[1])
plan = next(s for s in model.by_type("IfcCostSchedule") if s.PredefinedType == "COSTPLAN")

by_element = defaultdict(float)
for top in C.get_root_cost_items(plan):
    for group in C.get_nested_cost_items(top):
        for item in C.get_nested_cost_items(group):
            quantity = C.get_total_quantity(item)
            rate = C.calculate_applied_value(item, item.CostValues[0])
            for rel in item.Controls:
                for element in rel.RelatedObjects:
                    share = 1 / len(rel.RelatedObjects)
                    for q in rel.RelatingControl.CostQuantities or []:
                        values = U.get_psets(element, qtos_only=True)
                        own = next((v.get(q.Name) for v in values.values() if q.Name in v), None)
                        if own:
                            share = own / quantity
                    by_element[element] += share * quantity * rate


def cash_flow(schedule):
    months = defaultdict(float)
    for element, cost in by_element.items():
        builder = U.get_aggregate(element) or element
        task = next((o for r in builder.ReferencedBy if r.is_a("IfcRelAssignsToProduct")
                     for o in r.RelatedObjects if o.is_a("IfcTask") and S.get_task_work_schedule(o) == schedule), None)
        start = D.ifc2datetime(task.TaskTime.ScheduleStart).date()
        finish = D.ifc2datetime(task.TaskTime.ScheduleFinish).date()
        days = [start + datetime.timedelta(d) for d in range((finish - start).days + 1)
                if (start + datetime.timedelta(d)).weekday() < 5]
        for day in days:
            months[day.replace(day=1)] += cost / len(days)
    return months


figure, (monthly, total) = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True, layout="constrained")
schedules = sorted(model.by_type("IfcWorkSchedule"), key=lambda s: s.Name, reverse=True)   # tender first
width = 12
for index, (schedule, colour) in enumerate(zip(schedules, COLOURS)):
    months = cash_flow(schedule)
    keys = sorted(months)
    offset = datetime.timedelta(days=(index - 0.5) * width)
    monthly.bar([k + datetime.timedelta(days=15) + offset for k in keys], [months[k] / 1e6 for k in keys],
                width=width, color=colour, label=schedule.Name)
    running, xs, ys = 0.0, [keys[0]], [0.0]
    for k in keys:
        running += months[k]
        xs.append((k + datetime.timedelta(days=32)).replace(day=1))
        ys.append(running / 1e6)
    total.plot(xs, ys, color=colour, linewidth=2)
    total.annotate(f"{running / 1e6:.2f} M€", (xs[-1], ys[-1]), xytext=(4, -10 if index else 4),
                   textcoords="offset points", fontsize=8, color=INK)
    print(schedule.Name, {k.strftime("%Y-%m"): round(v) for k, v in sorted(months.items())})
monthly.set_ylabel("spend per month (M€)", fontsize=8, color=MUTED)
total.set_ylabel("spent to date (M€)", fontsize=8, color=MUTED)
monthly.legend(loc="upper right", fontsize=8, frameon=False, labelcolor=INK)
for axes in (monthly, total):
    axes.grid(color=GRID, linewidth=0.6)
    axes.set_axisbelow(True)
    axes.tick_params(colors=MUTED, labelsize=8, length=3)
    for spine in axes.spines.values():
        spine.set_visible(False)
figure.savefig(sys.argv[2])
