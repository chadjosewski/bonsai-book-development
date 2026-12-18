"""ARC, step 30: the apartments' furniture and kitchens (BRIEF.md § 7: "finishes, furniture").

A kitchen run in every living room, beds and wardrobes in every bedroom, a sofa and a dining table:
what the general arrangement plans show, so that the rooms can be seen to work, and what the
services follow (the kitchens' sinks and extracts, the bedrooms' sockets). Simple boxes on
IfcFurnitureType types, the way a library's placeholder types are made (Chapter 51), laid out for
the west apartments and mirrored for the east, as step 29 lays out the rooms.

The offices and shops are let as shells (category A fit-out), so their tenants furnish them; the
models show none there.

Licence: GPL-3.0-or-later.
"""
import math

import numpy as np

import ifcopenshell.api.geometry
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type

import definitions as D
import kit
import s29_fitout as fitout

CHECKPOINT = "ARC-30-furniture"

# Name: (predefined type, width, depth, height), in metres.
TYPES = {
    "KIT-3000": ("USERDEFINED", 3.0, 0.6, 0.9, "Kitchen run, 3.0 m, with sink and hob"),
    "BED-1600": ("BED", 1.6, 2.0, 0.45, "Double bed, 1.6 x 2.0 m"),
    "BED-900": ("BED", 0.9, 2.0, 0.45, "Single bed, 0.9 x 2.0 m"),
    "WAR-1800": ("USERDEFINED", 1.8, 0.6, 2.2, "Wardrobe, 1.8 m"),
    "WAR-1200": ("USERDEFINED", 1.2, 0.6, 2.2, "Wardrobe, 1.2 m"),
    "SOF-2200": ("SOFA", 2.2, 0.9, 0.8, "Sofa, three seats"),
    "TAB-1600": ("TABLE", 1.6, 0.9, 0.75, "Dining table for six"),
}
# Per west apartment: (type, centre x, centre y, turned 90°), in plan; width along x unless turned.
FURNITURE = {
    "4-room apartment west": [("KIT-3000", 2.0, 5.65, False), ("TAB-1600", 2.2, 3.4, False),
                              ("SOF-2200", 5.6, 2.2, False), ("BED-1600", 2.2, 14.0, False),
                              ("WAR-1800", 1.4, 11.2, False), ("BED-1600", 6.2, 14.0, False),
                              ("WAR-1200", 7.55, 12.2, True), ("BED-900", 0.9, 8.2, False)],
    "3-room apartment west": [("KIT-3000", 23.65, 2.6, True), ("TAB-1600", 21.4, 5.0, False),
                              ("SOF-2200", 18.6, 1.4, False), ("BED-1600", 9.8, 2.95, False),
                              ("WAR-1800", 8.4, 1.6, True), ("BED-900", 13.0, 2.9, False),
                              ("WAR-1200", 15.7, 3.6, False)],
    "2-room apartment west": [("KIT-3000", 19.65, 12.4, True), ("TAB-1600", 17.0, 12.0, False),
                              ("SOF-2200", 14.4, 15.9, False), ("BED-1600", 10.0, 13.9, False),
                              ("WAR-1800", 8.4, 15.5, True)],
}


def _type(model, name):
    predefined, w, d, h, description = TYPES[name]
    element_type = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurnitureType", name=name,
                                                       predefined_type=predefined)
    element_type.Description = description
    if predefined == "USERDEFINED":
        element_type.ElementType = "KITCHEN" if name.startswith("KIT") else "WARDROBE"
    body = kit.extrusion(model, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], h)
    ifcopenshell.api.geometry.assign_representation(model, product=element_type, representation=body)
    return element_type


def build(model):
    types = {name: _type(model, name) for name in TYPES}
    layouts = {}
    for west, items in FURNITURE.items():
        layouts[west] = items
        east, axis = fitout.LAYOUTS[west]["mirror"]
        layouts[east] = [(t, axis - x, y, turned) for t, x, y, turned in items]
    zones = {(z.Name.split(".")[0], z.LongName): z for z in model.by_type("IfcZone")}
    for spec in D.STOREYS_A:
        if D.PLAN_OF.get(spec.name) != "Apartments":
            continue
        container = kit.storey(model, spec.name)
        level = f"{D.STOREYS_A.index(spec) - 1:02d}"
        for long_name, items in layouts.items():
            apartment = zones[(level, long_name)].Name
            for n, (type_name, x, y, turned) in enumerate(items, start=1):
                item = ifcopenshell.api.root.create_entity(model, ifc_class="IfcFurniture",
                                                           name=f"{apartment} {TYPES[type_name][4].split(',')[0].lower()} {n}")
                ifcopenshell.api.spatial.assign_container(model, products=[item], relating_structure=container)
                matrix = np.eye(4)
                if turned:
                    a = math.pi / 2
                    matrix[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
                matrix[:3, 3] = (x, y, spec.elevation)
                ifcopenshell.api.geometry.edit_object_placement(model, product=item, matrix=matrix, is_si=True)
                ifcopenshell.api.type.assign_type(model, related_objects=[item], relating_type=types[type_name])
    return model
