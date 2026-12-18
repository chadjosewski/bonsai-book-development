"""ELE, step 7: Elektroplan KA's construction drawings for the electrical services (Chapter 77.2).

A plan of every storey of Building A and of the market hall and gallery, cut just under the slab
soffit, so that the light fittings and detectors on the ceilings and the sockets below are all drawn, on
Elektroplan KA's A1 title block at construction issue C01, with the architect's ARC-32 linked in
grey (scripts/drawings/create_set.py).

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import drawing_sets as DS

CHECKPOINT = "ELE-06-drawings"
ISSUE = ("C01", "2027-01-15", "Construction issue")
STOREYS = ("B1", "Ground floor", "Level 1", "Level 2", "Level 3", "Level 4", "Level 5", "Roof")


def build(model):
    views = DS.plan_views(model, "E", STOREYS, building_b=(("Market hall", 3.9), ("Gallery", 3.0)))
    DS.build_set(model, CHECKPOINT, HERE.parent, "E", "Electrical", "Elektroplan KA", "EPK-A1", views, ISSUE)
    return model
