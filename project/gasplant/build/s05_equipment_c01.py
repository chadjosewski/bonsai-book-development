"""MBR-EQP-C01: the construction issue of MBR-EQP (BRIEF.md § 10, Chapter 105).

The same build as s01_equipment, after definitions.construction_issue() has fixed the four planted faults.
It's seeded from MBR-EQP, so every element that hasn't changed keeps its GlobalId from the design issue.

Licence: GPL-3.0-or-later.
"""
import definitions as D
import s01_equipment as design

CHECKPOINT = "MBR-EQP-C01"
GUID_SEED = "MBR-EQP"


def build(model=None):
    D.construction_issue()
    model = design.build()
    model.by_type("IfcProject")[0].Phase = "Construction issue C01"
    return model
