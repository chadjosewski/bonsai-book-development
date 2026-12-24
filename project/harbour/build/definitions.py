"""Shared definitions for the Rheinhafen Quarter build scripts.

Sections 2-10 of project/harbour/BRIEF.md as data, so that every discipline model
(ARC, STR, MEC, PLU, ELE, SIT) is built on the same grid, levels and types. The
brief is the specification: change it first, then this module. Running this file
checks the two against each other:

    python project/harbour/build/definitions.py

Lengths are metres in project coordinates: origin at grid intersection A/1 of
Building A, x along the street (grid 1 to 7, eastwards), y across it (grid A to D,
from the street towards the quay), z from the street level, ±0.00 = 107.50 m NHN.

Licence: GPL-3.0-or-later.
"""
from __future__ import annotations

import math
import pathlib
import re
import sys
from dataclasses import dataclass, field

BRIEF = pathlib.Path(__file__).resolve().parents[1] / "BRIEF.md"

PROJECT = "Rheinhafen Quarter"
PREFIX = "RHQ"

# ---------------------------------------------------------------- § 2 site

CRS = "EPSG:25832"                      # ETRS89 / UTM zone 32N, as in the Core tier
ORIGIN = (451_560.0, 5_429_027.5, 107.50)   # A/1 in map coordinates (E, N, NHN height)
GRID_NORTH = 2.3                        # grid lines 1-7 run this many degrees east of the map's north
TRUE_NORTH = 1.80                       # ... and this many east of true north (UTM convergence 0.50°)
STREET_FALL_TO_QUAY = 0.80              # the ground falls this much from street to quay


def map_x_axis() -> tuple[float, float]:
    """IfcMapConversion's XAxisAbscissa and XAxisOrdinate: the project x axis (along the street,
    2.3° clockwise from east) in map coordinates."""
    angle = math.radians(-GRID_NORTH)
    return (round(math.cos(angle), 9), round(math.sin(angle), 9))


PLOT = (98.0, 46.0)                     # along the street x across it
BUILDING_LINE_SETBACK = 3.0             # grid A and the warehouse's south wall, back from the street
WEST_MARGIN = 1.5                       # grid 1 to the west boundary


def plot_boundary() -> list[tuple[float, float]]:
    """The plot's corners, anticlockwise from the south-west, in project coordinates."""
    x0, y0 = -WEST_MARGIN, -BUILDING_LINE_SETBACK
    return [(x0, y0), (x0 + PLOT[0], y0), (x0 + PLOT[0], y0 + PLOT[1]), (x0, y0 + PLOT[1])]


# ---------------------------------------------------------------- § 3 buildings

@dataclass(frozen=True)
class Storey:
    name: str
    elevation: float            # finished floor level
    height: float | None        # floor to floor; None for the roof
    use: str


# Building A: the grid. Lines are named as in the brief: numbers along the street, letters across.
GRID_X = {str(n): 8.0 * (n - 1) for n in range(1, 8)}          # 1-7 at 8.0 m
GRID_Y = {"A": 0.0, "B": 6.0, "C": 10.8, "D": 16.8}            # 6.0, 4.8, 6.0 m; corridor bay B-C
FOOTPRINT_A = (48.0, 16.8)
BASEMENT = (48.0, 32.0)                 # extends 15.2 m north of grid D, under the yard

STOREYS_A = [
    Storey("B1", -3.40, 3.40, "Car park (21 spaces), plant, bike store, stores"),
    Storey("Ground floor", 0.00, 4.50, "Three shops, entrance lobbies, refuse store"),
    Storey("Level 1", 4.50, 3.40, "Offices; bridge to the warehouse"),
    Storey("Level 2", 7.90, 3.40, "Offices"),
    Storey("Level 3", 11.30, 3.40, "Offices"),
    Storey("Level 4", 14.70, 3.40, "Apartments"),
    Storey("Level 5", 18.10, 3.40, "Apartments"),
    Storey("Roof", 21.50, None, "Green roof, plant enclosure, photovoltaic array"),
]
CORES = {"West core": "2", "East core": "6"}   # at grid 2 (offices) and grid 6 (apartments, to the roof)
# Each core fills one bay on the north side, between grid C and the north façade (grid D).
CORE_BAYS = {"West core": ("2", "3"), "East core": ("5", "6")}
CORE_TOPS = {"West core": "Level 3", "East core": "Roof"}   # the highest storey each core serves
CORE_WALL_TOP = 3.0                     # the east core's stair and lift housing above the roof
STAIR_WIDTH = 2.5                       # two 1.2 m flights and a 0.1 m gap
FLIGHT_WIDTH = 1.2
LIFT_SHAFT = 2.5                        # square, inside the shaft walls
LANDING_MIN = 1.2
GOING_MAX = 0.28
RISER_MAX = 0.175


def stair_geometry(floor_to_floor: float, run: float) -> tuple[int, float, float, float]:
    """Risers per storey, riser height, going and landing depth for a dog-leg stair in a core
    `run` metres deep: the fewest risers no taller than RISER_MAX, an even number for two equal
    flights, goings up to GOING_MAX, and what's left split between the two landings."""
    risers = math.ceil(floor_to_floor / RISER_MAX)
    risers += risers % 2
    treads = risers // 2 - 1
    going = min(GOING_MAX, round((run - 2 * LANDING_MIN) / treads, 3))
    landing = (run - treads * going) / 2
    return risers, floor_to_floor / risers, going, landing
CAR_PARK_SPACES = 38
OFFICE_NET_AREA = 680.0                 # m² per floor, about
APARTMENTS = {"2-room": (4, 66.0), "3-room": (4, 88.0), "4-room": (4, 120.0)}   # count, m² each
APARTMENTS_PER_FLOOR = 6
SHOPS = 3
NO_COLUMNS_AT = ["4/A", "4/B"]          # the double-width shop, bays 3-5, on the ground floor

