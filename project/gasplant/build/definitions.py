"""The Moorbrück gas plant's shared definitions, from BRIEF.md: site, equipment and its nozzles,
the pipe rack, the pipe classes and the line list. Every build step reads from here, so the
equipment model, the piping and the structure agree on where every nozzle is.

Plant coordinates: x east, y north, from the south-west fence corner; z up from the pad, ±0.00.
Sizes are for the model, not from a design (BRIEF.md § 4).

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib
from dataclasses import dataclass, field

HERE = pathlib.Path(__file__).resolve().parent
PLANT = HERE.parent

SCHEMA = "IFC4X3_ADD2"
PROJECT = "Moorbrück gas plant"
SITE = "Moorbrück gas plant"
ORIGIN = (370_000.0, 5_840_000.0, 18.20)     # south-west fence corner, EPSG:25832, m NHN
FENCE = (110.0, 70.0)

# --- Pipe rack (BRIEF.md § 5) -----------------------------------------------------------------
RACK_X = (31.0, 97.0)          # eleven 6 m bays
RACK_Y = (36.0, 42.0)          # 6 m wide
RACK_BAY = 6.0
TIERS = {"lower": 5.0, "upper": 7.0}   # top of steel


# --- Pipe classes (BRIEF.md § 6, and pipe-classes.csv) ----------------------------------------
@dataclass
class PipeClass:
    name: str
    rating: str
    material: str
    flange: str
    gasket: str
    bolting: str
    corrosion: float
    schedule_small: str
    schedule_large: str
    valves: str


def pipe_classes():
    with open(PLANT / "pipe-classes.csv", encoding="utf-8") as stream:
        return {row["Class"]: PipeClass(row["Class"], row["Rating"], row["Material"], row["Flange"], row["Gasket"],
                                        row["Bolting"], float(row["CorrosionAllowance"]), row["ScheduleToDN40"],
                                        row["ScheduleFromDN50"], row["Valves"])
                for row in csv.DictReader(stream)}


# Outside diameters (ASME B36.10M) and wall thicknesses (mm) by schedule, for the sizes used.
OD = {15: 21.3, 20: 26.7, 25: 33.4, 40: 48.3, 50: 60.3, 80: 88.9, 100: 114.3, 150: 168.3, 200: 219.1,
      250: 273.1, 300: 323.9, 400: 406.4}
WALL = {
    "40": {15: 2.77, 20: 2.87, 25: 3.38, 40: 3.68, 50: 3.91, 80: 5.49, 100: 6.02, 150: 7.11, 200: 8.18,
           250: 9.27, 300: 9.53, 400: 9.53},
    "80": {15: 3.73, 20: 3.91, 25: 4.55, 40: 5.08, 50: 5.54, 80: 7.62, 100: 8.56, 150: 10.97, 200: 12.70,
           250: 12.70, 300: 12.70, 400: 12.70},
}


def wall(class_: PipeClass, dn):
    schedule = class_.schedule_small if dn <= 40 else class_.schedule_large
    return WALL[schedule][dn]


# --- Equipment (BRIEF.md § 4 and § 5) ---------------------------------------------------------
@dataclass
class Nozzle:
    name: str
    at: tuple          # plant coordinates of the nozzle's face
    direction: tuple   # outward, a unit axis
    dn: int


@dataclass
class Equipment:
    tag: str
    name: str
    ifc_class: str
    predefined: str
    shape: str         # "hvessel", "vvessel", "box", "tank", "stack", "barrel"
    at: tuple          # hvessel/barrel: centre of the shell's axis; vvessel/tank/stack: centre of the base; box: centre of the base
    size: tuple        # hvessel/barrel (diameter, length); vvessel/tank (diameter, height); box (x, y, z); stack (diameter, height)
    nozzles: list = field(default_factory=list)
    platform: bool = False
    elevation: float = 0.0   # underside for horizontal vessels on saddles, base for vertical ones


E, W, N, S, UP, DOWN = (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)


def _h(tag, name, cls, pre, x, y, d, length, z, nozzles, **kw):
    return Equipment(tag, name, cls, pre, "hvessel", (x, y, z + d / 2), (d, length), nozzles, **kw)


def _v(tag, name, cls, pre, x, y, d, h, nozzles, z=0.0, shape="vvessel", **kw):
    return Equipment(tag, name, cls, pre, shape, (x, y, z), (d, h), nozzles, **kw)


EQUIPMENT = [
    # Inlet
    Equipment("V-101", "Pig receiver", "IfcPipeFitting", "PIGTRAP", "barrel", (35.0, 48.0, 1.2), (0.6, 6.0), [
        Nozzle("in", (32.0, 48.0, 1.2), W, 400), Nozzle("out", (37.5, 48.0, 1.8), UP, 400),
        Nozzle("drain", (36.5, 48.0, 0.9), DOWN, 50)]),
    _h("V-102", "Slug catcher", "IfcTank", "PRESSUREVESSEL", 40.0, 53.0, 2.4, 12.0, 1.0, [
        Nozzle("in", (34.0, 53.0, 2.2), W, 400), Nozzle("gas", (45.0, 53.0, 3.4), UP, 300),
        Nozzle("liquid", (46.0, 53.0, 1.4), E, 100), Nozzle("drain", (35.5, 53.0, 1.0), DOWN, 50)]),
    _h("V-103", "Inlet separator, three-phase", "IfcTank", "PRESSUREVESSEL", 38.5, 29.0, 1.8, 7.0, 1.0, [
        Nozzle("in", (35.0, 29.0, 1.9), W, 300), Nozzle("gas", (41.5, 29.0, 2.8), UP, 300),
        Nozzle("liquid in", (36.0, 29.0, 2.8), UP, 100),
        Nozzle("condensate", (41.0, 29.0, 1.0), DOWN, 100), Nozzle("water", (39.0, 29.0, 1.0), DOWN, 80),
        Nozzle("relief", (40.0, 29.0, 2.8), UP, 80), Nozzle("drain", (36.0, 29.0, 1.0), DOWN, 50)], platform=True),
    # Compression
    _v("V-201A", "Compressor suction scrubber A", "IfcTank", "PRESSUREVESSEL", 65.0, 31.5, 1.2, 4.0, [
        Nozzle("in", (64.4, 31.5, 2.5), W, 300), Nozzle("out", (65.0, 31.5, 4.0), UP, 300),
        Nozzle("relief", (65.3, 31.8, 4.0), UP, 80), Nozzle("drain", (65.6, 31.5, 0.3), E, 50)], z=0.0, platform=True),
    _v("V-201B", "Compressor suction scrubber B", "IfcTank", "PRESSUREVESSEL", 65.0, 24.5, 1.2, 4.0, [
        Nozzle("in", (64.4, 24.5, 2.5), W, 300), Nozzle("out", (65.0, 24.5, 4.0), UP, 300),
        Nozzle("relief", (65.3, 24.8, 4.0), UP, 80), Nozzle("drain", (65.6, 24.5, 0.3), E, 50)], z=0.0, platform=True),
    Equipment("K-201A", "Gas compressor A, reciprocating, gas-engine driven", "IfcCompressor", "RECIPROCATING", "box",
              (55.0, 31.5, 0.0), (12.0, 5.0, 4.0), [
                  Nozzle("suction", (59.0, 34.0, 3.0), N, 300), Nozzle("discharge", (53.0, 34.0, 3.0), N, 250),
                  Nozzle("fuel", (47.8, 33.0, 1.5), W, 25)]),
    Equipment("K-201B", "Gas compressor B, reciprocating, gas-engine driven", "IfcCompressor", "RECIPROCATING", "box",
              (55.0, 24.5, 0.0), (12.0, 5.0, 4.0), [
                  Nozzle("suction", (59.0, 22.0, 3.0), S, 300), Nozzle("discharge", (54.0, 22.0, 3.0), S, 250),
                  Nozzle("fuel", (47.8, 23.0, 1.5), W, 25)]),
    Equipment("E-201A", "Compressor aftercooler A, air-cooled", "IfcHeatExchanger", "AIRCOOLED", "box",
              (54.0, 47.0, 0.0), (8.0, 4.0, 4.0), [
                  Nozzle("in", (51.0, 45.0, 3.0), S, 250), Nozzle("out", (58.0, 46.0, 3.5), E, 250)]),
    Equipment("E-201B", "Compressor aftercooler B, air-cooled", "IfcHeatExchanger", "AIRCOOLED", "box",
              (54.0, 52.0, 0.0), (8.0, 4.0, 4.0), [
                  Nozzle("in", (50.0, 51.0, 3.0), W, 250), Nozzle("out", (58.0, 51.0, 3.5), E, 250)]),
    # Dehydration
    _v("C-301", "Glycol contactor", "IfcTank", "PRESSUREVESSEL", 74.0, 47.0, 1.4, 10.0, [
        Nozzle("gas in", (73.3, 47.0, 1.5), W, 300), Nozzle("gas out", (74.0, 47.0, 10.0), UP, 300),
        Nozzle("lean TEG", (74.7, 47.0, 9.0), E, 50), Nozzle("rich TEG", (74.7, 47.0, 0.8), E, 50),
        Nozzle("relief", (73.55, 46.55, 10.0), UP, 80), Nozzle("drain", (74.0, 46.3, 0.3), S, 50)], platform=True),
    _h("E-301", "Gas/glycol exchanger", "IfcHeatExchanger", "SHELLANDTUBE", 79.0, 47.0, 0.6, 4.0, 0.8, [
        Nozzle("in", (77.0, 47.0, 1.1), W, 300), Nozzle("out", (81.0, 47.0, 1.1), E, 300)]),
    Equipment("X-302", "TEG regeneration package", "IfcElementAssembly", "USERDEFINED", "box",
              (78.0, 53.0, 0.0), (10.0, 4.0, 3.0), [
                  Nozzle("lean out", (73.0, 52.0, 1.0), W, 50), Nozzle("rich in", (73.0, 54.0, 0.8), W, 50),
                  Nozzle("fuel", (83.0, 53.0, 1.0), E, 25), Nozzle("vent", (80.0, 53.0, 3.0), UP, 50)]),
    # Metering and export
    Equipment("FT-401A", "Fiscal ultrasonic meter run A", "IfcFlowMeter", "GASMETER", "box",
              (91.0, 32.0, 0.8), (10.0, 0.6, 0.6), [
                  Nozzle("in", (86.0, 32.0, 1.1), W, 300), Nozzle("out", (96.0, 32.0, 1.1), E, 300)]),
    Equipment("FT-401B", "Fiscal ultrasonic meter run B", "IfcFlowMeter", "GASMETER", "box",
              (91.0, 30.0, 0.8), (10.0, 0.6, 0.6), [
                  Nozzle("in", (86.0, 30.0, 1.1), W, 300), Nozzle("out", (96.0, 30.0, 1.1), E, 300)]),
    Equipment("V-501", "Pig launcher", "IfcPipeFitting", "PIGTRAP", "barrel", (93.5, 26.0, 1.2), (0.5, 5.0), [
        Nozzle("in", (91.5, 26.0, 1.7), UP, 300), Nozzle("out", (96.0, 26.0, 1.2), E, 300)]),
    # Liquids
    _v("T-601", "Condensate tank 1", "IfcTank", "STORAGE", 70.0, 23.5, 4.0, 6.0, [
        Nozzle("in", (70.0, 23.5, 6.0), UP, 100), Nozzle("out", (72.0, 23.5, 0.3), E, 100)], shape="tank"),
    _v("T-602", "Condensate tank 2", "IfcTank", "STORAGE", 78.0, 23.5, 4.0, 6.0, [
        Nozzle("in", (78.0, 23.5, 6.0), UP, 100), Nozzle("out", (80.0, 23.5, 0.3), E, 100)], shape="tank"),
    _v("T-603", "Produced water tank", "IfcTank", "STORAGE", 85.75, 23.5, 3.5, 5.0, [
        Nozzle("in", (85.75, 23.5, 5.0), UP, 80), Nozzle("out", (87.5, 23.5, 0.3), E, 80)], shape="tank"),
    Equipment("P-601A", "Condensate loading pump A", "IfcPump", "ENDSUCTION", "box", (73.5, 21.0, 0.0), (1.0, 2.0, 0.8), [
        Nozzle("suction", (73.5, 22.0, 0.3), N, 100), Nozzle("discharge", (73.5, 20.0, 0.6), S, 80)]),
    Equipment("P-601B", "Condensate loading pump B", "IfcPump", "ENDSUCTION", "box", (81.5, 21.0, 0.0), (1.0, 2.0, 0.8), [
        Nozzle("suction", (81.5, 22.0, 0.3), N, 100), Nozzle("discharge", (81.5, 20.0, 0.6), S, 80)]),
    Equipment("P-603", "Produced water loading pump", "IfcPump", "ENDSUCTION", "box", (89.5, 21.0, 0.0), (1.0, 2.0, 0.8), [
        Nozzle("suction", (89.5, 22.0, 0.3), N, 80), Nozzle("discharge", (89.5, 20.0, 0.6), S, 80)]),
    # Relief
    _h("V-701", "Flare knock-out drum", "IfcTank", "PRESSUREVESSEL", 91.0, 51.0, 2.0, 6.0, 0.8, [
        Nozzle("in", (88.0, 51.0, 1.8), W, 300), Nozzle("out", (92.0, 51.0, 2.8), UP, 300),
        Nozzle("drain", (93.0, 51.0, 0.8), DOWN, 50)]),
    Equipment("FL-701", "Elevated flare", "IfcBurner", "FLARETIP", "stack", (105.5, 65.5, 0.0), (0.6, 30.0), [
        Nozzle("in", (105.5, 65.2, 1.0), S, 300)]),
    # Drains and utilities
    _h("V-801", "Closed drain drum", "IfcTank", "PRESSUREVESSEL", 46.0, 25.0, 1.5, 4.0, -2.5, [
        Nozzle("in", (44.0, 25.0, -1.75), W, 100)]),
    Equipment("X-901", "Instrument air package", "IfcCompressor", "ROTARYSCREW", "box", (34.0, 23.0, 0.0), (4.0, 2.0, 2.0), [
        Nozzle("out", (36.0, 23.0, 1.0), E, 25)]),
    _v("V-901", "Instrument air receiver", "IfcTank", "PRESSUREVESSEL", 39.0, 23.0, 0.8, 2.5, [
        Nozzle("in", (38.6, 23.0, 1.0), W, 25), Nozzle("out", (39.0, 23.0, 2.5), UP, 25)]),
    _v("V-902", "Fuel gas scrubber", "IfcTank", "PRESSUREVESSEL", 84.0, 46.0, 0.6, 2.5, [
        Nozzle("in", (83.7, 46.0, 1.5), W, 50), Nozzle("out", (84.0, 46.0, 2.5), UP, 50)]),
]
TAGS = {e.tag: e for e in EQUIPMENT}


def nozzle(ref):
    """'C-301/gas out' → the Nozzle."""
    tag, name = ref.split("/")
    return next(n for n in TAGS[tag].nozzles if n.name == name)


# --- Buildings and civil (BRIEF.md § 5) ------------------------------------------------------
CONTROL_ROOM = (2.0, 2.0, 20.0, 11.0)          # x0, y0, x1, y1
SHELTER = (48.0, 21.0, 62.0, 35.0, 6.5)        # over K-201A/B, roof at +6.0
ROADS = [                                      # x0, y0, x1, y1: the ring and the gate
    (24.0, 14.0, 104.0, 20.0), (24.0, 58.0, 98.0, 64.0), (24.0, 0.0, 30.0, 64.0), (98.0, 14.0, 104.0, 64.0)]
LADDER_SIDE = {"C-301": "S"}                   # where a platform's ladder stands, if not on its west side
PLATFORMS = {                                  # equipment tag → deck level and extent (x0, y0, x1, y1)
    "V-103": (2.0, (35.0, 30.0, 42.0, 31.2)),
    "V-201A": (5.0, (64.0, 32.2, 66.5, 33.4)),
    "V-201B": (3.4, (64.0, 25.2, 66.5, 26.4)),
    "C-301": (8.5, (74.8, 46.0, 75.9, 48.0)),
}

# Points where a line starts or ends other than at a nozzle: battery limits, caps on header ends,
# control valves between two pipe classes (centre, flow direction, DN), relief valves on nozzles.
BATTERY_LIMITS = {"BL-INLET": ((0.5, 48.0, 1.2), E), "BL-EXPORT": ((109.5, 26.0, 1.2), W),
                  "BL-LOAD-1": ((73.5, 17.0, 0.6), N), "BL-LOAD-2": ((81.5, 17.0, 0.6), N),
                  "BL-LOAD-3": ((89.5, 17.0, 0.6), N)}   # the point, and the way into the plant
CAPS = {"CAP-1010": ((65.0, 29.0, 5.3), E), "CAP-3001": ((59.5, 49.0, 1.5), W),
        "CAP-4001": ((90.0, None, None), E), "CAP-7001": ((38.0, None, None), W),
        "CAP-8001": ((75.0, 27.8, -1.2), E), "CAP-9002": ((90.0, None, None), E)}   # None: on the line's rack lane
CONTROL_VALVES = {"LV-1005": ((44.0, 27.2, 0.4), E, "Condensate level"), "LV-1007": ((44.0, 26.4, 0.4), E, "Water level"),
                  "LV-3004": ((76.0, 49.5, 0.8), N, "Rich TEG level"), "PV-6001": ((88.3, 44.0, 6.6), N, "Fuel gas pressure")}
RELIEF_VALVES = {"PSV-1031": "V-103/relief", "PSV-2011A": "V-201A/relief", "PSV-2011B": "V-201B/relief",
                 "PSV-3011": "C-301/relief"}
DESIGN = {"C1": ("40 bar(g)", "60 °C"), "B1": ("80 bar(g)", "80 °C"), "A1": ("10 bar(g)", "120 °C"),
          "G1": ("10 bar(g)", "50 °C")}


# --- Line list (lines.csv) --------------------------------------------------------------------
@dataclass
class Line:
    number: str
    dn: int
    service: str
    sequence: str
    class_: str
    insulation: str
    start: str
    end: str
    via: str
    valves: str
    description: str


ISSUE = "P01"   # the design issue, with the planted faults; construction_issue() makes it C01


def construction_issue():
    """Revision C01, the construction issue (BRIEF.md § 10, Chapter 105): the four planted faults fixed.
    V-102 gets a relief nozzle and PSV-1021, relieving to the flare header by a new line; V-201A's
    platform comes down to +3.400, like V-201B's, out of its relief line's path; and the line list
    is lines-C01.csv, with the Class 600 gate valve on 250-PG-2005, the drain 50-DR-8014 joined to its
    tee, and the new relief line. Called by the construction issue's build steps before they build."""
    global ISSUE
    if ISSUE == "C01":
        return
    ISSUE = "C01"
    TAGS["V-102"].nozzles.append(Nozzle("relief", (43.0, 53.0, 3.4), UP, 80))
    RELIEF_VALVES["PSV-1021"] = "V-102/relief"
    PLATFORMS["V-201A"] = (3.4, PLATFORMS["V-201A"][1])
    # The level transmitters the level control valves and the slug catcher's alarms need: each loop's
    # transmitter shares its valve's number (LT-1005 for LV-1005), as ISA 5.1 numbers loops.
    VESSEL_INSTRUMENTS.update({
        "LT-1002": ("V-102", (44.0, 51.75, 1.8), S, "Slug catcher liquid level"),
        "LT-1005": ("V-103", (40.5, 28.05, 1.6), S, "Inlet separator condensate level"),
        "LT-1007": ("V-103", (37.5, 28.05, 1.4), S, "Inlet separator water interface level"),
        "LT-3004": ("C-301", (74.0, 47.75, 1.2), N, "Contactor rich TEG level")})


VESSEL_INSTRUMENTS = {}   # tag: (vessel, point on its shell, facing, duty); none in the design issue


def lines():
    name = "lines.csv" if ISSUE == "P01" else f"lines-{ISSUE}.csv"
    with open(PLANT / name, encoding="utf-8") as stream:
        result = []
        for row in csv.DictReader(stream):
            dn, service, sequence, class_, insulation = row["Line"].split("-")
            result.append(Line(row["Line"], int(dn), service, sequence, class_, insulation, row["From"], row["To"],
                               row["Route"], row["Valves"], row["Description"]))
        return result


SERVICES = {"PG": "Process gas", "FG": "Fuel gas", "CO": "Condensate", "PW": "Produced water", "TG": "TEG",
            "FL": "Flare", "DR": "Drains", "IA": "Instrument air", "N": "Nitrogen"}
SYSTEM_TYPE = {"PG": "GAS", "FG": "FUEL", "CO": "OIL", "PW": "WATERSUPPLY", "TG": "CHEMICAL", "FL": "EXHAUST",
               "DR": "DRAINAGE", "IA": "COMPRESSEDAIR", "N": "COMPRESSEDAIR"}
