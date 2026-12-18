"""MBR-STR-C01: the construction issue of MBR-STR (BRIEF.md § 10, Chapter 105).

The same build as s03_structure, after definitions.construction_issue() has fixed the four planted faults.
It's seeded from MBR-STR, so every element that hasn't changed keeps its GlobalId from the design issue.

Licence: GPL-3.0-or-later.
"""
import definitions as D
import s03_structure as design

CHECKPOINT = "MBR-STR-C01"
GUID_SEED = "MBR-STR"


def build(model=None):
    D.construction_issue()
    model = design.build()
    model.by_type("IfcProject")[0].Phase = "Construction issue C01"
    return model
