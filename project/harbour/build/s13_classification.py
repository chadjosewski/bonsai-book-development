"""ARC, step 13: classification in two systems (BRIEF.md § 9).

Uniclass 2015 (July 2023 edition, as bundled with Bonsai) on every type, Elements/Functions table,
and on every space, Spaces/Locations table; and DIN 276 cost groups on every type, from the office's
own classification file standard/classification/KMU-DIN276.ifc, which this step writes. One
occurrence overrides its type: the ramps' divider wall is a BW-300 like the basement's outer
walls, but internal, so it carries cost group 341 of its own. Chapter 53 does all this in Bonsai.

The table of which code goes where is standard/classification/KMU-classification.csv, which this
step also writes; Chapter 53's console script reads it. DIN 276 is a published standard: the office file holds only the cost group numbers and short
titles it uses, as the office's index to it.

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib

import ifcopenshell
import ifcopenshell.api.classification
import ifcopenshell.api.project
import ifcopenshell.api.root

CHECKPOINT = "ARC-13-classified"
MAP_FILE = pathlib.Path(__file__).resolve().parent.parent / "standard" / "classification" / "KMU-classification.csv"
DIN_FILE = pathlib.Path(__file__).resolve().parent.parent / "standard" / "classification" / "KMU-DIN276.ifc"

UNICLASS = ("RIBA Enterprises Ltd", "July 2023", "2023-07-01", "Uniclass",
            "Uniclass is a unified classification system made up of a set of tables that can be used by "
            "different parts of the industry in various ways.", "https://uniclass.thenbs.com/", ("_",))

# Cost groups, DIN 276:2018-12. Number: (German title, English gloss).
DIN276 = {
    "300": ("Bauwerk – Baukonstruktionen", "Building – construction"),
    "320": ("Gründung, Unterbau", "Foundations, substructure"),
    "322": ("Flachgründungen und Bodenplatten", "Shallow foundations and ground slabs"),
    "330": ("Außenwände/Vertikale Baukonstruktionen, außen", "External walls"),
    "331": ("Tragende Außenwände", "Load-bearing external walls"),
    "334": ("Außenwandöffnungen", "External wall openings"),
    "336": ("Außenwandbekleidungen, innen", "Internal linings of external walls"),
    "337": ("Elementierte Außenwandkonstruktionen", "Prefabricated external wall systems"),
    "340": ("Innenwände/Vertikale Baukonstruktionen, innen", "Internal walls"),
    "341": ("Tragende Innenwände", "Load-bearing internal walls"),
    "342": ("Nichttragende Innenwände", "Non-load-bearing internal walls"),
    "343": ("Innenstützen", "Internal columns"),
    "344": ("Innenwandöffnungen", "Internal wall openings"),
    "350": ("Decken/Horizontale Baukonstruktionen", "Floors and horizontal construction"),
    "351": ("Deckenkonstruktionen", "Floor structures, stairs and ramps"),
    "359": ("Sonstiges zur KG 350", "Other horizontal construction"),
    "360": ("Dächer", "Roofs"),
    "361": ("Dachkonstruktionen", "Roof structures"),
    "500": ("Außenanlagen und Freiflächen", "External works"),
    "560": ("Einbauten in Außenanlagen und Freiflächen", "Fittings in external works"),
}

# Type: (Uniclass code, Uniclass title, DIN 276 cost group).
TYPES = {
    "BW-300": ("EF_20_05", "Substructure", "331"),
    "CW-250": ("EF_25_10_40", "Internal walls", "341"),
    "EW-385": ("EF_25_10_25", "External walls", "331"),
    "IW-100": ("EF_25_10_40", "Internal walls", "342"),
    "MW-510": ("EF_25_10_25", "External walls", "331"),
    "MW-380": ("EF_25_10_25", "External walls", "331"),
    "MW-240": ("EF_25_10_40", "Internal walls", "341"),
    "RF-400": ("EF_20_05_30", "Foundations", "322"),
    "GS-150": ("EF_30_20", "Floors", "322"),
    "GN-350": ("EF_30_20", "Floors", "322"),
    "SL-250": ("EF_30_20", "Floors", "351"),
    "TF-250": ("EF_30_20", "Floors", "351"),
    "BS-200": ("EF_30_20", "Floors", "351"),
    "LD-250": ("EF_35_10_40", "Internal stairs", "351"),
    "RP-250": ("EF_35_20_40", "Internal ramps", "351"),
    "RS-280": ("EF_30_10_30", "Flat roofs", "361"),
    "RT-60": ("EF_30_10_64", "Pitched roofs", "361"),
    "CS-20": ("EF_30_10_64", "Pitched roofs", "361"),
    "RM-300": ("EF_30_10_64", "Pitched roofs", "361"),
    "HEA-200": ("EF_30_10_64", "Pitched roofs", "361"),
    "TR-40": ("EF_30_10_64", "Pitched roofs", "361"),
    "TN-72": ("EF_30_10_64", "Pitched roofs", "361"),
    "TR-24": ("EF_30_10_64", "Pitched roofs", "361"),
    "GP-20": ("EF_30_10_64", "Pitched roofs", "361"),
    "TM-100x250": ("EF_30_10_64", "Pitched roofs", "361"),
    "CO-400": ("EF_20_10_30", "Framed structures", "343"),
    "CI-200": ("EF_20_10_30", "Framed structures", "343"),
    "SC-200": ("EF_20_10_30", "Framed structures", "343"),
    "TB-600x900": ("EF_20_10_30", "Framed structures", "351"),
    "SB-150x300": ("EF_20_10_30", "Framed structures", "351"),
    "HEA-300": ("EF_30_10_64", "Pitched roofs", "361"),
    "HEB-200": ("EF_20_10_30", "Framed structures", "359"),
    "SHS-120": ("EF_20_10_30", "Framed structures", "359"),
    "BF-200": ("EF_30_20", "Floors", "351"),
    "BR-200": ("EF_30_10_30", "Flat roofs", "361"),
    "CWP-1350": ("EF_25_10_25", "External walls", "337"),
    "MU-60x200": ("EF_25_10_25", "External walls", "337"),
    "GL-40": ("EF_25_10_25", "External walls", "337"),
    "D-EX-360-315": ("EF_25_30_25", "Doors", "334"),
    "D-360-315": ("EF_25_30_25", "Doors", "334"),
    "D-220-260": ("EF_25_30_25", "Doors", "334"),
    "D-135-230": ("EF_25_30_25", "Doors", "334"),
    "D-135-250": ("EF_25_30_25", "Doors", "334"),
    "D-129-230": ("EF_25_30_25", "Doors", "337"),
    "D-100-210": ("EF_25_30_25", "Doors", "344"),
    "DP-100-210": ("EF_25_30_25", "Doors", "344"),
    "W-135-120": ("EF_25_30_97", "Windows", "334"),
    "W-135-200": ("EF_25_30_97", "Windows", "334"),
    "W-135-240": ("EF_25_30_97", "Windows", "334"),
    "W-EX-160-280": ("EF_25_30_97", "Windows", "334"),
    "W-EX-160-300": ("EF_25_30_97", "Windows", "334"),
    "W-ST-160-280": ("EF_25_30_97", "Windows", "334"),
    "W-ST-160-300": ("EF_25_30_97", "Windows", "334"),
    "Velo 2": ("Pr_40_30_21", "Cycle stands and lockers", "560"),
}

# Space long name: Uniclass code and title.
SPACES = {
    "Office lobby": ("SL_90_10_51", "Lobbies"),
    "Office west": ("SL_20_15_61", "Open-plan offices"),
    "Office east": ("SL_20_15_61", "Open-plan offices"),
    "Meeting room": ("SL_20_15_50", "Meeting rooms"),
    "Apartment lobby": ("SL_90_10_51", "Lobbies"),
    "West shop": ("SL_20_50", "Commercial spaces"),
    "Double shop": ("SL_20_50", "Commercial spaces"),
    "East shop": ("SL_20_50", "Commercial spaces"),
    "West shop back of house": ("SL_90_50_36", "Goods stores"),
    "Double shop back of house": ("SL_90_50_36", "Goods stores"),
    "East shop back of house": ("SL_90_50_36", "Goods stores"),
    "Refuse store": ("SL_50_40_72", "Refuse storage space"),
    "West core": ("SL_90_10_87", "Stairways"),
    "East core": ("SL_90_10_87", "Stairways"),
    "Corridor": ("SL_90_10_15", "Corridors"),
    "Bridge": ("SL_90_10_15", "Corridors"),
    **{f"{n}-room apartment {side}": ("SL_45", "Residential spaces") for n in (2, 3, 4) for side in ("west", "east")},
}


def din_file():
    """The office's DIN 276 index: the cost groups it uses, two levels."""
    f = ifcopenshell.api.project.create_file(version="IFC4")
    ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name="KMU classification: DIN 276")
    system = f.createIfcClassification("DIN", "2018-12", None, "DIN 276",
                                       "Kosten im Bauwesen: cost groups, as used by KMU Architekten", None, None)
    refs = {}
    for number, (title, gloss) in DIN276.items():
        if number.endswith("00"):
            parent = system
        elif number.endswith("0"):
            parent = refs[number[0] + "00"]
        else:
            parent = refs[number[:2] + "0"]
        refs[number] = f.createIfcClassificationReference(None, number, title, parent, gloss, None)
    DIN_FILE.parent.mkdir(parents=True, exist_ok=True)
    f.header.file_name.time_stamp = "2026-12-04T00:00:00"
    f.write(str(DIN_FILE))


