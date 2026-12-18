"""Helpers for the Rheinhafen Quarter's detail models (Part 17): a new model in the quarter's
coordinates and spatial structure, profiles, extrusions, materials with styles, and textures.

Each detail model is a small piece of one building, modelled close up: the real profiles of an
aluminium mullion, the layers of a parapet, the plates and bolts of a steel bearing. It's in the
project's coordinates, with the same georeference as the building models, so it lands exactly
where its piece of the building is, and can be linked into the building model to check it.

Licence: GPL-3.0-or-later.
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell  # noqa: E402
import ifcopenshell.api.aggregate  # noqa: E402
import ifcopenshell.api.context  # noqa: E402
import ifcopenshell.api.feature  # noqa: E402
import ifcopenshell.api.geometry  # noqa: E402
import ifcopenshell.api.material  # noqa: E402
import ifcopenshell.api.project  # noqa: E402
import ifcopenshell.api.pset  # noqa: E402
import ifcopenshell.api.root  # noqa: E402
import ifcopenshell.api.spatial  # noqa: E402
import ifcopenshell.api.style  # noqa: E402
import ifcopenshell.api.type  # noqa: E402
import ifcopenshell.api.unit  # noqa: E402

import definitions as D  # noqa: E402
import s01_setup  # noqa: E402


class Detail:
    """A detail model: one building, one storey, and the helpers to fill it."""

    def __init__(self, name, building, storey, elevation):
        self.model = m = ifcopenshell.api.project.create_file(version="IFC4")
        project = ifcopenshell.api.root.create_entity(m, ifc_class="IfcProject", name="Rheinhafen Quarter")
        project.LongName = name
        project.Phase = "Tender"
        ifcopenshell.api.unit.assign_unit(m, length={"is_metric": True, "raw": "METERS"})
        model3d = ifcopenshell.api.context.add_context(m, context_type="Model")
        self.body = ifcopenshell.api.context.add_context(m, context_type="Model", context_identifier="Body",
                                                         target_view="MODEL_VIEW", parent=model3d)
        plan = ifcopenshell.api.context.add_context(m, context_type="Plan")
        ifcopenshell.api.context.add_context(m, context_type="Plan", context_identifier="Annotation",
                                             target_view="PLAN_VIEW", parent=plan)
        s01_setup._georeference(m)
        site = ifcopenshell.api.root.create_entity(m, ifc_class="IfcSite", name="Rheinhafen Quarter")
        site.RefElevation = D.ORIGIN[2]
        ifcopenshell.api.aggregate.assign_object(m, products=[site], relating_object=project)
        b = ifcopenshell.api.root.create_entity(m, ifc_class="IfcBuilding", name=building)
        ifcopenshell.api.aggregate.assign_object(m, products=[b], relating_object=site)
        self.storey = ifcopenshell.api.root.create_entity(m, ifc_class="IfcBuildingStorey", name=storey)
        self.storey.Elevation = elevation
        ifcopenshell.api.aggregate.assign_object(m, products=[self.storey], relating_object=b)
        for product in (site, b, self.storey):
            ifcopenshell.api.geometry.edit_object_placement(m, product=product)
        self.materials = {}
        self.types = {}
        self.textures = {}

    # --- materials and styles ----------------------------------------------------------------
    def material(self, name, category, colour, transparency=0.0, texture=None, specular=0.2):
        """An IfcMaterial with a surface style: a shading colour every viewer shows, a rendering
        for Blender, and optionally an image texture mapped by generated coordinates."""
        if name in self.materials:
            return self.materials[name]
        m = self.model
        mat = ifcopenshell.api.material.add_material(m, name=name, category=category)
        style = ifcopenshell.api.style.add_style(m, name=name)
        ifcopenshell.api.style.add_surface_style(m, style=style, ifc_class="IfcSurfaceStyleShading", attributes={
            "SurfaceColour": {"Name": None, "Red": colour[0], "Green": colour[1], "Blue": colour[2]},
            "Transparency": transparency})
        ifcopenshell.api.style.add_surface_style(m, style=style, ifc_class="IfcSurfaceStyleRendering", attributes={
            "SurfaceColour": {"Name": None, "Red": colour[0], "Green": colour[1], "Blue": colour[2]},
            "Transparency": transparency, "ReflectanceMethod": "NOTDEFINED", "SpecularColour": specular,
            "DiffuseColour": {"Name": None, "Red": colour[0], "Green": colour[1], "Blue": colour[2]}})
        if texture:   # an image, repeated; textured_box() maps it with real texture coordinates
            image = m.createIfcImageTexture(RepeatS=True, RepeatT=True, Mode="DIFFUSE", URLReference=texture)
            m.createIfcSurfaceStyleWithTextures([image])
            style.Styles = list(style.Styles) + [m.by_type("IfcSurfaceStyleWithTextures")[-1]]
            self.textures[name] = image
        ifcopenshell.api.style.assign_material_style(m, material=mat, style=style, context=self.body)
        self.materials[name] = mat
        return mat

    # --- elements ----------------------------------------------------------------------------
    def element(self, ifc_class, name, predefined=None, type_name=None, material=None, tag=None):
        m = self.model
        e = ifcopenshell.api.root.create_entity(m, ifc_class=ifc_class, name=name, predefined_type=predefined)
        if tag:
            e.Tag = tag
        ifcopenshell.api.spatial.assign_container(m, products=[e], relating_structure=self.storey)
        if type_name:
            key = (ifc_class, type_name)
            if key not in self.types:
                type_class = {"IfcMechanicalFastener": "IfcMechanicalFastenerType"}.get(ifc_class, ifc_class + "Type")
                t = ifcopenshell.api.root.create_entity(m, ifc_class=type_class, name=type_name,
                                                        predefined_type=predefined)
                if material:
                    ifcopenshell.api.material.assign_material(m, products=[t], material=material)
                self.types[key] = t
            ifcopenshell.api.type.assign_type(m, related_objects=[e], relating_type=self.types[key])
        elif material:
            ifcopenshell.api.material.assign_material(m, products=[e], material=material)
        ifcopenshell.api.geometry.edit_object_placement(m, product=e)
        return e

    def represent(self, element, items):
        m = self.model
        kind = "SweptSolid" if all(i.is_a("IfcExtrudedAreaSolid") for i in items) else \
            "Tessellation" if all(i.is_a("IfcTessellatedFaceSet") for i in items) else "SolidModel"
        rep = m.createIfcShapeRepresentation(self.body, "Body", kind, items)
        ifcopenshell.api.geometry.assign_representation(m, product=element, representation=rep)
        return element

    def recess(self, element, name, items):
        """Cut a recess out of an element: an IfcOpeningElement, RECESS, voiding it. Unlike an overlap,
        the element's faces go round the recess, so what sits in it isn't coplanar with anything."""
        m = self.model
        opening = ifcopenshell.api.root.create_entity(m, ifc_class="IfcOpeningElement", name=name,
                                                      predefined_type="RECESS")
        ifcopenshell.api.geometry.edit_object_placement(m, product=opening)
        rep = m.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items)
        ifcopenshell.api.geometry.assign_representation(m, product=opening, representation=rep)
        ifcopenshell.api.feature.add_feature(m, feature=opening, element=element)
        return opening

    def pset(self, element, name, properties):
        p = ifcopenshell.api.pset.add_pset(self.model, product=element, name=name)
        ifcopenshell.api.pset.edit_pset(self.model, pset=p, properties=properties)

    # --- geometry ----------------------------------------------------------------------------
    def axis(self, origin, z=(0, 0, 1), x=(1, 0, 0)):
        m = self.model
        return m.createIfcAxis2Placement3D(m.createIfcCartesianPoint([float(v) for v in origin]),
                                           m.createIfcDirection([float(v) for v in z]),
                                           m.createIfcDirection([float(v) for v in x]))

    def polyline(self, points):
        """A closed 2D polyline from points in metres (the first point is repeated at the end)."""
        m = self.model
        pts = [m.createIfcCartesianPoint([float(x), float(y)]) for x, y in points]
        return m.createIfcPolyline(pts + [pts[0]])

    def profile(self, name, outer, voids=()):
        """An arbitrary closed profile, with voids if any: a real section, point by point."""
        m = self.model
        if voids:
            return m.createIfcArbitraryProfileDefWithVoids("AREA", name, self.polyline(outer),
                                                           [self.polyline(v) for v in voids])
        return m.createIfcArbitraryClosedProfileDef("AREA", name, self.polyline(outer))

    def extrude(self, profile, origin, z, x, depth):
        """Sweep a profile: its plane is the placement's XY, extruded along the placement's Z."""
        return self.model.createIfcExtrudedAreaSolid(profile, self.axis(origin, z, x),
                                                     self.model.createIfcDirection([0.0, 0.0, 1.0]), float(depth))

    def box(self, x0, y0, z0, x1, y1, z1):
        """An axis-aligned box from two corners, as a rectangle extruded upwards."""
        m = self.model
        w, d = x1 - x0, y1 - y0
        profile = m.createIfcRectangleProfileDef("AREA", None, m.createIfcAxis2Placement2D(
            m.createIfcCartesianPoint([w / 2, d / 2])), float(w), float(d))
        return self.extrude(profile, (x0, y0, z0), (0, 0, 1), (1, 0, 0), z1 - z0)

    def rounded(self, name, width, height, radius, centre=(0.0, 0.0)):
        m = self.model
        return m.createIfcRoundedRectangleProfileDef("AREA", name, m.createIfcAxis2Placement2D(
            m.createIfcCartesianPoint([float(c) for c in centre])), float(width), float(height), float(radius))

    def textured_boxes(self, boxes, texture, tile):
        """Boxes as one triangulated face set, with texture coordinates in real units: each face
        is mapped flat, so the texture's tile (width, height in metres) lands at its true size.
        One face set and one texture map per element: Bonsai 0.9 reads a texture's first map."""
        m = self.model
        verts, uvs, tris = [], [], []
        for x0, y0, z0, x1, y1, z1 in boxes:
            corners = {"x": (x0, x1), "y": (y0, y1), "z": (z0, z1)}
            faces = [("y", y0, "x", "z", False), ("y", y1, "x", "z", True), ("x", x0, "y", "z", True),
                     ("x", x1, "y", "z", False), ("z", z0, "x", "y", True), ("z", z1, "x", "y", False)]
            for axis, value, u_axis, v_axis, flip in faces:
                start = len(verts)
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = {axis: value, u_axis: corners[u_axis][a], v_axis: corners[v_axis][b]}
                    verts.append([p["x"], p["y"], p["z"]])
                    uvs.append([p[u_axis] / tile[0], p[v_axis] / tile[1]])
                quad = [[start + 1, start + 2, start + 3], [start + 1, start + 3, start + 4]]
                tris += [list(reversed(q)) for q in quad] if flip else quad   # faces point outwards
        faceset = m.createIfcTriangulatedFaceSet(m.createIfcCartesianPointList3D(verts), None, True, tris, None)
        m.createIfcIndexedTriangleTextureMap([self.textures[texture]], faceset, m.createIfcTextureVertexList(uvs), tris)
        return faceset

    def cylinder(self, origin, direction, diameter, length):
        m = self.model
        d = np.array(direction, float)
        x = np.cross((0, 0, 1), d) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        return self.extrude(m.createIfcCircleProfileDef("AREA", None, None, diameter / 2), origin, d, x, length)


