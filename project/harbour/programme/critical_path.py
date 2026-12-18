"""The critical path of a work schedule, and a forecast from progress on site (Chapter 79).

Works through the schedule's tasks and their finish-to-start links in working days (Monday to
Friday), forwards for the earliest dates and backwards for the latest, and reports each task's
float. With a progress file, it forecasts the remaining work from the status date.

    python critical_path.py ARC-27-programme.ifc "issue 1" [progress.csv]

progress.csv: task identification, actual start, actual finish, completion (0 to 1), and a first
line with the status date, as `status,2027-07-30,,`.

Licence: GPL-3.0-or-later.
"""
import csv
import datetime
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.date as D
import ifcopenshell.util.sequence as S

model = ifcopenshell.open(sys.argv[1])
schedule = next(s for s in model.by_type("IfcWorkSchedule") if s.Name.endswith(sys.argv[2]))
tasks = {t.Identification: t for t in S.get_root_tasks(schedule)}
duration = {k: D.ifc2datetime(t.TaskTime.ScheduleDuration).days for k, t in tasks.items()}
preds = {k: [r.RelatingProcess.Identification for r in t.IsSuccessorFrom] for k, t in tasks.items()}
start = min(D.ifc2datetime(t.TaskTime.ScheduleStart).date() for t in tasks.values())


def day(d):                                         # a date as a working day number from the start
    return int(np.busday_count(start, d))


def date(n):                                        # a working day number as a date
    return np.busday_offset(start, n, roll="forward").astype(datetime.date)


def order():
    done, out = set(), []
    while len(out) < len(tasks):
        for k in tasks:
            if k not in done and all(p in done for p in preds[k]):
                done.add(k)
                out.append(k)
    return out


def forward(fixed=None, status=None):
    """Earliest start and finish, as working day numbers; `fixed` holds what's already happened."""
    es, ef = {}, {}
    for k in order():
        if fixed and k in fixed:
            es[k], ef[k] = fixed[k]
            continue
        es[k] = max([ef[p] for p in preds[k]] + [status or 0])
        ef[k] = es[k] + duration[k]
    return es, ef


es, ef = forward()
end = max(ef.values())
lf = {k: end for k in tasks}
for k in reversed(order()):
    for s in (s for s in tasks if k in preds[s]):
        lf[k] = min(lf[k], lf[s] - duration[s])
print(f"{schedule.Name}: {date(0)} to {date(end - 1)}, {end} working days")
for k in order():
    slack = lf[k] - ef[k]
    print(f"  {k:3} {tasks[k].Name:<36} {date(es[k])} to {date(ef[k] - 1)}  "
          f"{'critical' if slack == 0 else f'float {slack} days'}")

forecast_start, forecast, rows = es, ef, None
if len(sys.argv) > 3:
    rows = list(csv.reader(open(sys.argv[3], encoding="utf-8")))
    status = day(datetime.date.fromisoformat(rows[0][1]))
    fixed = {}
    for key, actual_start, actual_finish, completion in rows[1:]:
        a = day(datetime.date.fromisoformat(actual_start))
        if actual_finish:
            fixed[key] = (a, day(datetime.date.fromisoformat(actual_finish)) + 1)
        else:                                        # under way: what's left, from the status date
            fixed[key] = (a, status + round(duration[key] * (1 - float(completion))))
    forecast_start, forecast = forward(fixed, status)
    finish = max(forecast.values())
    print(f"Forecast at {rows[0][1]}: completion {date(finish - 1)}, "
          f"{finish - end:+d} working days against the programme")
    for k in order():
        if forecast[k] != ef[k]:
            print(f"  {k:3} {tasks[k].Name:<36} finish {date(ef[k] - 1)} -> {date(forecast[k] - 1)}")
