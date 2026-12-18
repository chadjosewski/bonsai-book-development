"""Drawings without Blender: Bonsai's "add drawing" and its automatic reference annotations
(grid lines, storey levels, section lines, elevation markers), ported to plain IfcOpenShell.

Bonsai stores a drawing as data in the IFC:
- a camera: an IfcAnnotation with ObjectType DRAWING, placed where the camera stands, with an
  IfcBlock body the size of the view (width × height × depth, looking down its local −Z);
- an IfcGroup (ObjectType DRAWING) holding the camera and every annotation on the drawing,
  itself in the DRAWINGS group;
- an EPset_Drawing property set (target view, scale, stylesheet and so on);
- an IfcDocumentInformation (Scope DRAWING) under the DRAWINGS document, with a reference to the
  drawing's SVG.

The reference rules follow bonsai/tool/drawing.py (0.9.0). Bonsai works in Blender camera space;
here the camera matrix is the camera's IFC placement, which is the same thing.

Licence: GPL-3.0-or-later (ported from Bonsai, which is GPL-3.0-or-later).
"""
import numpy as np

import ifcopenshell.api.document
import ifcopenshell.api.drawing
import ifcopenshell.api.geometry
import ifcopenshell.api.group
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.representation
import ifcopenshell.util.shape_builder

CLIP_START = 0.002                  # Bonsai's camera clip start: 2 mm
ANNOTATION_OFFSET = CLIP_START + 0.05   # annotations sit just in front of the camera
MARGIN = 0.015                      # paper margin in ortho_view_frame, scaled by the drawing scale

DEFAULT_PSET = {
    "Scale": "1/100", "HumanScale": "1:100", "HasUnderlay": False, "HasLinework": True,
    "HasAnnotation": True, "GlobalReferencing": True,
    "Stylesheet": "drawings/assets/default.css", "Markers": "drawings/assets/markers.svg",
    "Symbols": "drawings/assets/symbols.svg", "Patterns": "drawings/assets/patterns.svg",
    "ShadingStyles": "drawings/assets/shading_styles.json", "CurrentShadingStyle": "Blender Default",
}


# --- cameras ----------------------------------------------------------------------------------

def camera_matrix(location, x_axis, y_axis):
    """A camera placement: it looks along its local −Z, with local +Y up on the paper."""
    x, y = np.array(x_axis, float), np.array(y_axis, float)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), location
    return m


def plan_matrix(x, y, storey_elevation, cut=1.6):
    return camera_matrix((x, y, storey_elevation + cut), (1, 0, 0), (0, 1, 0))


def reflected_plan_matrix(x, y, storey_elevation, cut=1.6):
    # Looking up: Bonsai flips the camera's Z; stored in IFC as a 180° turn about X.
    return camera_matrix((x, y, storey_elevation + cut), (1, 0, 0), (0, -1, 0))


def elevation_matrix(location, facing):
    """facing: the facade's side, NORTH/SOUTH/EAST/WEST. The camera looks at it from outside."""
    look = {"NORTH": (0, -1, 0), "SOUTH": (0, 1, 0), "EAST": (-1, 0, 0), "WEST": (1, 0, 0)}[facing]
    return _looking(location, look)


def section_matrix(location, looking):
    """looking: the direction the section looks, NORTH/SOUTH/EAST/WEST."""
    look = {"NORTH": (0, 1, 0), "SOUTH": (0, -1, 0), "EAST": (1, 0, 0), "WEST": (-1, 0, 0)}[looking]
    return _looking(location, look)


def _looking(location, look):
    z = -np.array(look, float)
    up = np.array((0, 0, 1.0))
    x = np.cross(up, z)
    return camera_matrix(location, x, up)


