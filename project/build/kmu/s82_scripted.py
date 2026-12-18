"""Chapter 81: IfcOpenShell in Python. The chapter's daylight.py, run on the model: each space's
window-to-floor ratio, recorded in a KMU_Daylight property set against the office's 10% target.
The same code as project/scripts/daylight.py, without Bonsai's model handle; run in Bonsai with
the owner set, the new sets get owner histories."""
import sys
import pathlib

import ifcopenshell.api.pset
import ifcopenshell.util.element as E

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import as_owner  # noqa: E402

CHECKPOINT = "82-scripted"

TARGET = 0.10  # the office's target: windows at least 10% of the floor area
STAMP = 1796423059


def build(model):
    with as_owner(model, STAMP):
        for space in sorted(model.by_type("IfcSpace"), key=lambda s: s.id()):
            storey = E.get_aggregate(space)
            windows = [e for e in E.get_contained(storey) if e.is_a("IfcWindow")]
            window_area = sum(w.OverallWidth * w.OverallHeight for w in windows)
            floor_area = E.get_pset(space, "Qto_SpaceBaseQuantities", "NetFloorArea")
            ratio = window_area / floor_area

            pset = E.get_pset(space, "KMU_Daylight")
            pset = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=space, name="KMU_Daylight")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
                "WindowArea": round(window_area, 2), "WindowToFloorRatio": round(ratio, 3), "MeetsTarget": ratio >= TARGET})
    return model