# Building B: the warehouse, 9.0 m east of Building A, its south wall on grid A.
GAP = 9.0
FOOTPRINT_B = (32.0, 14.0)
ORIGIN_B = (FOOTPRINT_A[0] + GAP, 0.0)  # its south-west corner
WAREHOUSE_WALLS = {"Ground floor": 0.510, "First floor": 0.380}   # existing brick
GALLERY_LENGTH = 12.0                   # the kept 1928 floor, from the west gable
STOREYS_B = [
    Storey("Market hall", 0.00, 4.20, "Market hall, double-height except under the gallery"),
    Storey("Gallery", 4.20, None, "Café and events, on the kept 1928 floor"),
]
EAVES_B = 8.40
# The hall roof's ties, one per rafter pair (roof_ties.py). Lengths in metres.
TIE_LEVEL = 8.36                        # the bar's axis above ±0.00
TIE_END = 1.10                          # the bar's end, in from the wall's outer face
TIE_GUSSET_FOOT = 0.60                  # the gusset's outer edge, in from the wall's outer face
TIE_TURNBUCKLE = 0.36                   # the turnbuckle's length
WAREHOUSE_BAY = 4.0                     # the 1928 structure: 8 bays of 4.0 m east-west
SHED = (77.0, 89.0, 14.0, 19.5)         # the lean-to shed against the north wall, x0, x1, y0, y1 (demolished)
SHED_HEIGHTS = (4.0, 3.0)               # its roof at the warehouse wall and at its north wall
INTERNAL_WALLS_B = [69.0, 81.0]         # the two 1928 cross walls on the ground floor (removed)
RIDGE_B = 11.40                         # ridge east-west, gables at the east and west ends


def roof_pitch_b() -> float:
    """The warehouse roof's pitch in degrees."""
    return math.degrees(math.atan2(RIDGE_B - EAVES_B, FOOTPRINT_B[1] / 2))


# The bridge: level 1 of Building A to the warehouse gallery, from the corridor centre to the gable centre.
BRIDGE_LENGTH = 9.0
BRIDGE_WIDTH = 3.0
BRIDGE_Y = (GRID_Y["B"] + GRID_Y["C"]) / 2
BRIDGE_START = (FOOTPRINT_A[0], BRIDGE_Y, 4.50)
BRIDGE_END = (ORIGIN_B[0], ORIGIN_B[1] + FOOTPRINT_B[1] / 2, 4.20)
BRIDGE_SHIFT = BRIDGE_END[1] - BRIDGE_START[1]
BRIDGE_RUN = math.hypot(BRIDGE_LENGTH, BRIDGE_SHIFT)


def bridge_slope() -> float:
    """Fall per metre east. The walking gradient uses BRIDGE_RUN."""
    return (BRIDGE_START[2] - BRIDGE_END[2]) / BRIDGE_LENGTH


# ---------------------------------------------------------------- § 4 structure

FLAT_SLAB = 0.250
COLUMN = (0.400, 0.400)
CORE_WALL = 0.250
BASEMENT_WALL = 0.300
RAFT = 0.400
PODIUM_SLAB = 0.250
ROOF_SLAB = 0.280
TRANSFER_BEAM = (0.600, 0.900)
TRANSFER_BEAMS = [("A", "3", "5"), ("B", "3", "5")]   # along grids A and B, grid 3 to grid 5, at level 1
ANALYSIS_FRAMES = ["2", "4"]
LOAD_CASES = ["Dead", "Imposed", "Snow", "Wind"]


BASEMENT_COLUMN_ROW = 26.5              # y of the podium's columns, on grids 1-4; no grid line. In the line
                                        # between the car park's ramps, which carries it from x 31.5 east

# The car park's two ramps (design/b1-ramp.md, approved 2026-12-14). Both run along the north wall,
# side by side, at 15 % with transitions at 7.5 %, and leave through the east wall into an open cut.
RAMP_GRADIENT, RAMP_CREST, RAMP_SAG = 0.15, 1.5, 2.5   # GaVO BW § 3(1), (4)
RAMP_CLEAR = 2.50                       # headroom under the podium's edge, at x = 48
RAMP_WALL_X0 = 31.5                     # the wall between the ramps starts here and runs east
RAMP_DIVIDER = (26.4, 26.7)             # y of that wall's faces (BW-300)
RAMP_IN = (26.7, 31.7)                  # inbound lane, west and down
RAMP_OUT = (20.9, 26.4)                 # outbound lane, east and up
RAMP_GUARD = 1.10                       # walls of the open cut stand this far above the yard


def ramp_profile():
    """The ramps' long section: x where each part starts and ends, west to east, and the level at each.
    Returns [(x, z), ...]: the foot, the end of the sag, the start of the crest, the top."""
    b1, yard = -3.40, 0.0
    soffit = yard - PODIUM_SLAB
    g = RAMP_GRADIENT
    z_wall = soffit - RAMP_CLEAR
    x_crest = BASEMENT[0] + (yard - RAMP_CREST * g / 2 - z_wall) / g
    x_top = x_crest + RAMP_CREST
    main = (yard - b1 - (RAMP_CREST + RAMP_SAG) * g / 2) / g
    x_sag = x_crest - main
    x_foot = x_sag - RAMP_SAG
    return [(x_foot, b1), (x_sag, b1 + RAMP_SAG * g / 2), (x_crest, yard - RAMP_CREST * g / 2), (x_top, yard)]