def add_drawing(model, name, target_view, matrix, width, height, depth, properties=None):
    """Bonsai's Drawings › + then Create Drawing: camera, group, EPset_Drawing, document."""
    body = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    camera = ifcopenshell.api.root.create_entity(model, ifc_class="IfcAnnotation", name=name)
    camera.ObjectType = "DRAWING"
    ifcopenshell.api.geometry.edit_object_placement(model, product=camera, matrix=matrix)
    block = model.createIfcBlock(
        model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((-width / 2, -height / 2, -depth))),
        width, height, depth)
    representation = model.createIfcShapeRepresentation(body, "Body", "CSG", [model.createIfcCsgSolid(block)])
    ifcopenshell.api.geometry.assign_representation(model, product=camera, representation=representation)

    group = ifcopenshell.api.group.add_group(model)
    ifcopenshell.api.group.edit_group(model, group=group, attributes={"Name": name, "ObjectType": "DRAWING"})
    ifcopenshell.api.group.assign_group(model, group=group, products=[camera])
    ifcopenshell.api.group.assign_group(model, group=_parent_group(model), products=[group])

    pset = ifcopenshell.api.pset.add_pset(model, product=camera, name="EPset_Drawing")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"TargetView": target_view, **DEFAULT_PSET, **(properties or {})})

    information = ifcopenshell.api.document.add_information(model, parent=_parent_document(model))
    ifcopenshell.api.document.edit_information(model, information=information,
                                               attributes={"Identification": "X", "Name": name, "Scope": "DRAWING"})
    reference = ifcopenshell.api.document.add_reference(model, information=information)
    ifcopenshell.api.document.edit_reference(model, reference=reference, attributes={"Location": f"drawings/{name}.svg"})
    ifcopenshell.api.document.assign_document(model, products=[camera], document=reference)
    return camera


def _parent_group(model):
    for group in model.by_type("IfcGroup"):
        if group.Name == "DRAWINGS" and group.ObjectType == "DRAWINGS":
            return group
    group = ifcopenshell.api.group.add_group(model)
    ifcopenshell.api.group.edit_group(model, group=group, attributes={"Name": "DRAWINGS", "ObjectType": "DRAWINGS"})
    return group


def _parent_document(model):
    for document in model.by_type("IfcDocumentInformation"):
        if document.Name == "DRAWINGS" and document.Scope == "DRAWINGS":
            return document
    document = ifcopenshell.api.document.add_information(model)
    ifcopenshell.api.document.edit_information(model, information=document, attributes={
        "Identification": "DRAWINGS", "Name": "DRAWINGS", "Scope": "DRAWINGS"})
    return document


# --- reading a drawing back ---------------------------------------------------------------------

def drawing_group(camera):
    return next(rel.RelatingGroup for rel in camera.HasAssignments
                if rel.is_a("IfcRelAssignsToGroup") and rel.RelatingGroup.ObjectType == "DRAWING")


def target_view(camera):
    return ifcopenshell.util.element.get_pset(camera, "EPset_Drawing", "TargetView")


def _matrix(element):
    return ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)


def _block(camera):
    for representation in camera.Representation.Representations:
        for item in representation.Items:
            if item.is_a("IfcCsgSolid"):
                b = item.TreeRootExpression
                return b.XLength, b.YLength, b.ZLength


def _frame(camera):
    """Bonsai's ortho_view_frame: the view's bounds in camera space, inset by the paper margin."""
    width, height, depth = _block(camera)
    aspect = height / width
    scale = _scale(camera)
    xm, ym = MARGIN * scale, MARGIN * scale * aspect
    return (-width / 2 + xm, width / 2 - xm, -height / 2 + ym, height / 2 - ym, -CLIP_START, -depth)


def _scale(camera):
    numerator, denominator = ifcopenshell.util.element.get_pset(camera, "EPset_Drawing", "Scale").split("/")
    return float(numerator) / float(denominator)


def _corners(camera):
    width, height, depth = _block(camera)
    m = _matrix(camera)
    local = [(x, y, z) for x in (-width / 2, width / 2) for y in (-height / 2, height / 2) for z in (-depth, 0.0)]
    return [(m @ np.array((*p, 1.0)))[:3] for p in local]


def _perpendicular(a, b):
    """Bonsai's is_matrix_perpendicular: some axis of a is at 90° to the same axis of b."""
    for i in range(3):
        u, v = a[:3, i], b[:3, i]
        cos = np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v))
        if abs(np.arccos(np.clip(cos, -1, 1)) - np.pi / 2) < 1e-5:
            return True
    return False


