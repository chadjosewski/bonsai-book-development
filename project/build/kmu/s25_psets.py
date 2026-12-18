"""Chapter 25: properties. Common property sets on the types (one place to edit, inherited by every
occurrence), a fire-rating override on the ground-floor street wall, and a custom KMU_Handover set
on two walls."""
import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.util.element
import ifcopenshell.util.placement

CHECKPOINT = "25-psets"

TYPE_PSETS = {
    ("IfcWallType", "EW-340"): ("Pset_WallCommon", {"Reference": "EW-340", "LoadBearing": True, "IsExternal": True,
                                                    "FireRating": "REI 90", "ThermalTransmittance": 0.21}),
    ("IfcSlabType", "SL-220"): ("Pset_SlabCommon", {"Reference": "SL-220", "LoadBearing": True, "IsExternal": False, "FireRating": "REI 90"}),
    ("IfcColumnType", "CO-300"): ("Pset_ColumnCommon", {"Reference": "CO-300", "LoadBearing": True, "IsExternal": False, "FireRating": "R 90"}),
    ("IfcBeamType", "BE-300x500"): ("Pset_BeamCommon", {"Reference": "BE-300x500", "LoadBearing": True, "IsExternal": False, "FireRating": "R 90"}),
    ("IfcDoorType", "D01"): ("Pset_DoorCommon", {"Reference": "D01", "IsExternal": True, "FireRating": "EI 30", "ThermalTransmittance": 1.3}),
    ("IfcWindowType", "W01"): ("Pset_WindowCommon", {"Reference": "W01", "IsExternal": True, "ThermalTransmittance": 1.1}),
    ("IfcWindowType", "W02"): ("Pset_WindowCommon", {"Reference": "W02", "IsExternal": True, "ThermalTransmittance": 1.1}),
}
STREET_WALL = (0.0, 0.0, 0.0)          # ground floor, south (Hafenstraße) wall: higher fire rating
HANDOVER_WALLS = [(0.0, 0.0, 0.0), (18.0, 12.0, 4.0)]


def build(model):
    for (ifc_class, name), (pset_name, properties) in TYPE_PSETS.items():
        element_type = next(t for t in model.by_type(ifc_class) if t.Name == name)
        pset = ifcopenshell.api.pset.add_pset(model, product=element_type, name=pset_name)
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties=properties)

    walls = {_origin(w): w for w in model.by_type("IfcWall")}
    pset = ifcopenshell.api.pset.add_pset(model, product=walls[STREET_WALL], name="Pset_WallCommon")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"FireRating": "REI 120"})
    for origin in HANDOVER_WALLS:
        pset = ifcopenshell.api.pset.add_pset(model, product=walls[origin], name="KMU_Handover")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={
            "CostGroup": "331", "Supplier": "TBC", "Warranty": model.create_entity("IfcCountMeasure", 5.0)})
    return model


def _origin(element):
    matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
    return tuple(round(float(v), 3) + 0.0 for v in matrix[:3, 3])
