"""SIT, step 4: the external works drawings (Chapter 77.2).

The external works are the architect's: KMU Architekten's landscape drawings, on the office's A1
title block at construction issue C01: a plan of the whole plot at 1:200, cut 1.2 m above the
yard, with the buildings linked from ARC-32 in grey. The survey's existing ground is left out: the
paving and the planted strip take its place. The paving's surfaces are meshes, and the folds between
their triangles, the falls, are drawn fine and grey.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "build"))

import drawing_sets as DS

CHECKPOINT = "SIT-04-drawings"
ISSUE = ("C01", "2027-01-15", "Construction issue")
SITE = (47.5, 20.0), (106.0, 54.0)
SETTINGS = {"Scale": "1/200", "HumanScale": "1:200",
            "Exclude": 'IfcSpace + IfcFurniture + IfcOpeningElement + IfcGeographicElement, Name="Existing ground"'}


def build(model):
    views = [("L EXTERNAL WORKS", 0.0, *SITE, 1.2, SETTINGS)]
    DS.build_set(model, CHECKPOINT, HERE.parent, "L", "Landscape", "KMU Architekten", "KMU-L-A1", views, ISSUE,
                 underlay=DS.SITE_UNDERLAY_CSS)
    DS.finished_views(model)
    return model
