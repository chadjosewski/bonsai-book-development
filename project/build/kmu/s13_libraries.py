"""Chapter 13: append a wall, slab, column and door type from Bonsai's IFC4 demo library."""
import ifcopenshell
import ifcopenshell.api.project

from common import LIBRARIES, by_name

CHECKPOINT = "13-libraries"

TYPES = [("IfcWallType", "WAL200"), ("IfcSlabType", "FLR200"), ("IfcColumnType", "C1"), ("IfcDoorType", "DT01")]


def build(model):
    library = ifcopenshell.open(str(LIBRARIES / "IFC4 Demo Library.ifc"))
    for ifc_class, name in TYPES:
        ifcopenshell.api.project.append_asset(model, library=library, element=by_name(library, ifc_class, name))
    return model
