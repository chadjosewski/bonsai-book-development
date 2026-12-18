"""Chapter 31: drawing styles. Every drawing uses the project's own stylesheet, kmu.css (in
project/drawings/assets), instead of Bonsai's default.css. The CSS is a file beside the IFC; the
model only records which file each drawing uses."""
import ifcopenshell.api.pset
import ifcopenshell.util.element

CHECKPOINT = "31-styles"

STYLESHEET = "drawings/assets/kmu.css"


def build(model):
    cameras = sorted((a for a in model.by_type("IfcAnnotation") if a.ObjectType == "DRAWING"), key=lambda a: a.id())
    for camera in cameras:
        pset = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing")
        ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"Stylesheet": STYLESHEET})
    return model
