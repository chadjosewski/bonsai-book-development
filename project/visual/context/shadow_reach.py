"""Chapter 82: how far north Building A's shadow reaches, for the shadow study's dates and times.

    python shadow_reach.py shadow-study.json

Uses site_views.py's sun (NOAA's approximation) and the model's true north. The parapet's top is
+22.60, and the yard runs 26.2 m from the north façade (y 16.8) to the plot's edge on the quay.

Licence: GPL-3.0-or-later.
"""
import datetime
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PARAPET, YARD = 22.60, 43.0 - 16.8
source = (HERE / "site_views.py").read_text(encoding="utf-8")
namespace = {"math": math, "datetime": datetime}
namespace["LAT"], namespace["LON"] = json.load(open(HERE / "context.json", encoding="utf-8"))["origin"]
exec(source[source.index("def sun_position"):source.index("world = bpy.data")], namespace)
TRUE_NORTH = 1.80                       # the project's +y, east of true north (BRIEF.md § 2)

print(f"{'when':<17} {'azimuth':>8} {'elevation':>9} {'shadow':>7} {"north":>7}  of the yard's depth")
for view in json.load(open(sys.argv[1], encoding="utf-8"))["views"]:
    azimuth, elevation = namespace["sun_position"](datetime.datetime.fromisoformat(view["when"]))
    length = PARAPET / math.tan(math.radians(elevation))
    north = -math.cos(math.radians(azimuth - TRUE_NORTH)) * length
    shade = "all" if north >= YARD else (f"{max(north, 0) / YARD:.0%}")
    print(f"{view['when'][:16]:<17} {azimuth:7.1f}° {elevation:8.1f}° {length:6.1f} m {north:6.1f} m  {shade}")
