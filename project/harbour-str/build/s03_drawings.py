"""STR, step 3: Statik Rhein's construction drawings: general arrangement plans (Chapter 77.2).

A plan of every storey of Building A, cut 1.2 m above the floor and looking down to it: the walls
and columns cut, the floor slab and its edges below. The market hall and gallery show the new steel
in the old warehouse. On Statik Rhein's A1 title block at construction issue C01, with the project
grid. The structure is drawn on its own, without the architecture, as a structural engineer's
general arrangement is.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import drawing_sets as DS

CHECKPOINT = "STR-03-drawings"
ISSUE = ("C01", "2027-01-15", "Construction issue")
STOREYS = ("B1", "Ground floor", "Level 1", "Level 2", "Level 3", "Level 4", "Level 5", "Roof")


def build(model):
    views = [(name, storey, centre, size, 1.2) for name, storey, centre, size, _ in
             DS.plan_views(model, "S", STOREYS, building_b=(("Market hall", 1.2), ("Gallery", 1.2)))]
    DS.build_set(model, CHECKPOINT, HERE.parent, "S", "Structural", "Statik Rhein GmbH", "SRG-A1", views, ISSUE,
                 underlay=None)
    return model
