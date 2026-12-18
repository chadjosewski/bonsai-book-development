"""Draw the contractor's programme as bars: the plan, the critical path, and the forecast (Chapter 79).

    python gantt.py ARC-27-programme.ifc "issue 1" progress-2027-07-30.csv gantt.svg

Licence: GPL-3.0-or-later.
"""
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

sys.argv, args = sys.argv[:4], sys.argv[4:]
import critical_path as C                                      # works out es, ef, lf and the forecast on import

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
PLAN, CRITICAL, FORECAST = "#9ec5f4", "#257de0", "#ec4647"

rows = C.order()[::-1]
figure, axes = plt.subplots(figsize=(10, 5.2), layout="constrained")
for y, key in enumerate(rows):
    critical = C.lf[key] == C.ef[key]
    start, finish = C.date(C.es[key]), C.date(C.ef[key] - 1)
    axes.barh(y + 0.17, mdates.date2num(finish) - mdates.date2num(start) + 1, left=mdates.date2num(start),
              height=0.32, color=CRITICAL if critical else PLAN)
    if C.forecast[key] != C.ef[key]:
        f_start = C.date(C.forecast_start[key])
        f_finish = C.date(C.forecast[key] - 1)
        axes.barh(y - 0.17, mdates.date2num(f_finish) - mdates.date2num(f_start) + 1,
                  left=mdates.date2num(f_start), height=0.32, color=FORECAST)
axes.set_yticks(range(len(rows)), [f"{k}  {C.tasks[k].Name}" for k in rows], fontsize=8, color=INK)
axes.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
axes.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
axes.xaxis.set_minor_locator(mdates.MonthLocator())
axes.tick_params(axis="x", colors=MUTED, labelsize=8)
axes.tick_params(axis="y", length=0)
axes.grid(axis="x", which="both", color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
status = mdates.date2num(np.datetime64(C.rows[0][1]).astype(object))
axes.axvline(status, color=INK, linewidth=1)
axes.text(status, len(rows) - 0.4, " status 30 July 2027", fontsize=8, color=INK, va="bottom")
for spine in axes.spines.values():
    spine.set_visible(False)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (CRITICAL, PLAN, FORECAST)]
axes.legend(handles, ["Planned, critical", "Planned, with float", "Forecast, where it differs"],
            loc="upper right", fontsize=8, frameon=False, labelcolor=INK)
figure.savefig(args[0])
