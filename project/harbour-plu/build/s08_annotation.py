"""PLU, step 8: tags and sections on Haustechnik Süd's construction drawings (Chapter 77.3).

Every run of water, drainage, rainwater and sprinkler pipe is tagged with its size, from its type's
name, on every plan it's drawn in, and every stack and riser where it crosses a plan; and two
sections, along the corridor and through the riser shaft, are added as P-111 and P-112.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import annotate_sets as AS

CHECKPOINT = "PLU-08-annotation"
ISSUE = ("C01", "2027-01-15", "Construction issue")


def build(model):
    AS.tag_runs(model, ("IfcPipeSegment",))
    AS.add_sections(model, CHECKPOINT, HERE.parent, "P", "Plumbing", "HTS-A1", ISSUE, first=11)
    return model