def _boxes_overlap(a, b):
    """Separating-axis test for two cameras' view boxes (Bonsai uses a BVH overlap)."""
    ma, mb = _matrix(a), _matrix(b)
    ca, cb = np.array(_corners(a)), np.array(_corners(b))
    axes = [ma[:3, i] for i in range(3)] + [mb[:3, i] for i in range(3)]
    axes += [np.cross(u, v) for u in axes[:3] for v in axes[3:]]
    for axis in axes:
        if np.linalg.norm(axis) < 1e-9:
            continue
        pa, pb = ca @ axis, cb @ axis
        if pa.max() < pb.min() - 1e-9 or pb.max() < pa.min() - 1e-9:
            return False
    return True


def _is_rcp(camera):
    return target_view(camera) == "REFLECTED_PLAN_VIEW"


def _blender_matrix(camera):
    """The camera as Bonsai holds it in Blender. A reflected ceiling plan is a mirrored camera
    there (Z scaled by −1, X and Y as in a plan); IFC can't store scale, so the placement is
    turned 180° about X instead."""
    m = np.array(_matrix(camera), float)
    if _is_rcp(camera):
        m[:3, 1] *= -1
    return m


def annotation_matrix(camera, matrix=None):
    """Bonsai's get_default_annotation_matrix: just in front of the camera's cut plane.
    For a reflected ceiling plan the mirror is dropped and the offset points the other way."""
    m = np.array(_matrix(camera) if matrix is None else matrix, float)
    direction = -1.0
    if _is_rcp(camera):
        direction = 1.0
        if matrix is None:
            m[:3, 1] *= -1
            m[:3, 2] *= -1
    m[:3, 3] = m[:3, 3] + direction * m[:3, 2] / np.linalg.norm(m[:3, 2]) * ANNOTATION_OFFSET
    return m


def _clip(bounds, p1, p2):
    """Liang–Barsky, as in Bonsai's helper.clip_segment (XY only)."""
    xmin, xmax, ymin, ymax = bounds[:4]
    d = p2 - p1
    t1, t2 = 0.0, 1.0
    for p, q in ((-d[0], p1[0] - xmin), (d[0], xmax - p1[0]), (-d[1], p1[1] - ymin), (d[1], ymax - p1[1])):
        if abs(p) < 1e-4:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            t1 = max(t1, t)
        else:
            t2 = min(t2, t)
    if t1 >= t2:
        return None
    return [p1 + d * t1, p1 + d * t2]


def _elevate(bounds, p1, p2):
    """Bonsai's helper.elevate_segment: a line seen end-on becomes a vertical line on the drawing."""
    d = p2 - p1
    if not (abs(d[0]) < 1e-4 and abs(d[1]) < 1e-4):
        return None
    return [np.array((p1[0], bounds[2], bounds[4])), np.array((p1[0], bounds[3], bounds[4]))]


def _to_camera(camera, points):
    inverse = np.linalg.inv(_blender_matrix(camera))
    return [(inverse @ np.array((*p, 1.0)))[:3] for p in points]


# --- reference annotations ----------------------------------------------------------------------

def grid_points(camera, axis):
    grid = (axis.PartOfU or axis.PartOfV or axis.PartOfW)[0]
    m = _matrix(grid)
    world = [(m @ np.array((*p.Coordinates, *(0.0,) * (3 - len(p.Coordinates)), 1.0)))[:3]
             for p in axis.AxisCurve.Points[:2]]
    p1, p2 = _to_camera(camera, world)
    view, bounds = target_view(camera), _frame(camera)
    if view in ("PLAN_VIEW", "REFLECTED_PLAN_VIEW"):
        points = _clip(bounds, p1, p2)
    elif view in ("ELEVATION_VIEW", "SECTION_VIEW"):
        points = _elevate(bounds, p1, p2)
    else:
        return None
    if points:
        for p in points:
            p[2] = 0.0
    return points


def storey_points(camera, storey):
    if not _perpendicular(_matrix(camera), np.eye(4)):
        return None
    xmin, xmax, ymin, ymax = _frame(camera)[:4]
    rl = _matrix(storey)[2][3]
    y = _to_camera(camera, [(0.0, 0.0, rl)])[0][1]
    if y < ymin or y > ymax:
        return None
    return [np.array((xmax, y, 0.0)), np.array((xmin, y, 0.0))]


