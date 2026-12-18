"""The office type library and the manufacturer's download for Chapter 51.

KMU-Library.ifc: an IFC4 project library holding the office's types, copied from the architecture
model with their materials, profiles and representations, and one type made by script, a bollard
(Chapter 51.2). manufacturer/RAD-Velo2.ifc and .obj: a fictional manufacturer's bicycle stand, as
manufacturers publish them: an IFC with one type and one placed occurrence, and the same shape
as a mesh.

Run: python project/harbour/library/build_library.py   (after the harbour build)
Licence: GPL-3.0-or-later.
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(HERE.parent / "build"))

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.type
import ifcopenshell.api.unit
import ifcopenshell.api.context
import ifcopenshell.api.aggregate
import ifcopenshell.api.spatial
import ifcopenshell.api.owner
import ifcopenshell.util.shape_builder

import kit

LIBRARY_TYPES = ["EW-385", "IW-100", "CW-250", "BW-300", "SL-250", "RS-280", "RF-400", "CO-400", "D-100-210",
                 "DP-100-210", "D-135-230", "W-135-200", "W-135-240", "W-135-120", "MU-60x200", "GL-40", "BS-200"]


def new_file(name, long_name):
    f = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name=name)
    project.LongName = long_name
    ifcopenshell.api.unit.assign_unit(f, units=[ifcopenshell.api.unit.add_si_unit(f, unit_type=u)
                                                 for u in ("LENGTHUNIT", "AREAUNIT", "VOLUMEUNIT")])
    kit.contexts(f)
    return f, project


def stand_mesh():
    """A hoop stand: two posts and a top rail, 0.80 m long, 0.90 m high, 48 mm tube, as boxes."""
    t, length, height, depth = 0.048, 0.80, 0.90, 0.25
    boxes = [(-length / 2, -t / 2, -depth, -length / 2 + t, t / 2, height),
             (length / 2 - t, -t / 2, -depth, length / 2, t / 2, height),
             (-length / 2, -t / 2, height - t, length / 2, t / 2, height)]
    verts, faces = [], []
    for x0, y0, z0, x1, y1, z1 in boxes:
        b = len(verts)
        verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces += [[b + i for i in q] for q in ([0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7])]
    return verts, faces


def body(f, verts, faces):
    ctx = kit.context(f, "Body", "MODEL_VIEW")
    item = f.createIfcPolygonalFaceSet(f.createIfcCartesianPointList3D(verts), True,
                                        [f.createIfcIndexedPolygonalFace([i + 1 for i in face]) for face in faces], None)
    return f.createIfcShapeRepresentation(ctx, "Body", "Tessellation", [item])


def manufacturer():
    f, project = new_file("Velo 2", "Radhaus Systeme GmbH: Velo 2 bicycle stand")
    steel = ifcopenshell.api.material.add_material(f, name="Steel, hot-dip galvanised", category="steel")
    stand_type = ifcopenshell.api.root.create_entity(f, ifc_class="IfcFurnitureType", name="Velo 2",
                                                     predefined_type="USERDEFINED")
    stand_type.ElementType = "BICYCLE_STAND"
    stand_type.Description = "Hoop stand for two bicycles, set in concrete, 800 x 900 mm"
    ifcopenshell.api.material.assign_material(f, products=[stand_type], material=steel)
    rep = body(f, *stand_mesh())
    ifcopenshell.api.geometry.assign_representation(f, product=stand_type, representation=rep)
    pset = ifcopenshell.api.pset.add_pset(f, product=stand_type, name="Pset_ManufacturerTypeInformation")
    ifcopenshell.api.pset.edit_pset(f, pset=pset, properties={
        "Manufacturer": "Radhaus Systeme GmbH", "ModelLabel": "Velo 2", "ModelReference": "RS-V2-GV",
        "ProductionYear": "2026", "ArticleNumber": "100-2048"})
    pset = ifcopenshell.api.pset.add_pset(f, product=stand_type, name="RS_Product")
    ifcopenshell.api.pset.edit_pset(f, pset=pset, properties={"Bicycles": 2, "Fixing": "Set in concrete, 250 mm",
                                                              "Finish": "Hot-dip galvanised", "Website": "radhaus.example"})
    site = ifcopenshell.api.root.create_entity(f, ifc_class="IfcSite", name="Default Site")
    ifcopenshell.api.aggregate.assign_object(f, products=[site], relating_object=project)
    kit.place(f, site)
    occurrence = ifcopenshell.api.root.create_entity(f, ifc_class="IfcFurniture", name="Velo 2", predefined_type="USERDEFINED")
    occurrence.ObjectType = "BICYCLE_STAND"
    ifcopenshell.api.spatial.assign_container(f, products=[occurrence], relating_structure=site)
    kit.place(f, occurrence)
    ifcopenshell.api.type.assign_type(f, related_objects=[occurrence], relating_type=stand_type)
    out = HERE / "manufacturer"
    f.write(str(out / "RAD-Velo2.ifc"))
    verts, faces = stand_mesh()
    with open(out / "RAD-Velo2.obj", "w") as obj:
        obj.write("# Radhaus Systeme Velo 2, metres, Z up\no Velo2\n")
        for v in verts:
            obj.write("v {:.4f} {:.4f} {:.4f}\n".format(*v))
        for face in faces:
            obj.write("f " + " ".join(str(i + 1) for i in face) + "\n")


def library():
    source = ifcopenshell.open(str(ROOT / "project" / "harbour" / "ARC-07-interiors.ifc"))
    f, project = new_file("KMU Library", "KMU Architekten: office type library, v1.0")
    lib = ifcopenshell.api.root.create_entity(f, ifc_class="IfcProjectLibrary", name="KMU Library")
    ifcopenshell.api.project.assign_declaration(f, definitions=[lib], relating_context=project)
    for name in LIBRARY_TYPES:
        element = next(t for t in source.by_type("IfcTypeObject") if t.Name == name)
        copied = ifcopenshell.api.project.append_asset(f, library=source, element=element)
        ifcopenshell.api.project.assign_declaration(f, definitions=[copied], relating_context=lib)
    # A type made by script (Chapter 52.2): a bollard, 150 mm across, 900 mm high, with a body.
    concrete = next(m for m in f.by_type("IfcMaterial") if m.Name == "Concrete")
    bollard = ifcopenshell.api.root.create_entity(f, ifc_class="IfcFurnitureType", name="BL-150",
                                                  predefined_type="USERDEFINED")
    bollard.ElementType = "BOLLARD"
    bollard.Description = "Bollard, precast concrete, 150 diameter, 900 high"
    builder = ifcopenshell.util.shape_builder.ShapeBuilder(f)
    circle = builder.circle(radius=0.075)
    solid = builder.extrude(circle, magnitude=0.9)
    rep = builder.get_representation(kit.context(f, "Body", "MODEL_VIEW"), [solid])
    ifcopenshell.api.geometry.assign_representation(f, product=bollard, representation=rep)
    ifcopenshell.api.material.assign_material(f, products=[bollard], material=concrete)
    ifcopenshell.api.project.assign_declaration(f, definitions=[bollard], relating_context=lib)
    f.write(str(HERE / "KMU-Library.ifc"))
    return f


if __name__ == "__main__":
    manufacturer()
    f = library()
    print("library types:", [t.Name for t in f.by_type("IfcTypeObject")])
