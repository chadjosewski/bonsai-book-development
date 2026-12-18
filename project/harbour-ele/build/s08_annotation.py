"""ELE, step 8: tags, symbols and sections on Elektroplan KA's construction drawings (Chapter 77.3).

Every socket, light fitting, detector, call point and board is drawn as its IEC 60617 symbol in
place of its outline; every run of cable ladder and tray is tagged with its size; and two sections,
along the corridor and through the riser shaft, are added as E-111 and E-112.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import annotate_sets as AS

CHECKPOINT = "ELE-07-annotation"
ISSUE = ("C01", "2027-01-15", "Construction issue")


def build(model):
    AS.symbols(model, HERE.parent, "drawings/assets/epk-a1.css")
    AS.tag_runs(model, ("IfcCableCarrierSegment",))
    AS.add_sections(model, CHECKPOINT, HERE.parent, "E", "Electrical", "EPK-A1", ISSUE, first=11)
    return model
