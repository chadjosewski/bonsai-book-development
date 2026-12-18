"""ARC, step 11: a manufacturer's product from the office library (BRIEF.md § 3, external works).

The cycle stands: Radhaus Systeme's Velo 2, appended from the manufacturer's IFC download
(library/manufacturer/RAD-Velo2.ifc) with its type, material, body and property sets, and placed
eight times along the street in front of the warehouse, contained in the site. Chapter 51 appends
and places them with the Project Library panel.

Licence: GPL-3.0-or-later.
"""
import pathlib

import ifcopenshell
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type

import definitions as D
import kit

CHECKPOINT = "ARC-11-library"
DOWNLOAD = pathlib.Path(__file__).resolve().parent.parent / "library" / "manufacturer" / "RAD-Velo2.ifc"
STANDS = [(D.ORIGIN_B[0] + 3.0 + 1.2 * i, -1.6) for i in range(8)]     # 1.2 m apart, 1.6 m in front of the warehouse


def build(model):
    source = ifcopenshell.open(str(DOWNLOAD))
    stand_type = ifcopenshell.api.project.append_asset(model, library=source,
                                                       element=source.by_type("IfcFurnitureType")[0])
    site = model.by_type("IfcSite")[0]
    for n, (x, y) in enumerate(STANDS, start=1):
        stand = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurniture", name=f"Cycle stand {n}",
                                                    predefined_type="USERDEFINED")
        stand.ObjectType = "BICYCLE_STAND"
        ifcopenshell.api.spatial.assign_container(model, products=[stand], relating_structure=site)
        kit.place(model, stand, x, y, 0.0, (0.0, 1.0))
        ifcopenshell.api.type.assign_type(model, related_objects=[stand], relating_type=stand_type)
    kit.status(model, model.by_type("IfcFurniture"), "NEW")
    return model
