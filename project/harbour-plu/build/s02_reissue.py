"""PLU, step 2: the plumbing consultant's reissue, PLU-02, after Chapter 66's comment.

The same model set out from the right datum: the site back at the project's ±0.00, so everything
comes down 0.5 m. Nothing else changes, so the sprinkler mains now sit 60 mm below the car park's
clear height, which Chapter 68's clearance check finds.

Licence: GPL-3.0-or-later.
"""
import numpy as np

import ifcopenshell.api.geometry

CHECKPOINT = "PLU-02-plumbing"


def build(model):
    site = model.by_type("IfcSite")[0]
    ifcopenshell.api.geometry.edit_object_placement(model, product=site, matrix=np.eye(4), should_transform_children=True)
    return model