def core_intersections() -> set[str]:
    """Grid intersections on a core's outline: the core walls carry the load there."""
    found = set()
    for first, second in CORE_BAYS.values():
        found |= {f"{x}/{y}" for x in (first, second) for y in ("C", "D")}
    return found


def columns_a() -> list[str]:
    """Grid intersections that carry a column on a typical floor: every one outside the cores.
    The ground floor leaves out NO_COLUMNS_AT as well."""
    return [f"{x}/{y}" for x in GRID_X for y in GRID_Y if f"{x}/{y}" not in core_intersections()]


def column_position(tag: str, wall: float) -> tuple[float, float]:
    """Where the column at grid intersection `tag` stands, in plan. Inner columns are centred on
    the grid; edge columns are pulled inside the façade, flush with the inner face of a wall
    `wall` thick whose outer face is on the grid."""
    x_tag, y_tag = tag.split("/")
    x, y = GRID_X[x_tag], GRID_Y[y_tag]
    inset = wall + COLUMN[0] / 2
    if x_tag == min(GRID_X, key=GRID_X.get):
        x += inset
    elif x_tag == max(GRID_X, key=GRID_X.get):
        x -= inset
    if y_tag == "A":
        y += inset
    elif y_tag == "D":
        y -= inset
    return (x, y)


# ---------------------------------------------------------------- § 5 envelope and types

CURTAIN_WALL_MODULE = 1.35
CURTAIN_WALL_FLOORS = ["Ground floor", "Level 1", "Level 2", "Level 3"]
CURTAIN_WALL_RETURN_TO = "B"            # turns both corners and returns to grid B
CURTAIN_WALL_DEPTH = 0.20               # outer face on the grid, inner face this far inside
MULLION = (0.06, 0.20)                  # width across the façade, depth
GLASS = 0.04                            # triple glazing unit
PARAPET = 1.10                          # above the roof slab


