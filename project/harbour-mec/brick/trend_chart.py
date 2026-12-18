"""The week's zone and supply air temperatures, from the BMS trend export (Chapter 80).

    python trend_chart.py RHQ-trend-2028-01-10.csv trend.svg

Licence: GPL-3.0-or-later.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas

INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
SERIES = {"level1_zat": ("Level 1 zone", "#9ec5f4"), "level2_zat": ("Level 2 zone", "#257de0"),
          "level3_zat": ("Level 3 zone", "#ec4647"), "ahu01_sat": ("AHU-01 supply air", "#6b6b6b")}

trend = pandas.read_csv(sys.argv[1], parse_dates=["timestamp"])
figure, axes = plt.subplots(figsize=(9, 3.6), layout="constrained")
for day in pandas.date_range(trend.timestamp.min().normalize(), trend.timestamp.max(), freq="D"):
    if day.weekday() < 5:
        axes.axvspan(day + pandas.Timedelta(hours=8), day + pandas.Timedelta(hours=18), color="#f4f4f4", linewidth=0)
for column, (label, colour) in SERIES.items():
    axes.plot(trend.timestamp, trend[column], color=colour, linewidth=1.6 if column == "level3_zat" else 1.2,
              label=label)
axes.axhline(24, color=INK, linewidth=0.8, linestyle=(0, (4, 3)))
axes.text(trend.timestamp.max(), 24.15, "24 °C", ha="right", fontsize=8, color=INK)
axes.xaxis.set_major_locator(mdates.DayLocator())
axes.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
axes.set_ylabel("°C", fontsize=8, color=MUTED)
axes.tick_params(colors=MUTED, labelsize=8, length=3)
axes.grid(axis="y", color=GRID, linewidth=0.6)
axes.set_axisbelow(True)
axes.legend(loc="upper left", bbox_to_anchor=(0, 1.16), ncols=4, fontsize=8, frameon=False, labelcolor=INK)
for spine in axes.spines.values():
    spine.set_visible(False)
figure.savefig(sys.argv[2])