def section_points(camera, section):
    if not _perpendicular(_matrix(camera), _matrix(section)) or not _boxes_overlap(camera, section):
        return None
    width, height, depth = _block(section)
    m = _matrix(section)
    # The cut plane is the section box's z = 0 face; its line runs along the section's local X.
    v1, v2 = [(m @ np.array((x, -height / 2, 0.0, 1.0)))[:3] for x in (-width / 2, width / 2)]
    p1, p2 = _to_camera(camera, [v1, v2])
    view, bounds = target_view(camera), _frame(camera)
    if view in ("PLAN_VIEW", "REFLECTED_PLAN_VIEW"):
        points = _clip(bounds, p1, p2)
        if points:
            for p in points:
                p[2] = 0.0
        return points
    if view in ("ELEVATION_VIEW", "SECTION_VIEW"):
        return _elevate(bounds, p1, p2)
    return None


def _context(model, camera):
    view = target_view(camera)
    kind = "Plan" if view in ("PLAN_VIEW", "REFLECTED_PLAN_VIEW") else "Model"
    return ifcopenshell.util.representation.get_context(model, kind, "Annotation", view)


def _line_annotation(model, camera, object_type, name, points, reference):
    builder = ifcopenshell.util.shape_builder.ShapeBuilder(model)
    annotation = ifcopenshell.api.root.create_entity(model, ifc_class="IfcAnnotation", name=name)
    annotation.ObjectType = object_type
    ifcopenshell.api.geometry.edit_object_placement(model, product=annotation, matrix=annotation_matrix(camera))
    representation = builder.get_representation(_context(model, camera), [builder.polyline([tuple(map(float, p)) for p in points])])
    ifcopenshell.api.geometry.assign_representation(model, product=annotation, representation=representation)
    return _attach(model, camera, annotation, reference)


def _attach(model, camera, annotation, reference):
    ifcopenshell.api.group.assign_group(model, group=drawing_group(camera), products=[annotation])
    ifcopenshell.api.drawing.assign_product(model, relating_product=reference, related_object=annotation)
    return annotation


def sync_references(model, camera):
    """Bonsai's sync_references for a new drawing: add every reference annotation that applies."""
    group = drawing_group(camera)
    existing = {o for rel in group.IsGroupedBy for o in rel.RelatedObjects}
    assigned = {rel.RelatingProduct for o in existing if o.is_a("IfcAnnotation") for rel in o.HasAssignments
                if rel.is_a("IfcRelAssignsToProduct")}
    assigned_axes = {(rel.RelatingProduct, rel.Name) for o in existing if o.is_a("IfcAnnotation")
                     for rel in o.HasAssignments if rel.is_a("IfcRelAssignsToProduct")}
    view = target_view(camera)
    created = []
    for other in model.by_type("IfcAnnotation"):
        if other == camera or other.ObjectType != "DRAWING" or other in assigned:
            continue
        pset = ifcopenshell.util.element.get_pset(other, "EPset_Drawing") or {}
        if not pset.get("GlobalReferencing"):
            continue
        if pset.get("TargetView") == "SECTION_VIEW" and (points := section_points(camera, other)):
            created.append(_line_annotation(model, camera, "SECTION", other.Name, points, other))
        elif pset.get("TargetView") == "ELEVATION_VIEW" and _perpendicular(_matrix(camera), _matrix(other)) \
                and _boxes_overlap(camera, other):
            marker = ifcopenshell.api.root.create_entity(model, ifc_class="IfcAnnotation", name=other.Name)
            marker.ObjectType = "ELEVATION"
            ifcopenshell.api.geometry.edit_object_placement(model, product=marker, matrix=annotation_matrix(camera, _matrix(other)))
            created.append(_attach(model, camera, marker, other))
    for grid in model.by_type("IfcGrid"):
        for axis in grid.UAxes + grid.VAxes + (grid.WAxes or ()):
            if (grid, axis.AxisTag) in assigned_axes:
                continue
            if points := grid_points(camera, axis):
                created.append(_line_annotation(model, camera, "GRID", axis.AxisTag, points, axis))
    if view in ("SECTION_VIEW", "ELEVATION_VIEW"):
        for storey in model.by_type("IfcBuildingStorey"):
            if storey in assigned:
                continue
            if points := storey_points(camera, storey):
                created.append(_line_annotation(model, camera, "SECTION_LEVEL", storey.Name, points, storey))
    return created


