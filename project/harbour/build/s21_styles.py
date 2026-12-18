"""ARC, step 21: the office stylesheet per scale and per phase (BRIEF.md § 9).

Every drawing uses drawings/assets/kmu.css: the Core tier's KMU stylesheet with rules per scale,
and per phase for drawings that ask for it. The market hall gets three phase plans, copies of its
plan: existing (the building as found: the new elements left out), demolition (what goes, in
yellow) and new (what's kept in grey and what's added in red: the demolished left out). The phase
plans name the status in EPset_Drawing.Metadata, so Bonsai writes it as a class the stylesheet
colours. Chapter 61 sets this up.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell.api.pset
import ifcopenshell.util.element

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402

CHECKPOINT = "ARC-21-styles"
STATUS = "/Pset_.*Common/.Status"
PHASES = [  # name, exclude, metadata
    ("B MARKET HALL EXISTING", f"IfcSpace + IfcFurniture + {STATUS}=NEW", None),
    ("B MARKET HALL DEMOLITION", f"IfcSpace + IfcFurniture + {STATUS}=NEW", STATUS),
    ("B MARKET HALL NEW", f"IfcSpace + IfcFurniture + {STATUS}=DEMOLISH", STATUS),
]


def build(model):
    for camera in model.by_type("IfcAnnotation"):
        if camera.ObjectType == "DRAWING":
            pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]),
                                            properties={"Stylesheet": "drawings/assets/kmu.css"})
    pattern = drawings.camera(model, "B MARKET HALL PLAN")
    settings = ifcopenshell.util.element.get_pset(pattern, "EPset_Drawing")
    matrix = drawings._matrix(pattern)
    for name, exclude, metadata in PHASES:
        properties = {k: v for k, v in settings.items() if k not in ("id", "TargetView")}
        properties["Exclude"] = exclude
        if metadata:
            properties["Metadata"] = metadata
        camera = drawings.add_drawing(model, name, "PLAN_VIEW", matrix, 44.0, 30.0, 5.0, properties)
        drawings.sync_references(model, camera)
    return model
