"""Direct sunlight on Level 5's apartments, as designed and with the option (Chapter 73).

For each window, at the inside centre of its opening, every 5 minutes of a day: is the sun in front
of the façade, above the horizon (or a minimum altitude), and not blocked by the building? An
apartment's hours are the times any of its windows has sun, counted once.

    python sun_hours.py ARC-25-linked.ifc [--date 2027-03-21] [--min-altitude 0]

The sun's position is the NOAA approximation, good to a fraction of a degree. The building is the
model's own elements: nothing round the site is included. Reads the model; changes nothing.

Licence: GPL-3.0-or-later.
"""
import argparse
import datetime as dt
import math

import numpy as np
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.geolocation as geolocation

parser = argparse.ArgumentParser()
parser.add_argument("model")
parser.add_argument("--date", action="append", help="YYYY-MM-DD; may be repeated")
parser.add_argument("--min-altitude", type=float, default=0.0, help="degrees; the national annex's value")
args = parser.parse_args()
dates = [dt.date.fromisoformat(d) for d in (args.date or ["2027-03-21"])]
MERGE = ("05.05", "05.06")

model = ifcopenshell.open(args.model)
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

# Where the site is, and which way is north in the model.
conversion = model.by_type("IfcMapConversion")[0]
crs = conversion.TargetCRS.Name                                      # EPSG:25832, UTM zone 32N
e0, n0 = conversion.Eastings, conversion.Northings
zone = 32
lon0 = math.radians(6 * zone - 183)
k0, a, f = 0.9996, 6378137.0, 1 / 298.257222101
e2 = f * (2 - f)


def utm_to_latlon(easting, northing):
    """Inverse transverse Mercator, enough for a site's latitude and longitude."""
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    m = northing / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64))
    phi = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu) + (21 * e1 ** 2 / 16) * math.sin(4 * mu)
    n = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    t, c = math.tan(phi) ** 2, e2 / (1 - e2) * math.cos(phi) ** 2
    r = a * (1 - e2) / (1 - e2 * math.sin(phi) ** 2) ** 1.5
    d = (easting - 500000) / (n * k0)
    lat = phi - (n * math.tan(phi) / r) * (d ** 2 / 2 - (5 + 3 * t + 10 * c) * d ** 4 / 24)
    lon = lon0 + (d - (1 + 2 * t + c) * d ** 3 / 6) / math.cos(phi)
    return math.degrees(lat), math.degrees(lon)


lat, lon = utm_to_latlon(e0, n0)
north = next(np.array(c.TrueNorth.DirectionRatios[:2], float) for c in model.by_type("IfcGeometricRepresentationContext")
             if c.TrueNorth)
north /= np.linalg.norm(north)
east = np.array([north[1], -north[0]])
print(f"Site at {lat:.4f} N, {lon:.4f} E ({crs}); true north {geolocation.get_true_north(model):.1f}° from the grid")


def sun(when):
    """The sun's altitude and azimuth (degrees, azimuth clockwise from north) at a UTC time (NOAA)."""
    day = when.timetuple().tm_yday
    hour = when.hour + when.minute / 60
    g = 2 * math.pi / 365 * (day - 1 + (hour - 12) / 24)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g)
                       - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    solar = hour * 60 + eqtime + 4 * lon
    ha = math.radians(solar / 4 - 180)
    phi = math.radians(lat)
    cos_zen = math.sin(phi) * math.sin(decl) + math.cos(phi) * math.cos(decl) * math.cos(ha)
    zen = math.acos(max(-1, min(1, cos_zen)))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(phi) - math.tan(decl) * math.cos(phi))) + 180
    return 90 - math.degrees(zen), az % 360


def glazed(e):
    """A window, or a glazed door such as a balcony door: the sun comes in through either."""
    return e.is_a("IfcWindow") or (e.is_a("IfcDoor") and (U.get_pset(e, "Pset_DoorCommon", "GlazingAreaFraction") or 0) > 0)


# The building, as triangles: every element with a body, except the windows' glass and the openings.
triangles = []
iterator = ifcopenshell.geom.iterator(settings, model, include=model.by_type("IfcElement"))
if iterator.initialize():
    while True:
        shape = iterator.get()
        element = model.by_id(shape.id)
        if not glazed(element) and not element.is_a("IfcFeatureElement"):
            verts = np.array(shape.geometry.verts).reshape(-1, 3)
            triangles.append(verts[np.array(shape.geometry.faces).reshape(-1, 3)])
        if not iterator.next():
            break