# --- annotating by hand -------------------------------------------------------------------------
# What Bonsai writes when you draw or edit an annotation in Blender: an IfcGeometricCurveSet of
# IfcIndexedPolyCurves (2D points in a plan, "Annotation2D"; 3D otherwise, "GeometricSet"), or
# IfcTextLiteralWithExtent items for text.

def context(model, context_type, target_view):
    return ifcopenshell.util.representation.get_context(model, context_type, "Annotation", target_view)


def curve_set(model, points, line_index=False):
    """One polyline. line_index: Bonsai adds an IfcLineIndex segment list to lines it rewrote
    after an edit in Edit Mode."""
    points = [tuple(float(v) for v in p) for p in points]
    if len(points[0]) == 2:
        point_list = model.createIfcCartesianPointList2D(points)
    else:
        point_list = model.createIfcCartesianPointList3D(points)
    segments = [model.createIfcLineIndex(tuple(range(1, len(points) + 1)))] if line_index else None
    return model.createIfcGeometricCurveSet([model.createIfcIndexedPolyCurve(point_list, segments, None)])


def text_literal(model, literal, path="RIGHT", alignment="center"):
    placement = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)),
                                                model.createIfcDirection((0.0, 0.0, 1.0)),
                                                model.createIfcDirection((1.0, 0.0, 0.0)))
    return model.createIfcTextLiteralWithExtent(literal, placement, path, model.createIfcPlanarExtent(1000.0, 1000.0), alignment)


def _representation(model, representation_context, items):
    kind = "Annotation2D" if representation_context.ContextType == "Plan" else "GeometricSet"
    return model.createIfcShapeRepresentation(representation_context, "Annotation", kind, items)


def add_annotation(model, camera, object_type, matrix, representation_context, items, product=None, properties=None):
    """Draw an annotation on a drawing: Bonsai's Annotate tools."""
    annotation = ifcopenshell.api.root.create_entity(model, ifc_class="IfcAnnotation", name=object_type)
    annotation.ObjectType = object_type
    ifcopenshell.api.geometry.edit_object_placement(model, product=annotation, matrix=np.array(matrix, float))
    ifcopenshell.api.geometry.assign_representation(
        model, product=annotation, representation=_representation(model, representation_context, items))
    ifcopenshell.api.group.assign_group(model, group=drawing_group(camera), products=[annotation])
    if product is not None:
        ifcopenshell.api.drawing.assign_product(model, relating_product=product, related_object=annotation)
    if properties:
        pset = ifcopenshell.api.pset.add_pset(model, product=annotation, name="EPset_Annotation")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties=properties)
    return annotation


def replace_shape(model, annotation, representation_context, items):
    """Edit an annotation's linework (Tab into Edit Mode, move vertices, Tab out)."""
    for old in list(annotation.Representation.Representations):
        ifcopenshell.api.geometry.unassign_representation(model, product=annotation, representation=old)
        ifcopenshell.api.geometry.remove_representation(model, representation=old)
    ifcopenshell.api.geometry.assign_representation(
        model, product=annotation, representation=_representation(model, representation_context, items))


def move(model, element, location):
    m = np.array(_matrix(element), float)
    m[:3, 3] = location
    ifcopenshell.api.geometry.edit_object_placement(model, product=element, matrix=m)


def find(camera, object_type, name=None):
    for element in drawing_group(camera).IsGroupedBy[0].RelatedObjects:
        if element.is_a("IfcAnnotation") and element.ObjectType == object_type and (name is None or element.Name == name):
            return element
    raise KeyError((camera.Name, object_type, name))


def camera(model, name):
    return next(a for a in model.by_type("IfcAnnotation") if a.ObjectType == "DRAWING" and a.Name == name)


# --- sheets and schedules -----------------------------------------------------------------------
# A sheet is an IfcDocumentInformation (Scope SHEET) attached to the project, with references to
# its layout SVG, its titleblock and the built sheet, and one numbered reference per drawing or
# schedule placed on it. A schedule is a document (Scope SCHEDULE) pointing at its spreadsheet.

def _reference(model, information, location, identification="X", description=None):
    reference = ifcopenshell.api.document.add_reference(model, information=information)
    attributes = {"Identification": identification, "Location": location}
    if description:
        attributes["Description"] = description
    ifcopenshell.api.document.edit_reference(model, reference=reference, attributes=attributes)
    return reference


