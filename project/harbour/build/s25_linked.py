"""ARC, step 25: the surveyor's model linked and drawn (BRIEF.md § 7).

Links SIT-01-survey.ifc (the terrain, the four plane trees and the quay wall) as Bonsai's Link IFC
does: an IfcDocumentInformation with Scope LINKED_MODEL and a reference to the file, relative to
this model, with an identity transformation (both models share the map conversion). The site plan,
elevations and sections draw it; the building plans leave the terrain and trees out. Chapter 65.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.document
import ifcopenshell.api.pset
import ifcopenshell.util.element
import numpy as np

CHECKPOINT = "ARC-25-linked"
LINK = "../harbour-site/SIT-01-survey.ifc"


def build(model):
    information = ifcopenshell.api.document.add_information(model)
    information.Name = "SIT-01-survey.ifc"
    information.Scope = "LINKED_MODEL"
    reference = ifcopenshell.api.document.add_reference(model, information=information)
    reference[1] = ",".join(str(v) for v in np.eye(4).flatten().tolist())
    reference.Location = LINK

    for camera in model.by_type("IfcAnnotation"):
        if camera.ObjectType != "DRAWING" or camera.Name == "SITE PLAN":
            continue
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
        if pset["TargetView"] == "PLAN_VIEW":
            ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]),
                                            properties={"Exclude": f"{pset['Exclude']} + IfcGeographicElement"})
    return model