triangles = np.concatenate(triangles)
A, AB, AC = triangles[:, 0], triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
print(f"Building: {len(triangles):,} triangles")


def blocked(origin, directions):
    """For each direction from the origin, does the ray hit a triangle? (Moller-Trumbore, all at once.)"""
    result = np.zeros(len(directions), bool)
    for i, d in enumerate(directions):
        p = np.cross(d, AC)
        det = np.einsum("ij,ij->i", AB, p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        t0 = origin - A
        u = np.einsum("ij,ij->i", t0, p) * inv
        q = np.cross(t0, AB)
        v = (q @ d) * inv
        t = np.einsum("ij,ij->i", AC, q) * inv
        result[i] = np.any(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4))
    return result


# Each window: the inside centre of its opening, and which way it faces.
FACING = {"north": np.array([0, 1.0]), "south": np.array([0, -1.0]), "east": np.array([1.0, 0]),
          "west": np.array([-1.0, 0])}
storey = next(s for s in model.by_type("IfcBuildingStorey") if s.Name == "Level 5")
windows = {}
for w in U.get_decomposition(storey):
    if not glazed(w):
        continue
    verts = np.array(ifcopenshell.geom.create_shape(settings, w).geometry.verts).reshape(-1, 3)
    out = FACING[w.Name.split()[-2]]                                  # "Level 5 window north 3"
    centre = (verts.min(0) + verts.max(0)) / 2
    depth = np.abs((verts.max(0) - verts.min(0))[:2] @ np.abs(out))
    inside = centre[:2] - out * (depth / 2 + 0.02)                    # just inside the frame
    windows[w] = (np.array([*inside, centre[2]]), out)


def plan(element):
    geometry = ifcopenshell.geom.create_shape(settings, element).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    tris = [shapely.geometry.Polygon(verts[f][:, :2]) for f in np.array(geometry.faces).reshape(-1, 3)]
    return shapely.ops.unary_union([t for t in tris if t.area > 1e-6])


spaces = {s.Name: s for s in U.get_decomposition(storey) if s.is_a("IfcSpace") and "apartment" in (s.LongName or "")}
outlines = {n: plan(s) for n, s in spaces.items()}
outlines_option = {n: o for n, o in outlines.items() if n not in MERGE}
outlines_option["05.05+06"] = shapely.ops.unary_union([outlines[n] for n in MERGE]).buffer(0.2).buffer(-0.2)


def owner(outline):
    near = outline.buffer(0.5)
    return [w for w in windows if near.contains(shapely.geometry.Point(windows[w][0][:2]))
            or near.intersects(plan(w))]


owners = {n: owner(o) for n, o in outlines.items()}
owners_option = {n: owner(o) for n, o in outlines_option.items()}
STEP = 5                                                            # minutes

for date in dates:
    times, directions = [], []
    for minute in range(0, 24 * 60, STEP):
        when = dt.datetime(date.year, date.month, date.day, tzinfo=dt.timezone.utc) + dt.timedelta(minutes=minute)
        alt, az = sun(when)
        if alt <= args.min_altitude:
            continue
        horizontal = math.cos(math.radians(alt)) * (math.sin(math.radians(az)) * east
                                                    + math.cos(math.radians(az)) * north)
        times.append(when)
        directions.append(np.array([*horizontal, math.sin(math.radians(alt))]))
    lit = {}
    for w, (origin, out) in windows.items():
        facing = [i for i, d in enumerate(directions) if d[:2] @ out > 0]
        if not facing:
            lit[w] = set()
            continue
        hits = blocked(origin, [directions[i] for i in facing])
        lit[w] = {i for i, hit in zip(facing, hits) if not hit}
    print(f"\n{date:%d %B %Y}: sun above {args.min_altitude:g}° for {len(times) * STEP / 60:.1f} h; "
          f"hours of possible sun at the windows")
    for title, group in (("As designed", owners), ("Option", owners_option)):
        print(title)
        for name in sorted(group):
            slots = set().union(*(lit[w] for w in group[name])) if group[name] else set()
            best = max(group[name], key=lambda w: len(lit[w]))
            use = spaces[name].LongName if name in spaces else "4-room apartment north"
            print(f"  {name:<9}{use:<28}{len(group[name]):2d} windows  {len(slots) * STEP / 60:4.1f} h"
                  f"  (best window {len(lit[best]) * STEP / 60:.1f} h)")