def add_sheet(model, identification, name, titleblock, revision=None, status=None):
    sheet = ifcopenshell.api.document.add_information(model)
    attributes = {"Identification": identification, "Name": name, "Scope": "SHEET"}
    # Revision and Status fill the title block's {{Revision}} and {{Status}} (Chapter 32).
    attributes.update({k: v for k, v in (("Revision", revision), ("Status", status)) if v})
    ifcopenshell.api.document.edit_information(model, information=sheet, attributes=attributes)
    stem = f"{identification} - {name}"
    _reference(model, sheet, f"layouts/{stem}.svg", description="LAYOUT")
    _reference(model, sheet, f"layouts/titleblocks/{titleblock}.svg", description="TITLEBLOCK")
    _reference(model, sheet, f"sheets/{stem}.svg", description="SHEET")
    return sheet


def _next_number(sheet):
    numbers = [int(r.Identification) for r in sheet.HasDocumentReferences if (r.Identification or "").isdigit()]
    return str(max(numbers, default=0) + 1)


def add_drawing_to_sheet(model, sheet, camera):
    return _reference(model, sheet, f"drawings/{camera.Name}.svg", _next_number(sheet), "DRAWING")


def write_schedule(frame, path, char=2.6, padding=4.0, wrap=None, limit=36):
    """A schedule's spreadsheet, as pandas writes it, with each column as wide as its longest value.

    Bonsai's Build Schedule takes each column's width from the spreadsheet, and pandas writes none, so
    every column comes out the same width and long values run under the next column (the first
    construction issue's A-000 and A-601). char: the width of a character in mm at the schedule's text
    size (4.13 mm text, measured on capitals), padding: the cell's margins. wrap: columns whose
    comma-separated lists are split over continuation rows of at most `limit` characters, the rest of
    those rows left blank, so no column is wider than a list of a few items."""
    import zipfile
    import pandas
    if wrap:
        rows = []
        for record in frame.to_dict("records"):
            pieces = {}
            for column in wrap:
                lines, line = [], ""
                for item in str(record[column] or "").split(", "):
                    if line and len(line) + 2 + len(item) > limit:
                        lines.append(line + ",")
                        line = item
                    else:
                        line = f"{line}, {item}" if line else item
                lines.append(line)
                pieces[column] = lines
            for i in range(max(len(v) for v in pieces.values())):
                if i == 0:
                    rows.append({**record, **{c: v[0] for c, v in pieces.items()}})
                else:
                    rows.append({c: (pieces[c][i] if c in pieces and i < len(pieces[c]) else "") for c in frame.columns})
        frame = pandas.DataFrame(rows, columns=frame.columns)
    frame.to_excel(path, index=False, engine="odf")
    widths = [padding + char * max([len(str(c))] + [len(str(v)) for v in frame[c] if v is not None and v == v])
              for c in frame.columns]
    styles = "".join(f'<style:style style:name="co{i}" style:family="table-column"><style:table-column-properties '
                     f'style:column-width="{w:.1f}mm"/></style:style>' for i, w in enumerate(widths))
    columns = "".join(f'<table:table-column table:style-name="co{i}"/>' for i in range(len(widths)))
    with zipfile.ZipFile(path) as z:
        members = {n: z.read(n) for n in z.namelist()}
    content = members["content.xml"].decode("utf-8")
    content = content.replace("<office:automatic-styles/>", f"<office:automatic-styles>{styles}</office:automatic-styles>", 1)
    i = content.index("<table:table ")
    i = content.index(">", i) + 1
    content = content[:i] + columns + content[i:]
    members["content.xml"] = content.encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"), members.pop("mimetype"), compress_type=zipfile.ZIP_STORED)
        for name, data in members.items():
            z.writestr(name, data)
    return frame


def add_schedule(model, name, location):
    schedule = ifcopenshell.api.document.add_information(model)
    ifcopenshell.api.document.edit_information(model, information=schedule, attributes={
        "Identification": "X", "Name": name, "Scope": "SCHEDULE"})
    _reference(model, schedule, location)
    return schedule


def add_schedule_to_sheet(model, sheet, schedule):
    return _reference(model, sheet, f"schedules/{schedule.Name}.svg", _next_number(sheet), "SCHEDULE")
