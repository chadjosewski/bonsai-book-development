"""Chapters 110-112: a day of readings from the gas plant's instruments, for the twins to show.

    python simulate.py            # writes readings.csv and sensors.json beside this script

There's no plant, so there's no SCADA historian to read from. This makes a plausible day instead:
every transmitter in the C01 models, every 15 minutes for 24 hours, with a little noise and one
event, compressor B tripping at 14:00 and restarting at 15:30. Suction pressure rises, export
pressure and flow fall, and the inlet separator's condensate level climbs while the plant backs up.
It's deterministic (a fixed seed), so the twins' figures can be rebuilt exactly.

sensors.json says what each tag measures, its unit and its normal and alarm range: the twin colours
an element green inside the normal range, amber outside it, red beyond the alarm limits.
Values are illustrative, like the brief's: no process engineer has checked them.

Licence: GPL-3.0-or-later.
"""
import csv
import json
import math
import pathlib
import random

HERE = pathlib.Path(__file__).resolve().parent
SENSORS = {   # tag: (what, unit, normal value, normal band (lo, hi), alarm band (lo, hi))
    "PT-1001": ("Inlet pressure at the battery limit", "bar(g)", 35.0, (32.0, 38.0), (28.0, 40.0)),
    "PT-1003": ("Slug catcher gas outlet pressure", "bar(g)", 34.6, (31.5, 37.5), (28.0, 40.0)),
    "PT-1010": ("Compressor suction header pressure", "bar(g)", 34.0, (31.0, 36.0), (28.0, 38.0)),
    "PT-3002": ("Contactor gas inlet pressure", "bar(g)", 70.5, (66.0, 74.0), (60.0, 78.0)),
    "TT-3001": ("Contactor gas inlet temperature", "°C", 38.0, (30.0, 45.0), (20.0, 55.0)),
    "FT-4004": ("Export gas flow", "kSm³/h", 50.0, (40.0, 55.0), (20.0, 60.0)),
    "PT-5001": ("Export pressure at the battery limit", "bar(g)", 70.0, (66.0, 74.0), (60.0, 78.0)),
    "PT-6001": ("Fuel gas pressure after PV-6001", "bar(g)", 6.0, (5.5, 6.5), (5.0, 7.0)),
    "LT-1002": ("Slug catcher liquid level", "%", 35.0, (20.0, 60.0), (10.0, 80.0)),
    "LT-1005": ("Inlet separator condensate level", "%", 45.0, (30.0, 60.0), (15.0, 80.0)),
    "LT-1007": ("Inlet separator water interface level", "%", 40.0, (25.0, 55.0), (10.0, 75.0)),
    "LT-3004": ("Contactor rich TEG level", "%", 50.0, (35.0, 65.0), (20.0, 80.0)),
}
TRIP, RESTART = 14.0, 15.5


def reading(tag, hour, rng):
    _, _, normal, _, _ = SENSORS[tag]
    daily = math.sin((hour - 6) / 24 * 2 * math.pi)     # a little more flow by day
    value = normal * (1 + 0.01 * daily) + rng.gauss(0, 0.004 * normal)
    tripped = TRIP <= hour < RESTART
    since = max(0.0, hour - TRIP) if tripped else 0.0
    after = max(0.0, hour - RESTART) if hour >= RESTART else None
    recovery = math.exp(-after / 0.75) if after is not None else (1.0 if tripped else 0.0)
    effect = {"PT-1010": +3.2, "PT-1003": +2.4, "PT-1001": +1.8, "PT-3002": -8.0, "PT-5001": -9.5,
              "FT-4004": -24.0, "LT-1005": +30.0, "LT-1007": +12.0, "LT-1002": +20.0}.get(tag, 0.0)
    build = min(1.0, since / 0.75) if tripped else 1.0
    return round(value + effect * build * recovery, 2)


def main():
    rng = random.Random(1103)
    hours = [i / 4 for i in range(96)]
    with open(HERE / "readings.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time"] + list(SENSORS))
        for h in hours:
            writer.writerow([f"2027-06-01T{int(h):02d}:{int(h % 1 * 60):02d}:00"] + [reading(t, h, rng) for t in SENSORS])
    json.dump({tag: {"measures": w, "unit": u, "normal": n, "band": b, "alarm": a}
               for tag, (w, u, n, b, a) in SENSORS.items()},
              open(HERE / "sensors.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"readings.csv: {len(hours)} rows x {len(SENSORS)} tags")


if __name__ == "__main__":
    main()