def save_texture(path, px_per_m=1000):
    """The warehouse's brick, as a texture of our own: 1928 Reichsformat brick, 250 × 120 × 65 mm,
    in English bond with 10 mm joints. One tile is eight stretchers wide and eight courses high,
    2.08 × 0.60 m, so it repeats seamlessly without the repeat showing. Licence: as the book's text."""
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(1928)
    w, h = 2.08, 0.60
    img = Image.new("RGB", (int(w * px_per_m), int(h * px_per_m)), (172, 163, 150))   # lime mortar
    draw = ImageDraw.Draw(img)
    # Image rows run downwards, texture v upwards: course 0 (stretchers) at the bottom.
    for course, (unit, offset) in enumerate([(0.26, 0.0), (0.13, 0.065)] * 4):
        top = h - (course + 1) * 0.075
        x = -offset
        while x < w:
            base = np.array([136, 64, 44]) + rng.normal(0, 9) + rng.normal(0, 8, 3)
            colour = tuple(int(v) for v in np.clip(base, 40, 220))
            for dx in (0.0, -w, w):   # wrapped copies, so the tile's edges match
                draw.rectangle([(x + dx) * px_per_m, (top + 0.005) * px_per_m,
                                (x + dx + unit - 0.010) * px_per_m - 1, (top + 0.075 - 0.005) * px_per_m - 1],
                               fill=colour)
            x += unit
    arr = np.asarray(img, dtype=np.float32) + rng.normal(0, 6, (img.height, img.width, 1))
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.SMOOTH).save(path)
