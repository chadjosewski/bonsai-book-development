"""MEC, step 8: tags and sections on Haustechnik Süd's construction drawings (Chapter 77.3).

Every run of duct and heating pipe is tagged with its size, from its type's name, on every plan
it's drawn in, and every riser where it crosses a plan; and two sections, along the corridor and
through the riser shaft, are added as M-111 and M-112.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import annotate_sets as AS

CHECKPOINT = "MEC-08-annotation"
ISSUE = ("C01", "2027-01-15", "Construction issue")


def build(model):
    AS.tag_runs(model, ("IfcDuctSegment", "IfcPipeSegment"))
    AS.add_sections(model, CHECKPOINT, HERE.parent, "M", "Mechanical", "HTS-A1", ISSUE, first=11)
    return model