def curtain_wall_panels(run: float) -> list[float]:
    """Panel widths along a curtain wall run: full modules, with an equal make-up panel at each
    end no narrower than 3/4 of a module, as the 1.35 m module divides neither 48.0 m nor 6.0 m."""
    full = int((run - 1.5 * CURTAIN_WALL_MODULE) // CURTAIN_WALL_MODULE)
    end = (run - full * CURTAIN_WALL_MODULE) / 2
    return [end] + [CURTAIN_WALL_MODULE] * full + [end]
WINDOWS_PER_BAY = 2
WINDOW_CENTRES = (2.0, 6.0)             # in each 8 m bay, from its west (or east) grid line
WINDOW_SETBACK = 0.17                   # the frame's outer face, behind the render and insulation
ENTRANCES = {                           # ground floor units along the south façade, west to east
    "West shop": ("1", "2"), "Office lobby": ("2", "3"), "Double shop": ("3", "5"),
    "Apartment lobby": ("5", "6"), "East shop": ("6", "7")}


def entrance_panels() -> dict[str, list[int]]:
    """The curtain wall modules, counted from 0 after the west make-up panel, that become doors:
    the module nearest each unit's centre, or the pair either side of it where the centre falls on
    a joint (the double shop's)."""
    end = curtain_wall_panels(FOOTPRINT_A[0])[0]
    panels = {}
    for unit, (first, second) in ENTRANCES.items():
        k = ((GRID_X[first] + GRID_X[second]) / 2 - end) / CURTAIN_WALL_MODULE - 0.5
        below = int(k)
        panels[unit] = [below, below + 1] if abs(k - below - 0.5) < 0.01 else [round(k)]
    return panels


def window_positions(storey: str) -> list[tuple[str, str, float]]:
    """(façade, type, centre along the façade from its west or south end) for Building A's punched
    windows and service doors on `storey`: two per 8 m bay on the north, skipping a core's bay where
    the core reaches; one centred in each gable bay beyond the curtain wall; two per bay on the south
    above it, where each apartment's balcony has a door in place of one of its two French windows.
    The ground floor's north bays have a service door and a window each."""
    if storey not in WINDOWS_BY_FLOOR:
        return []
    types = WINDOWS_BY_FLOOR[storey]
    names = [s.name for s in STOREYS_A]
    cores = [bay for core, bay in CORE_BAYS.items() if names.index(storey) <= names.index(CORE_TOPS[core])]
    xs = sorted(GRID_X.values())
    out = []
    for a, b in zip(xs, xs[1:]):
        bay = tuple(str(int(x / 8.0) + 1) for x in (a, b))
        if bay not in cores:
            for i, c in enumerate(WINDOW_CENTRES):
                balcony_door = storey in BALCONY_FLOORS and round(a + c, 6) in BALCONY_DOORS["north"]
                out.append(("north", BALCONY_DOOR if balcony_door else types[i % len(types)], a + c))
        if storey not in CURTAIN_WALL_FLOORS:
            for c in WINDOW_CENTRES:
                balcony_door = storey in BALCONY_FLOORS and round(a + c, 6) in BALCONY_DOORS["south"]
                out.append(("south", BALCONY_DOOR if balcony_door else types[-1], a + c))
    ys = sorted(GRID_Y.values())
    gable_from = 0 if storey not in CURTAIN_WALL_FLOORS else ys.index(GRID_Y[CURTAIN_WALL_RETURN_TO])
    for a, b in zip(ys[gable_from:], ys[gable_from + 1:]):
        for side in ("east", "west"):
            out.append((side, types[-1], (a + b) / 2))
    return out


@dataclass(frozen=True)
class Layer:
    material: str
    thickness: float


@dataclass(frozen=True)
class Type:
    name: str
    ifc_class: str
    description: str
    layers: list[Layer] = field(default_factory=list)
    size: tuple[float, ...] = ()        # profile or opening size, where there are no layers
    predefined_type: str | None = None
    sill: float | None = None
    step: int = 1                       # the build step (and checkpoint) that adds the type


TYPES = [
    Type("BW-300", "IfcWallType", "Basement wall", [Layer("Waterproof concrete", 0.300)]),
    Type("CW-250", "IfcWallType", "Core wall", [Layer("Concrete", 0.250)]),
    Type("EW-385", "IfcWallType", "External wall, ETICS",
         [Layer("Render", 0.010), Layer("Mineral wool", 0.160), Layer("Concrete", 0.200), Layer("Gypsum plaster", 0.015)]),
    Type("IW-100", "IfcWallType", "Partition", [Layer("Metal stud with gypsum board", 0.100)]),
    Type("MW-510", "IfcWallType", "Existing brick wall, ground floor", [Layer("Brick", 0.510)]),
    Type("MW-380", "IfcWallType", "Existing brick wall, first floor", [Layer("Brick", 0.380)]),
    Type("RF-400", "IfcSlabType", "Raft", [Layer("Waterproof concrete", 0.400)], predefined_type="BASESLAB"),
    Type("SL-250", "IfcSlabType", "Floor slab", [Layer("Concrete", 0.250)], predefined_type="FLOOR"),
    Type("RS-280", "IfcSlabType", "Roof slab", [Layer("Concrete", 0.280)], predefined_type="ROOF"),
    Type("CO-400", "IfcColumnType", "Column", size=COLUMN),
    Type("TB-600x900", "IfcBeamType", "Transfer beam", size=TRANSFER_BEAM),
    Type("CWP-1350", "IfcCurtainWallType", "Curtain wall module", size=(CURTAIN_WALL_MODULE,)),
    Type("MU-60x200", "IfcMemberType", "Curtain wall mullion and transom", size=MULLION, predefined_type="MULLION", step=5),
    Type("GL-40", "IfcPlateType", "Curtain wall glass, triple glazing", [Layer("Glass", GLASS)], predefined_type="CURTAIN_PANEL", step=5),
    Type("W-135-200", "IfcWindowType", "Office window", size=(1.35, 2.00), sill=0.90),
    Type("W-135-240", "IfcWindowType", "Apartment French window with guard rail", size=(1.35, 2.40), sill=0.10),
    Type("W-135-120", "IfcWindowType", "Back-of-house window", size=(1.35, 1.20), sill=1.20),
    Type("D-135-230", "IfcDoorType", "Service door", size=(1.35, 2.30), sill=0.00),
    Type("D-135-250", "IfcDoorType", "Apartment balcony door", size=(1.35, 2.50), sill=0.00, step=6),
    Type("D-129-230", "IfcDoorType", "Entrance door in the curtain wall", size=(1.29, 2.30), sill=0.00),
    Type("D-100-210", "IfcDoorType", "Core door", size=(1.00, 2.10), sill=0.00),
    Type("DP-100-210", "IfcDoorType", "Door in a partition", size=(1.00, 2.10), sill=0.00),
    Type("BS-200", "IfcSlabType", "Balcony, precast", [Layer("Concrete", 0.200)], predefined_type="FLOOR"),
    Type("LD-250", "IfcSlabType", "Stair landing", [Layer("Concrete", 0.250)], predefined_type="LANDING", step=4),
    Type("MW-240", "IfcWallType", "Existing brick wall, internal and shed", [Layer("Brick", 0.240)], step=8),
    Type("GS-150", "IfcSlabType", "Existing ground slab", [Layer("Concrete", 0.150)], predefined_type="FLOOR", step=8),
    Type("TF-250", "IfcSlabType", "Existing timber floor", [Layer("Timber", 0.250)], predefined_type="FLOOR", step=8),
    Type("RT-60", "IfcSlabType", "Existing roof, clay tiles on battens", [Layer("Clay tiles", 0.060)], predefined_type="ROOF", step=8),
    Type("CS-20", "IfcSlabType", "Existing roof, corrugated steel sheet", [Layer("Steel", 0.020)], predefined_type="ROOF", step=8),
    Type("SB-150x300", "IfcBeamType", "Existing steel beam", size=(0.15, 0.30), step=8),
    Type("CI-200", "IfcColumnType", "Existing cast-iron column", size=(0.20, 0.20), step=8),
    Type("TM-100x250", "IfcMemberType", "Existing roof truss member, timber", size=(0.10, 0.25), predefined_type="MEMBER", step=8),
    Type("W-EX-160-280", "IfcWindowType", "Existing window, ground floor", size=(1.60, 2.80), sill=0.90, step=8),
    Type("W-EX-160-300", "IfcWindowType", "Existing window, first floor", size=(1.60, 3.00), sill=0.80, step=8),
    Type("HEA-200", "IfcMemberType", "New roof rafter, steel HEA 200, black", size=(0.20, 0.19, 0.0065, 0.010), predefined_type="RAFTER", step=9),
    Type("TR-40", "IfcMemberType", "Roof tie bar, round steel 40 mm, black", size=(0.04,), predefined_type="MEMBER", step=9),
    Type("TN-72", "IfcMemberType", "Roof tie turnbuckle, steel 72 mm, black", size=(0.072,), predefined_type="MEMBER", step=9),
    Type("TR-24", "IfcMemberType", "Roof tie hanger, round steel 24 mm, black", size=(0.024,), predefined_type="MEMBER", step=9),
    Type("GP-20", "IfcPlateType", "Roof tie gusset plate, steel 20 mm, black", [Layer("Steel", 0.020)], predefined_type="SHEET", step=9),
    Type("HEA-300", "IfcBeamType", "New ridge beam, steel HEA 300, black", size=(0.30, 0.29, 0.0085, 0.014), predefined_type="BEAM", step=9),
    Type("SC-200", "IfcColumnType", "New steel column, SHS 200", size=(0.20, 0.20), step=9),
    Type("HEB-200", "IfcBeamType", "Bridge truss chord and bearing beam, steel HEB 200, dark brown", size=(0.20, 0.20, 0.009, 0.015),
         predefined_type="BEAM", step=9),
    Type("SHS-120", "IfcMemberType", "Bridge truss diagonal and post, steel SHS 120, dark brown", size=(0.12, 0.12),
         predefined_type="MEMBER", step=9),
    Type("BF-200", "IfcSlabType", "Bridge floor, concrete on steel deck",
         [Layer("Screed", 0.050), Layer("Concrete", 0.150)], predefined_type="FLOOR", step=9),
    Type("BR-200", "IfcSlabType", "Bridge roof, dark brown standing-seam steel on insulation, timber lining",
         [Layer("Timber", 0.030), Layer("Mineral wool", 0.140), Layer("Steel", 0.030)], predefined_type="ROOF", step=9),
    Type("RM-300", "IfcSlabType", "New roof, dark brown standing-seam steel on insulation, timber lining",
         [Layer("Steel", 0.030), Layer("Mineral wool", 0.240), Layer("Timber", 0.030)], predefined_type="ROOF", step=9),
    Type("GN-350", "IfcSlabType", "New ground slab, insulated",
         [Layer("Screed", 0.080), Layer("XPS insulation", 0.120), Layer("Concrete", 0.150)], predefined_type="FLOOR", step=9),
    Type("D-EX-360-315", "IfcDoorType", "1928 loading pair under a segmental arch", size=(3.60, 3.15), sill=0.00, step=8),
    Type("D-360-315", "IfcDoorType", "Glazed hall entrance with sidelights and fanlight", size=(3.60, 3.15), sill=0.00, step=9),
    Type("D-220-260", "IfcDoorType", "Glazed bridge pair", size=(2.20, 2.60), sill=0.00, step=9),
    Type("W-ST-160-280", "IfcWindowType", "New steel window, ground floor", size=(1.60, 2.80), sill=0.90, step=9),
    Type("W-ST-160-300", "IfcWindowType", "New steel window, first floor", size=(1.60, 3.00), sill=0.80, step=9),
    Type("RC-250", "IfcCoveringType", "Warm roof on the roof slab, bitumen membrane on EPS insulation",
         [Layer("Bitumen membrane", 0.010), Layer("EPS insulation", 0.240)], predefined_type="ROOFING", step=28),
    Type("RP-250", "IfcRampFlightType", "Car park ramp", [Layer("Waterproof concrete", 0.250)], predefined_type="STRAIGHT", step=2),
]
TYPES_BY_NAME = {t.name: t for t in TYPES}


def thickness(type_name: str) -> float:
    return round(sum(layer.thickness for layer in TYPES_BY_NAME[type_name].layers), 6)


WINDOWS_BY_FLOOR = {
    "Ground floor": ["D-135-230", "W-135-120"],
    "Level 1": ["W-135-200"], "Level 2": ["W-135-200"], "Level 3": ["W-135-200"],
    "Level 4": ["W-135-240"], "Level 5": ["W-135-240"],
}

# ---------------------------------------------------------------- § 3 interiors

PARTITION = 0.10
BALCONY_DEPTH = 1.8
BALCONY_DROP = 0.10                     # the balcony's top below the floor inside
GUARD_RAIL = 1.10                       # above the floor it guards (DIN 18065 / LBO: 1.10 m above 12 m)
# The steel railing on the balconies and in the French windows, in metres (bar_railings.py).
BAR_SPACING = 0.11                      # bars at most this far apart, centre to centre
BAR_SIZE = 0.012                        # square bar
BAR_POST = 0.04                         # square post at each end and corner
BAR_RAIL = (0.04, 0.02)                 # top and bottom rail, width and depth
BAR_FOOT = 0.08                         # the bottom rail's underside above the slab or sill


def _rect(x0, y0, x1, y1):
    return (GRID_X[x0] if isinstance(x0, str) else x0, GRID_Y[y0] if isinstance(y0, str) else y0,
            GRID_X[x1] if isinstance(x1, str) else x1, GRID_Y[y1] if isinstance(y1, str) else y1)


# Per floor plan, through walls first: the spaces (number suffix, long name, rectangle in plan, rectangles taken out),
# the partitions (name, start, end, offset of the wall's centre from the line) and the doors in
# them (partition name, centre). Cores, external walls, columns and partitions are cut out of
# each space's rectangle, so the rectangles run on grid lines.
PLANS = {
    "Ground floor": {
        "spaces": [
            ("West shop", _rect("1", "A", "2", "C"), []),
            ("Office lobby", _rect("2", "A", "3", "C"), []),
            ("Double shop", _rect("3", "A", "5", "C"), []),
            ("Apartment lobby", _rect("5", "A", "6", "C"), []),
            ("East shop", _rect("6", "A", "7", "C"), []),
            ("West shop back of house", _rect("1", "C", "2", "D"), []),
            ("Refuse store", _rect("3", "C", "4", "D"), []),
            ("Double shop back of house", _rect("4", "C", "5", "D"), []),
            ("East shop back of house", _rect("6", "C", "7", "D"), []),
        ],
        "partitions": [
            ("partition 2", (8.0, 0.0), (8.0, 10.8), 0.0), ("partition 3", (16.0, 0.0), (16.0, 10.8), 0.0),
            ("partition 5", (32.0, 0.0), (32.0, 10.8), 0.0), ("partition 6", (40.0, 0.0), (40.0, 10.8), 0.0),
            ("partition C west", (0.0, 10.8), (8.0, 10.8), 0.05),
            ("partition C centre", (16.0, 10.8), (32.0, 10.8), 0.05),
            ("partition C east", (40.0, 10.8), (48.0, 10.8), 0.05),
            ("partition 4 north", (24.0, 10.8), (24.0, 16.8), 0.0),
        ],
        "doors": [("partition C west", (4.0, 10.85)), ("partition C centre", (28.0, 10.85)),
                  ("partition C east", (44.0, 10.85))],
    },
    "Offices": {
        "spaces": [
            ("Office lobby", _rect("2", "B", "4", "C"), []),
            ("Meeting room", _rect("3", "C", "4", "D"), []),
            ("Office west", _rect("1", "A", "4", "D"), [_rect("2", "B", "4", "C"), _rect("3", "C", "4", "D")]),
            ("Office east", _rect("4", "A", "7", "D"), []),
        ],
        "partitions": [
            ("partition 4", (24.0, 0.0), (24.0, 16.8), 0.0), ("partition B", (8.0, 6.0), (24.0, 6.0), 0.0),
            ("partition C", (16.0, 10.8), (24.0, 10.8), 0.05), ("partition 2", (8.0, 6.0), (8.0, 10.8), 0.0),
        ],
        "doors": [("partition 2", (8.0, 8.4)), ("partition 4", (24.0, 8.4)), ("partition C", (20.0, 10.85))],
    },
    "Apartments": {
        "spaces": [
            ("4-room apartment west", _rect("1", "A", "2", "D"), []),
            ("3-room apartment west", _rect("2", "A", "4", "B"), []),
            ("3-room apartment east", _rect("4", "A", "6", "B"), []),
            ("4-room apartment east", _rect("6", "A", "7", "D"), []),
            ("2-room apartment west", _rect("2", "C", 20.0, "D"), []),
            ("2-room apartment east", _rect(20.0, "C", "5", "D"), []),
            ("Corridor", _rect("2", "B", "6", "C"), []),
        ],
        "partitions": [
            ("partition 2", (8.0, 0.0), (8.0, 16.8), 0.0), ("partition 6", (40.0, 0.0), (40.0, 10.8), 0.0),
            ("partition B", (8.0, 6.0), (40.0, 6.0), 0.0), ("partition C", (8.0, 10.8), (32.0, 10.8), 0.05),
            ("partition 4", (24.0, 0.0), (24.0, 6.0), 0.0), ("partition 2-room", (20.0, 10.8), (20.0, 16.8), 0.0),
        ],
        "doors": [("partition 2", (8.0, 8.4)), ("partition 6", (40.0, 8.4)),
                  ("partition B", (18.0, 6.0)), ("partition B", (30.0, 6.0)),
                  ("partition C", (14.0, 10.85)), ("partition C", (26.0, 10.85))],
    },
}
PLAN_OF = {"Ground floor": "Ground floor", "Level 1": "Offices", "Level 2": "Offices", "Level 3": "Offices",
           "Level 4": "Apartments", "Level 5": "Apartments"}

# Balconies on levels 4 and 5, one precast slab per apartment in front of its living room, spanning
# the room's two openings, one of which is a door (BALCONY_DOORS, from the façade's west end). No two
# touch: neighbours stand BALCONY_GAP apart. The south balconies stop half the gap short of their
# bay's grid lines, the corner ones wrap round to grid B, and the 2-room apartments' stand either
# side of x 20, over the yard. The bedrooms' French windows open onto no balcony and get guard
# rails. Outlines in plan, anticlockwise; railings along the free edges, the ends included.
BALCONY_DOOR = "D-135-250"
BALCONY_FLOORS = ("Level 4", "Level 5")
BALCONY_GAP = 1.0
BALCONY_DOORS = {"south": (2.0, 22.0, 26.0, 46.0), "north": (14.0, 26.0)}
_d, _g, _y = BALCONY_DEPTH, BALCONY_GAP / 2, GRID_Y["D"]
BALCONIES = {
    "4-room apartment west": [(-_d, -_d), (8.0 - _g, -_d), (8.0 - _g, 0.0), (0.0, 0.0), (0.0, 6.0), (-_d, 6.0)],
    "3-room apartment west": [(16.0 + _g, -_d), (24.0 - _g, -_d), (24.0 - _g, 0.0), (16.0 + _g, 0.0)],
    "3-room apartment east": [(24.0 + _g, -_d), (32.0 - _g, -_d), (32.0 - _g, 0.0), (24.0 + _g, 0.0)],
    "4-room apartment east": [(40.0 + _g, -_d), (48.0 + _d, -_d), (48.0 + _d, 6.0), (48.0, 6.0), (48.0, 0.0),
                              (40.0 + _g, 0.0)],
    "2-room apartment west": [(12.5, _y), (20.0 - _g, _y), (20.0 - _g, _y + _d), (12.5, _y + _d)],
    "2-room apartment east": [(20.0 + _g, _y), (27.5, _y), (27.5, _y + _d), (20.0 + _g, _y + _d)],
}


def on_balcony(storey: str, side: str, centre: float) -> bool:
    """Whether the French window or door centred `centre` along `side` opens onto a balcony."""
    if storey not in BALCONY_FLOORS:
        return False
    if side in ("south", "north"):
        return any(min(p[0] for p in o) < centre < max(p[0] for p in o) for name, o in BALCONIES.items()
                   if name.startswith("2-room") == (side == "north"))
    return centre < GRID_Y["B"]


def balcony_railing(name: str) -> list[tuple[float, float]]:
    """The railing's path along a balcony's free edges, the posts' centre 40 mm in from the edge."""
    i = 0.04
    xs = [p[0] for p in BALCONIES[name]]
    x0, x1 = min(xs) + i, max(xs) - i
    if name == "4-room apartment west":
        return [(x1, 0.0), (x1, -_d + i), (x0, -_d + i), (x0, 6.0 - i), (0.0, 6.0 - i)]
    if name == "4-room apartment east":
        return [(x0, 0.0), (x0, -_d + i), (x1, -_d + i), (x1, 6.0 - i), (48.0, 6.0 - i)]
    wall, edge = (_y, _y + _d - i) if name.startswith("2-room") else (0.0, -_d + i)
    return [(x0, wall), (x0, edge), (x1, edge), (x1, wall)]


# ---------------------------------------------------------------- § 6 services

SYSTEMS = {
    "MEC": ["Office supply air", "Office extract air", "Apartment MVHR", "Car park extract",
            "District heating", "Underfloor heating", "Ceiling heating and cooling"],
    "PLU": ["Cold water", "Hot water", "Soil and vent", "Rainwater", "Sprinklers"],
    "ELE": ["Power", "Lighting", "Cable containment", "Photovoltaics"],
}

# ---------------------------------------------------------------- § 7 models

@dataclass(frozen=True)
class Model:
    code: str
    name: str
    originator: str
    author: str


MODELS = [
    Model("ARC", "Architecture", "KMU", "KMU Architekten"),
    Model("STR", "Structure", "SRG", "Statik Rhein GmbH"),
    Model("MEC", "Mechanical", "HTS", "Haustechnik Süd"),
    Model("PLU", "Plumbing", "HTS", "Haustechnik Süd"),
    Model("ELE", "Electrical", "EPK", "Elektroplan KA"),
    Model("SIT", "Site", "VMW", "Vermessung Weber"),
]


def file_name(model: str, originator: str | None = None, volume: str = "A", level: str = "ZZ", number: int = 1) -> str:
    """RHQ-<originator>-<volume>-<level>-M3-<discipline>-<number>.ifc"""
    originator = originator or next(m.originator for m in MODELS if m.code == model)
    return f"{PREFIX}-{originator}-{volume}-{level}-M3-{model}-{number:04d}.ifc"


# ---------------------------------------------------------------- § 8 phases and stages

PHASES = ["Existing", "Demolition", "New"]
PHASE_PROPERTY = ("KMU_Phase", "Phase")      # property set, property
STAGES = {"Design": 3, "Tender": 6}           # HOAI stage numbers
REVISION_TAGS = ["design-issue-1", "design-issue-2", "tender-issue-1"]

# ---------------------------------------------------------------- § 9 standards

SCHEMA = "IFC4"
MVD = "DesignTransferView"
CLASSIFICATIONS = {"elements and spaces": "Uniclass 2015", "costs": "DIN 276", "areas": "DIN 277"}
IDS = {"Design": f"{PREFIX}-EIR-design.ids", "Tender": f"{PREFIX}-EIR-tender.ids"}

# ---------------------------------------------------------------- § 10 size

SIZE = {  # IFC elements per model: design stage, tender stage
    "ARC": (3_500, 9_000), "STR": (900, 1_600), "MEC": (1_200, 4_500),
    "PLU": (900, 3_500), "ELE": (1_000, 3_500), "SIT": (150, 300),
}
SIZE_TOLERANCE = 0.10
FEDERATED_RANGE = (15_000, 30_000)      # at the tender stage


# ---------------------------------------------------------------- checks

def _number(text: str) -> float:
    return float(text.replace("−", "-").replace("±", "").replace(",", "").replace("+", "").strip())


def _table_rows(text: str, heading: str) -> list[list[str]]:
    """The body rows of the table whose header row starts with `heading`."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(heading))
    rows, in_table = [], False
    for line in lines[start + 1:]:
        if line.startswith("|"):
            in_table = True
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not set("".join(cells)) <= set("- "):
                rows.append(cells)
        elif in_table:
            break
    return rows


def check(brief: pathlib.Path = BRIEF) -> list[str]:
    """Differences between this module and the brief, and arithmetic that doesn't add up."""
    text = brief.read_text(encoding="utf-8")
    problems = []

    def expect(ok, message):
        if not ok:
            problems.append(message)

    # Arithmetic within the module.
    expect(max(GRID_X.values()) == FOOTPRINT_A[0], "grid 1-7 doesn't span Building A's length")
    expect(round(max(GRID_Y.values()), 6) == FOOTPRINT_A[1], "grid A-D doesn't span Building A's depth")
    for below, above in zip(STOREYS_A, STOREYS_A[1:]):
        expect(round(below.elevation + below.height, 6) == above.elevation, f"{below.name} + its height isn't {above.name}")
    expect(round(roof_pitch_b()) == 23, f"warehouse pitch is {roof_pitch_b():.1f}°, the brief says about 23°")
    expect(abs(bridge_slope() - 1 / 30) < 1e-9, "the bridge doesn't fall 1:30")
    expect(BRIDGE_END[0] - BRIDGE_START[0] == BRIDGE_LENGTH, "the bridge doesn't span the gap")
    expect(ORIGIN_B[0] + FOOTPRINT_B[0] <= PLOT[0] - WEST_MARGIN, "the warehouse is off the plot")
    expect(round(-WEST_MARGIN + PLOT[0] - (ORIGIN_B[0] + FOOTPRINT_B[0]), 6) == 7.5, "east margin isn't 7.5 m")
    expect(BASEMENT[1] <= PLOT[1] - BUILDING_LINE_SETBACK, "the basement is off the plot")
    expect(sum(n for n, _ in APARTMENTS.values()) == APARTMENTS_PER_FLOOR * 2, "apartment counts don't add up")
    expect(thickness("EW-385") == 0.385, "EW-385 isn't 385 mm")
    expect(GRID_Y["D"] < BASEMENT_COLUMN_ROW < BASEMENT[1], "the podium's columns aren't under the yard")
    for run in (FOOTPRINT_A[0], GRID_Y[CURTAIN_WALL_RETURN_TO]):
        panels = curtain_wall_panels(run)
        expect(abs(sum(panels) - run) < 1e-9, f"curtain wall panels don't fill {run} m")
        expect(0.75 * CURTAIN_WALL_MODULE <= panels[0] <= 1.5 * CURTAIN_WALL_MODULE, f"end panels of {panels[0]:.3f} m on {run} m")
    expect(RAMP_DIVIDER[0] < BASEMENT_COLUMN_ROW < RAMP_DIVIDER[1] + 0.1, "the podium's columns aren't in the ramps' line")
    foot, sag, crest, top = ramp_profile()
    expect(abs(top[0] - foot[0] - 24.666667) < 1e-4, f"the ramps are {top[0] - foot[0]:.3f} m long, not 24.67")
    expect(RAMP_WALL_X0 < foot[0] < BASEMENT[0] < top[0], "the ramps' foot isn't inside the basement")
    for name, (first, second) in CORE_BAYS.items():
        expect(GRID_X[second] - GRID_X[first] == 8.0, f"{name} isn't one bay wide")
    expect(not core_intersections() & set(NO_COLUMNS_AT), "a core stands where the shop has no columns")
    run = GRID_Y["D"] - thickness("EW-385") - GRID_Y["C"] - CORE_WALL
    for s in STOREYS_A[:-1]:
        risers, riser, going, landing = stair_geometry(s.height, run)
        expect(0.59 <= 2 * riser + going <= 0.65, f"{s.name}: the stair's 2R + G is {2 * riser + going:.3f} m")
        expect(landing >= LANDING_MIN - 1e-9, f"{s.name}: the stair's landings are {landing:.2f} m deep")
    for t in TYPES:
        if t.layers and re.fullmatch(r"[A-Z]+-\d+", t.name):
            expect(round(thickness(t.name) * 1000) == int(t.name.split("-")[1]), f"{t.name}'s layers don't add up to its name")
    tender = sum(s[1] for s in SIZE.values())
    expect(FEDERATED_RANGE[0] <= tender <= FEDERATED_RANGE[1], "tender-stage size is outside the federated range")

    # Against the brief's tables.
    storeys = {r[0]: (_number(r[1]), _number(r[2]) if r[2] else None) for r in _table_rows(text, "| Storey | Finished floor level")}
    expect(list(storeys) == [s.name for s in STOREYS_A], f"storey names differ: {list(storeys)}")
    for s in STOREYS_A:
        if s.name in storeys:
            expect(storeys[s.name] == (s.elevation, s.height), f"{s.name}: brief has {storeys[s.name]}")

    sizes = {r[0]: r for r in _table_rows(text, "| Model | Design stage | Tender stage")}
    names = {m.name: m.code for m in MODELS}
    for label, row in sizes.items():
        code = next((c for n, c in names.items() if label.startswith(n)), None)
        if code:
            expect(SIZE[code] == (int(_number(row[1])), int(_number(row[2]))), f"size of {code}: brief has {row[1:]}")

    types = {r[0].strip("`"): r for r in _table_rows(text, "| Type | Class | Build-up or size")}
    expect(set(types) == set(TYPES_BY_NAME), f"types differ: {sorted(set(types) ^ set(TYPES_BY_NAME))}")

    models = {r[0].strip("`"): r for r in _table_rows(text, "| Code | Model | Author")}
    for m in MODELS:
        expect(m.code in models and models[m.code][1] == m.name and models[m.code][2] == m.author,
               f"model {m.code} differs from the brief")

    for needle in ("98 × 46 m", "48.0 × 16.8 m", "48.0 × 32.0 m", "32.0 × 14.0 m", "9.0 m east of Building A",
                   "Eaves +8.40, ridge +11.40", "9.0 m gap, 3.0 m wide", "`EPSG:25832`", "2.3° east of the map's north (UTM grid north), square to the quay wall, and 1.80° east of true north",
                   "451 560 E, 5 429 027.5 N, 107.50 m", "1.35 m module", "3.0 m back from the street",
                   "1.5 m from the west boundary", "600 × 900 mm, along grids A and B from grid 3 to grid 5",
                   "the west core bay 2–3 and the east core bay 5–6", "26.5 m north of grid A",
                   "The façades' outer face is on the outer grid lines (1, 7, A, D)", "26 risers of 173 mm on 247 mm goings", "34 modules and two of 1.05 m along the south, 2 and two of 1.65 m",
                   "four 2-room (about 66 m²), four 3-room (about 88 m²), four 4-room (about 120 m²)", "between 15,000 and 30,000", "`KMU` (KMU Architekten), `SRG` (Statik Rhein GmbH), `HTS` (Haustechnik Süd), `EPK` (Elektroplan KA), `VMW` (Vermessung Weber)"):
        expect(needle in text, f"the brief no longer says {needle!r}")
    return problems


if __name__ == "__main__":
    found = check()
    for problem in found:
        print("✗", problem)
    if found:
        sys.exit(1)
    print(f"definitions match {BRIEF.relative_to(BRIEF.parents[2])}: {len(TYPES)} types, "
          f"{len(STOREYS_A)} storeys in Building A, {len(GRID_X)} × {len(GRID_Y)} grid")
