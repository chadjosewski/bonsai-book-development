"""PLU, step 1: Haustechnik Süd's plumbing model, design stage (BRIEF.md § 6 and § 7).

Cold and hot water risers and soil stacks in both cores, a WC and a basin in each core on every
storey it serves, and the car park's sprinklers: two mains along the bays and heads on a 3.6 m grid.
Two planted problems (§ 11). The whole model is 0.5 m too high: the consultant set out from a
datum half a metre above the project's ±0.00, here a site placed at +0.5 (found in Chapter 66).
And, once that's corrected, the sprinkler mains hang 60 mm below the car park's required clear
height of 2.50 m (found in Chapter 68). PLU-02 is the consultant's corrected reissue.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import numpy as np

import ifcopenshell.api.geometry

import consult as C
import definitions as D

CHECKPOINT = "PLU-01-plumbing"
DATUM_ERROR = 0.5
B1_FLOOR = -3.40
CLEAR_HEIGHT = 2.50
MAIN_DN = 0.114                                   # DN100, outside diameter
MAIN_Z = B1_FLOOR + CLEAR_HEIGHT - 0.06 + MAIN_DN / 2      # bottom of pipe 60 mm below the clear height
CORE_STACKS = {"West core": (9.0, 15.6), "East core": (33.0, 15.6)}


def build(model=None):
    model = C.new_model("Rheinhafen Quarter, Karlsruhe: plumbing and sprinklers (Haustechnik Süd)")
    t = {
        "cold": C.element_type(model, "IfcPipeSegmentType", "CW-DN50", "RIGIDSEGMENT"),
        "hot": C.element_type(model, "IfcPipeSegmentType", "HW-DN40", "RIGIDSEGMENT"),
        "soil": C.element_type(model, "IfcPipeSegmentType", "SV-DN100", "RIGIDSEGMENT"),
        "sprinkler_main": C.element_type(model, "IfcPipeSegmentType", "SPR-DN100", "RIGIDSEGMENT"),
        "sprinkler_branch": C.element_type(model, "IfcPipeSegmentType", "SPR-DN32", "RIGIDSEGMENT"),
        "head": C.element_type(model, "IfcFireSuppressionTerminalType", "SPR-HEAD-K80", "SPRINKLER"),
        "wc": C.element_type(model, "IfcSanitaryTerminalType", "WC-WALLHUNG", "TOILETPAN"),
        "basin": C.element_type(model, "IfcSanitaryTerminalType", "WB-500", "WASHHANDBASIN"),
    }
    top = {"West core": "Level 3", "East core": "Roof"}
    names = [s.name for s in D.STOREYS_A]
    for core, (x, y) in CORE_STACKS.items():
        b1 = C.storey(model, "B1")
        z_top = next(s.elevation for s in D.STOREYS_A if s.name == top[core])
        for dx, (kind, size) in enumerate((("cold", (0.06,)), ("hot", (0.05,)), ("soil", (0.11,)))):
            C.segment(model, "IfcPipeSegment", t[kind], b1, (x + 0.3 * dx, y, B1_FLOOR + 0.3),
                      (x + 0.3 * dx, y, z_top + 1.0), size, f"{core} {kind} riser")
        for spec in D.STOREYS_A[:names.index(top[core]) + 1]:
            if spec.name == "Roof":
                continue
            container = C.storey(model, spec.name)
            C.box(model, "IfcSanitaryTerminal", t["wc"], container, (x + 1.5, y - 0.5, spec.elevation + 0.4),
                  (0.36, 0.55, 0.4), f"{spec.name} {core} WC")
            C.box(model, "IfcSanitaryTerminal", t["basin"], container, (x + 2.4, y - 0.4, spec.elevation + 0.8),
                  (0.5, 0.4, 0.15), f"{spec.name} {core} basin")

    b1 = C.storey(model, "B1")
    for n, y in enumerate((12.0, 24.0), start=1):
        C.segment(model, "IfcPipeSegment", t["sprinkler_main"], b1, (1.0, y, MAIN_Z), (47.0, y, MAIN_Z),
                  (MAIN_DN,), f"Sprinkler main {n}")
        for i, x in enumerate([1.8 + 3.6 * k for k in range(13)], start=1):
            for dy in (-1.8, 1.8):
                C.segment(model, "IfcPipeSegment", t["sprinkler_branch"], b1, (x, y, MAIN_Z), (x, y + dy, MAIN_Z),
                          (0.042,), f"Sprinkler branch {n}.{i}")
                C.box(model, "IfcFireSuppressionTerminal", t["head"], b1, (x, y + dy, MAIN_Z - 0.12),
                      (0.05, 0.05, 0.1), f"Sprinkler head {n}.{i}{'s' if dy < 0 else 'n'}")

    site = model.by_type("IfcSite")[0]
    matrix = np.eye(4)
    matrix[2, 3] = DATUM_ERROR                                # the wrong datum: everything moves up with the site
    ifcopenshell.api.geometry.edit_object_placement(model, product=site, matrix=matrix, should_transform_children=True)
    return model