def mapping():
    """The office's classification table: which code each type and kind of space gets."""
    rows = [("Applies to", "System", "Identification", "Name")]
    for name, (code, title, group) in TYPES.items():
        rows += [(name, "Uniclass", code, title), (name, "DIN 276", group, DIN276[group][0])]
    rows += [(long_name, "Uniclass", code, title) for long_name, (code, title) in SPACES.items()]
    with open(MAP_FILE, "w", newline="", encoding="utf-8") as out:
        csv.writer(out, lineterminator="\n").writerows(rows)


def build(model):
    din_file()
    mapping()
    uniclass = ifcopenshell.api.classification.add_classification(model, classification="Uniclass")
    for attribute, value in zip(("Source", "Edition", "EditionDate", "Name", "Description", "Location",
                                 "ReferenceTokens"), UNICLASS):
        setattr(uniclass, attribute, value)
    din = ifcopenshell.api.classification.add_classification(model, classification="DIN 276")
    din.Source, din.Edition = "DIN", "2018-12"

    def classify(products, system, code, name):
        ifcopenshell.api.classification.add_reference(model, products=products, identification=code, name=name,
                                                      classification=system)

    types = {t.Name: t for t in model.by_type("IfcTypeObject")}
    for name, (code, title, group) in TYPES.items():
        classify([types[name]], uniclass, code, title)
        classify([types[name]], din, group, DIN276[group][0])

    # The divider wall between the ramps, in the basement and in the open cut: a BW-300, but internal.
    divider = [w for w in model.by_type("IfcWall") if w.Name in ("B1 ramp wall", "Ramp cut wall middle")]
    classify(divider, din, "341", DIN276["341"][0])

    for space in model.by_type("IfcSpace"):
        classify([space], uniclass, *SPACES[space.LongName])
    return model
