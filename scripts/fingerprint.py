import pathlib
"""Describe what an IFC model contains, independently of how it was made.

Two models built different ways (by hand in Bonsai, or by a build script) get
the same fingerprint if they contain the same things: the same spatial
structure, grids, georeferencing, types, elements, materials (with their styles and
property sets), classifications, properties, groups,
drawings and their annotations, documents (drawings, sheets, schedules), cost
schedules, work schedules (tasks, times, sequences, outputs, calendars),
structural analysis models (members, connections, supports, loads), distribution
systems and ports, people and organisations, and
geometry. Entity numbers, GlobalIds, owner history and Bonsai's own BBIM_*
property sets are ignored.

Usage:
    python scripts/fingerprint.py model.ifc               # print the fingerprint
    python scripts/fingerprint.py old.ifc new.ifc         # print the differences

Licence: GPL-3.0-or-later.
"""
import json
import sys
from decimal import Decimal

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as E
import ifcopenshell.util.placement as P
import ifcopenshell.util.shape

ROUND = 3


def r(value):
    if isinstance(value, float):
        return round(value, ROUND) + 0.0
    if isinstance(value, (list, tuple)):
        return [r(v) for v in value]
    if isinstance(value, dict):
        return {k: r(v) for k, v in value.items()}
    return value


def psets(element):
    result = {}
    for name, props in E.get_psets(element, should_inherit=False).items():
        if name.startswith("BBIM_"):
            continue
        values = {k: v for k, v in props.items() if k != "id"}
        # Quantities to six significant figures: Bonsai measures Blender's single-precision
        # mesh, IfcOpenShell the exact geometry, so a 114-tonne slab can differ by grams.
        result[name] = {k: _significant(v) for k, v in values.items()} if name.startswith("Qto_") else r(values)
    return result


def _significant(value, digits=6):
    if isinstance(value, float) and value:
        return float(f"{value:.{digits}g}")
    return value


def _system(reference):
    while reference is not None and reference.is_a("IfcClassificationReference"):
        reference = reference.ReferencedSource
    return reference.Name if reference is not None else None


def material_details(material):
    """A material's property sets and its surface styles (name and colour), per context."""
    styles = []
    for definition in material.HasRepresentation or []:
        for representation in definition.Representations:
            context = representation.ContextOfItems
            for item in representation.Items:
                for style in item.Styles:
                    if not style.is_a("IfcSurfaceStyle"):
                        continue
                    for part in style.Styles:
                        colour = getattr(part, "SurfaceColour", None)
                        styles.append([context.ContextIdentifier, context.TargetView, style.Name, part.is_a(),
                                       r([colour.Red, colour.Green, colour.Blue]) if colour else None,
                                       r(getattr(part, "Transparency", None))])
    psets = {name: r({k: v for k, v in props.items() if k != "id"})
             for name, props in E.get_psets(material).items() if not name.startswith("BBIM_")}
    return {"psets": psets, "styles": sorted(styles, key=str)}


def material(element):
    mat = E.get_material(element, should_skip_usage=True)
    if mat is None:
        return None
    if mat.is_a("IfcMaterial"):
        return mat.Name
    if mat.is_a("IfcMaterialLayerSet"):
        return {"layers": [[l.Material.Name if l.Material else None, r(l.LayerThickness)] for l in mat.MaterialLayers], "name": mat.LayerSetName}
    if mat.is_a("IfcMaterialProfileSet"):
        return {"profiles": [[p.Material.Name if p.Material else None, p.Profile.ProfileName if p.Profile else None] for p in mat.MaterialProfiles], "name": mat.Name}
    if mat.is_a("IfcMaterialConstituentSet"):
        return {"constituents": sorted([c.Name, c.Material.Name if c.Material else None] for c in mat.MaterialConstituents or [])}
    return mat.is_a()


def round_volume(value):
    # The same solid can mesh in a different triangle order after extraction.
    # Remove summation noise at 1 mm³, then round decimal ties to even at
    # the usual 0.001 m³. Keep the fingerprint's precision and exact comparison.
    return float(round(Decimal(f"{value:.9f}"), ROUND))


def geometry(element, settings):
    if not getattr(element, "Representation", None):
        return None
    try:
        shape = ifcopenshell.geom.create_shape(settings, element)
    except Exception as error:
        # Closed polyline sweeps may not mesh; compare their defining geometry without IFC IDs.
        reps = element.Representation.Representations
        if len(reps) == 1 and len(reps[0].Items) == 1:
            solid = reps[0].Items[0]
            if solid.is_a() == "IfcSweptDiskSolid" and solid.Directrix.is_a("IfcPolyline"):
                return {"unmeshed_swept_disk": {
                    "representation": [reps[0].RepresentationIdentifier, reps[0].RepresentationType],
                    "points": r([list(p.Coordinates) for p in solid.Directrix.Points]),
                    "radius": r(solid.Radius), "inner_radius": r(solid.InnerRadius),
                    "start": r(solid.StartParam), "end": r(solid.EndParam),
                    "placement": r(P.get_local_placement(element.ObjectPlacement).tolist()),
                }}
        return f"error: {error}"
    g = shape.geometry
    lo, hi = ifcopenshell.util.shape.get_bbox(ifcopenshell.util.shape.get_vertices(g))
    return {"volume": round_volume(ifcopenshell.util.shape.get_volume(g)), "bbox": r([list(lo), list(hi)])}


def _items(representation):
    """A plain summary of a representation's items: curve points, text, solids."""
    out = []
    for item in representation.Items:
        if item.is_a("IfcGeometricCurveSet"):
            out.append(["CurveSet", [_items_of(e) for e in item.Elements]])
        else:
            out.append(_items_of(item))
    return out


def _items_of(item):
    if item.is_a("IfcIndexedPolyCurve"):
        return ["Poly", r([list(c) for c in item.Points.CoordList]),
                [[s.is_a(), list(s.wrappedValue)] for s in item.Segments] if item.Segments else None]
    if item.is_a("IfcPolyline"):
        return ["Polyline", r([list(p.Coordinates) for p in item.Points])]
    if item.is_a("IfcTextLiteralWithExtent"):
        pl = item.Placement
        return ["Text", item.Literal, item.Path, item.BoxAlignment,
                r(list(pl.Location.Coordinates)), r([item.Extent.SizeInX, item.Extent.SizeInY])]
    if item.is_a("IfcCsgSolid") and item.TreeRootExpression.is_a("IfcBlock"):
        b = item.TreeRootExpression
        return ["Block", r([b.XLength, b.YLength, b.ZLength]), r(list(b.Position.Location.Coordinates))]
    return [item.is_a()]


def annotation(a):
    groups = sorted(rel.RelatingGroup.Name for rel in a.HasAssignments if rel.is_a("IfcRelAssignsToGroup"))
    products = sorted(f"{rel.RelatingProduct.is_a()}/{getattr(rel.RelatingProduct, 'Name', None)}" + (f":{rel.Name}" if rel.Name else "")
                      for rel in a.HasAssignments if rel.is_a("IfcRelAssignsToProduct"))
    m = P.get_local_placement(a.ObjectPlacement) if a.ObjectPlacement else None
    reps = []
    if a.Representation:
        for rep in a.Representation.Representations:
            c = rep.ContextOfItems
            reps.append([c.ContextType if c.is_a("IfcGeometricRepresentationContext") else c.ParentContext.ContextType,
                         getattr(c, "ContextIdentifier", None), getattr(c, "TargetView", None),
                         rep.RepresentationIdentifier, rep.RepresentationType, _items(rep)])
    return {"ObjectType": a.ObjectType, "Name": a.Name, "PredefinedType": getattr(a, "PredefinedType", None),
            "groups": groups, "products": products, "psets": psets(a),
            "placement": r(m[:3, :].tolist()) if m is not None else None,
            "representations": sorted(reps, key=str)}


def _resolve_ids(model, text):
    """Bonsai names entities by number in some descriptions ("Cost Schedule ID: 7942")."""
    import re
    if not text:
        return text
    return re.sub(r"ID: (\d+)", lambda m: f"ID: {model.by_id(int(m.group(1))).Name}", text)


def documents(model):
    docs = []
    for d in model.by_type("IfcDocumentInformation"):
        refs = sorted([x.Identification, x.Name, x.Location, _resolve_ids(model, x.Description),
                       sorted(f"{o.is_a()}/{o.Name}" for rel in x.DocumentRefForObjects for o in rel.RelatedObjects)]
                      for x in d.HasDocumentReferences or [])
        docs.append({"Identification": d.Identification, "Name": d.Name, "Scope": d.Scope, "Purpose": d.Purpose,
                     "Revision": d.Revision, "Status": d.Status, "Description": _resolve_ids(model, d.Description),
                     "IntendedUse": d.IntendedUse, "Confidentiality": d.Confidentiality,
                     "Location": getattr(d, "Location", None), "references": refs,
                     "objects": sorted(f"{o.is_a()}/{o.Name}" for rel in d.DocumentInfoForObjects for o in rel.RelatedObjects),
                     "children": sorted(c.Name for rel in d.IsPointer for c in rel.RelatedDocuments)})
    return sorted(docs, key=lambda i: json.dumps(i, sort_keys=True, default=str))


def _item_styles(element_type):
    """Which surface styles a type's shapes carry, item by item (render materials, Chapter 42)."""
    out = []
    for m in getattr(element_type, "RepresentationMaps", None) or []:
        rep = m.MappedRepresentation
        styles = [sorted(st.Name for si in item.StyledByItem for st in si.Styles if st.is_a("IfcSurfaceStyle"))
                  for item in rep.Items]
        if any(styles):
            out.append([rep.ContextOfItems.ContextIdentifier, rep.RepresentationType, styles])
    return sorted(out, key=str)


def _unit(u):
    if u.is_a("IfcMonetaryUnit"):
        return f"MONETARY:{u.Currency}"
    if u.is_a("IfcDerivedUnit"):
        parts = sorted(f"{getattr(e.Unit, 'Prefix', None) or ''}{getattr(e.Unit, 'Name', '')}^{e.Exponent}" for e in u.Elements)
        return f"{u.UnitType}:{' '.join(parts)}"
    return f"{u.UnitType}:{getattr(u, 'Prefix', None) or ''}{getattr(u, 'Name', '')}"


def _quantity_owners(model):
    """Each physical quantity's owner: the element and quantity set it belongs to."""
    owners = {}
    for qto in model.by_type("IfcElementQuantity"):
        for rel in qto.DefinesOccurrence or []:
            for element in rel.RelatedObjects:
                for quantity in qto.Quantities:
                    owners[quantity.id()] = _describe(element) + f" {qto.Name}"
    return owners


def _describe(element):
    m = P.get_local_placement(element.ObjectPlacement) if getattr(element, "ObjectPlacement", None) else None
    origin = r([float(v) for v in m[:3, 3]]) if m is not None else None
    return f"{element.is_a()}/{element.Name}@{origin}"


def _cost_value(v):
    applied = v.AppliedValue.wrappedValue if v.AppliedValue is not None and hasattr(v.AppliedValue, "wrappedValue") else (
        v.AppliedValue.is_a() if v.AppliedValue is not None else None)
    return [v.Name, r(applied), v.Category, v.ArithmeticOperator, [_cost_value(c) for c in v.Components or []]]


def _cost_item(item, owners):
    quantities = []
    for q in item.CostQuantities or []:
        value = q[3]
        quantities.append([q.is_a(), q.Name, float(f"{value:.6g}") if isinstance(value, float) else value,
                           owners.get(q.id(), "own")])
    children = [c for rel in item.IsNestedBy for c in rel.RelatedObjects]
    return {"Identification": item.Identification, "Name": item.Name, "PredefinedType": getattr(item, "PredefinedType", None),
            "values": [_cost_value(v) for v in item.CostValues or []],
            "quantities": sorted(quantities, key=str),
            "controls": sorted(_describe(o) for rel in item.Controls for o in rel.RelatedObjects),
            "children": [_cost_item(c, owners) for c in children]}


def costs(model):
    owners = _quantity_owners(model)
    schedules = []
    for schedule in model.by_type("IfcCostSchedule"):
        roots = [o for rel in schedule.Controls for o in rel.RelatedObjects if o.is_a("IfcCostItem")]
        schedules.append({"Name": schedule.Name, "PredefinedType": schedule.PredefinedType, "Status": schedule.Status,
                          "items": [_cost_item(i, owners) for i in roots]})
    return sorted(schedules, key=lambda i: json.dumps(i, sort_keys=True, default=str))


TASK_TIME = ("DurationType", "ScheduleDuration", "ScheduleStart", "ScheduleFinish", "EarlyStart", "EarlyFinish",
             "LateStart", "LateFinish", "FreeFloat", "TotalFloat", "IsCritical", "StatusTime", "ActualDuration",
             "ActualStart", "ActualFinish", "RemainingTime", "Completion")


def _task(task):
    time = {k: getattr(task.TaskTime, k) for k in TASK_TIME if getattr(task.TaskTime, k, None) is not None} if task.TaskTime else None
    assigned = lambda cls: sorted(_describe(rel.RelatingProduct) for rel in task.HasAssignments
                                  if rel.is_a("IfcRelAssignsToProduct"))
    children = [c for rel in task.IsNestedBy for c in rel.RelatedObjects]
    return {"Identification": task.Identification, "Name": task.Name, "PredefinedType": task.PredefinedType,
            "IsMilestone": task.IsMilestone, "time": time, "psets": psets(task),
            "outputs": assigned("output"),
            "inputs": sorted(_describe(o) for rel in task.OperatesOn for o in rel.RelatedObjects),
            "controls": sorted(f"{rel.RelatingControl.is_a()}/{rel.RelatingControl.Name}" for rel in task.HasAssignments
                               if rel.is_a("IfcRelAssignsToControl")),
            "predecessors": sorted([rel.RelatingProcess.Identification, rel.SequenceType,
                                    str(rel.TimeLag.LagValue.wrappedValue) if rel.TimeLag else None]
                                   for rel in task.IsSuccessorFrom),
            "children": [_task(c) for c in children]}


def _recurrence(pattern):
    if pattern is None:
        return None
    return [pattern.RecurrenceType, pattern.DayComponent, pattern.WeekdayComponent, pattern.MonthComponent,
            pattern.Position, pattern.Interval, pattern.Occurrences,
            [[t.StartTime, t.EndTime] for t in pattern.TimePeriods or []]]


def work_schedules(model):
    schedules = []
    for schedule in model.by_type("IfcWorkSchedule"):
        roots = [o for rel in schedule.Controls for o in rel.RelatedObjects if o.is_a("IfcTask")]
        schedules.append({"Name": schedule.Name, "PredefinedType": schedule.PredefinedType,
                          "StartTime": schedule.StartTime, "FinishTime": schedule.FinishTime,
                          "tasks": [_task(t) for t in roots]})
    calendars = [{"Name": c.Name, "PredefinedType": c.PredefinedType,
                  "working": [[w.Name, _recurrence(w.RecurrencePattern), w.Start, w.Finish] for w in c.WorkingTimes or []],
                  "exceptions": [[w.Name, _recurrence(w.RecurrencePattern), w.Start, w.Finish] for w in c.ExceptionTimes or []]}
                 for c in model.by_type("IfcWorkCalendar")]
    key = lambda i: json.dumps(i, sort_keys=True, default=str)
    return {"schedules": sorted(schedules, key=key), "calendars": sorted(calendars, key=key)}


def _topology(item):
    """A structural item's topology (edge or vertex) in world coordinates."""
    if not item.Representation:
        return None
    m = P.get_local_placement(item.ObjectPlacement)
    world = lambda p: r([float(v) for v in (m @ [*p.Coordinates, 1.0])[:3]])
    out = []
    for rep in item.Representation.Representations:
        for t in rep.Items:
            if t.is_a("IfcEdge"):
                out.append([rep.RepresentationIdentifier, rep.RepresentationType, "Edge",
                            world(t.EdgeStart.VertexGeometry), world(t.EdgeEnd.VertexGeometry)])
            elif t.is_a("IfcVertexPoint"):
                out.append([rep.RepresentationIdentifier, rep.RepresentationType, "Vertex", world(t.VertexGeometry)])
            else:
                out.append([rep.RepresentationIdentifier, rep.RepresentationType, t.is_a()])
    return out


def _condition(c):
    if c is None:
        return None
    values = [getattr(c, a, None) for a in ("TranslationalStiffnessX", "TranslationalStiffnessY", "TranslationalStiffnessZ",
                                            "RotationalStiffnessX", "RotationalStiffnessY", "RotationalStiffnessZ")]
    return [c.is_a(), c.Name, [getattr(v, "wrappedValue", v) for v in values]]


def _load(load):
    return [load.is_a(), load.Name] + [r(getattr(v, "wrappedValue", v)) for v in list(load)[1:]]


def structural(model):
    items = []
    for item in model.by_type("IfcStructuralItem"):
        entry = {"class": item.is_a(), "Name": item.Name, "PredefinedType": getattr(item, "PredefinedType", None),
                 "Axis": r(list(item.Axis.DirectionRatios)) if getattr(item, "Axis", None) else None,
                 "topology": _topology(item),
                 "physical": sorted(_describe(o) for rel in item.ReferencedBy for o in rel.RelatedObjects),
                 "groups": sorted(rel.RelatingGroup.Name for rel in item.HasAssignments if rel.is_a("IfcRelAssignsToGroup"))}
        if item.is_a("IfcStructuralMember"):
            entry["connections"] = sorted(rel.RelatedStructuralConnection.Name for rel in item.ConnectedBy)
        if item.is_a("IfcStructuralConnection"):
            entry["condition"] = _condition(item.AppliedCondition)
            entry["members"] = sorted(rel.RelatingStructuralMember.Name for rel in item.ConnectsStructuralMembers)
        entry["activities"] = sorted(
            [rel.RelatedStructuralActivity.is_a(), rel.RelatedStructuralActivity.Name,
             _load(rel.RelatedStructuralActivity.AppliedLoad), rel.RelatedStructuralActivity.GlobalOrLocal,
             sorted(g.RelatingGroup.Name for g in rel.RelatedStructuralActivity.HasAssignments if g.is_a("IfcRelAssignsToGroup"))]
            for rel in item.AssignedStructuralActivity)
        items.append(entry)
    models = [{"Name": m.Name, "Description": m.Description, "PredefinedType": m.PredefinedType,
               "loaded_by": sorted(g.Name for g in m.LoadedBy or []),
               "members": sorted(f"{o.is_a()}/{o.Name}" for rel in m.IsGroupedBy for o in rel.RelatedObjects)}
              for m in model.by_type("IfcStructuralAnalysisModel")]
    groups = [{"class": g.is_a(), "Name": g.Name, "PredefinedType": g.PredefinedType, "ActionType": g.ActionType,
               "ActionSource": g.ActionSource, "Coefficient": getattr(g, "Coefficient", None),
               "members": sorted(f"{o.is_a()}/{o.Name}" for rel in g.IsGroupedBy for o in rel.RelatedObjects)}
              for g in model.by_type("IfcStructuralLoadGroup")]
    key = lambda i: json.dumps(i, sort_keys=True, default=str)
    return {"items": sorted(items, key=key), "models": sorted(models, key=key), "load_groups": sorted(groups, key=key)}


def _port_owner(port):
    for rel in port.Nests:
        owner = rel.RelatingObject
        return f"{owner.is_a()}/{owner.Name}" if owner.is_a("IfcTypeObject") else _describe(owner)
    return "unowned"


def _port(port):
    m = P.get_local_placement(port.ObjectPlacement) if port.ObjectPlacement else None
    connections = sorted(f"{_port_owner(other)}@{r([float(v) for v in P.get_local_placement(other.ObjectPlacement)[:3, 3]])}"
                         for rel in list(port.ConnectedTo) + list(port.ConnectedFrom)
                         for other in (rel.RelatedPort if rel.RelatingPort == port else rel.RelatingPort,))
    return {"owner": _port_owner(port), "FlowDirection": port.FlowDirection, "PredefinedType": port.PredefinedType,
            "SystemType": port.SystemType, "location": r([float(v) for v in m[:3, 3]]) if m is not None else None,
            "z": r([float(v) for v in m[:3, 2]]) if m is not None else None, "connections": connections}


def services(model):
    systems = [{"class": s.is_a(), "Name": s.Name, "PredefinedType": getattr(s, "PredefinedType", None),
                "members": sorted(_describe(o) for rel in s.IsGroupedBy for o in rel.RelatedObjects),
                "buildings": sorted(b.Name for rel in s.ServicesBuildings for b in rel.RelatedBuildings)}
               for s in model.by_type("IfcSystem") if not s.is_a("IfcZone") and not s.is_a("IfcStructuralAnalysisModel")]
    key = lambda i: json.dumps(i, sort_keys=True, default=str)
    return {"systems": sorted(systems, key=key), "ports": sorted((_port(p) for p in model.by_type("IfcDistributionPort")), key=key)}


def _address(a):
    if a.is_a("IfcTelecomAddress"):
        return [a.is_a(), a.Purpose, a.UserDefinedPurpose, a.TelephoneNumbers, a.ElectronicMailAddresses, a.WWWHomePageURL]
    return [a.is_a(), a.Purpose, a.UserDefinedPurpose]


def actors(model):
    """People, organisations, their pairings and applications (owner history itself is ignored)."""
    key = lambda i: json.dumps(i, sort_keys=True, default=str)
    people = [[p.Identification, p.FamilyName, p.GivenName, sorted((_address(a) for a in p.Addresses or []), key=str),
               sorted(f"{r.Role}/{r.UserDefinedRole}" for r in p.Roles or [])] for p in model.by_type("IfcPerson")]
    organisations = [[o.Identification, o.Name, o.Description, sorted((_address(a) for a in o.Addresses or []), key=str),
                      sorted(f"{r.Role}/{r.UserDefinedRole}" for r in o.Roles or [])] for o in model.by_type("IfcOrganization")]
    pairs = [[p.ThePerson.Identification, p.TheOrganization.Identification] for p in model.by_type("IfcPersonAndOrganization")]
    applications = [[a.ApplicationDeveloper.Name, a.Version, a.ApplicationFullName, a.ApplicationIdentifier]
                    for a in model.by_type("IfcApplication")]
    return {"people": sorted(people, key=key), "organisations": sorted(organisations, key=key),
            "pairs": sorted(pairs, key=key), "applications": sorted(applications, key=key)}


_LIBRARY_GUIDS = None


def _library_guids():
    global _LIBRARY_GUIDS
    if _LIBRARY_GUIDS is None:
        folder = pathlib.Path(__file__).resolve().parent.parent / "project" / "build" / "libraries"
        _LIBRARY_GUIDS = {e.GlobalId for path in sorted(folder.glob("*.ifc"))
                          for e in ifcopenshell.open(str(path)).by_type("IfcRoot")}
    return _LIBRARY_GUIDS


def fingerprint(path, with_geometry=True):
    model = ifcopenshell.open(path)
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    fp = {"schema": model.schema}

    project = model.by_type("IfcProject")[0]
    fp["project"] = {"Name": project.Name, "LongName": project.LongName, "Phase": project.Phase}
    fp["units"] = sorted(_unit(u) for u in project.UnitsInContext.Units)
    fp["contexts"] = sorted(f"{c.ContextType}/{getattr(c, 'ContextIdentifier', None)}/{getattr(c, 'TargetView', None)}" for c in model.by_type("IfcGeometricRepresentationContext"))

    spatial = {}
    for s in model.by_type("IfcSpatialStructureElement"):
        if s.is_a("IfcSpace"):
            continue
        parent = E.get_aggregate(s)
        spatial[f"{s.is_a()}/{s.Name}"] = {
            "LongName": s.LongName,
            "parent": parent.Name if parent else None,
            "Elevation": r(getattr(s, "Elevation", None)),
            "z": r(float(P.get_local_placement(s.ObjectPlacement)[2][3])) if s.ObjectPlacement else None,
            "psets": psets(s),
        }
    fp["spatial"] = spatial

    # Assets appended from a library keep its GlobalIds (Bonsai relies on that to show them as appended).
    fp["library_assets"] = sorted(f"{e.is_a()}/{getattr(e, 'Name', None)}" for e in model.by_type("IfcRoot")
                                  if e.GlobalId in _library_guids())
    fp["georeference"] = [
        {"crs": c.TargetCRS.Name, "Description": c.TargetCRS.Description, "GeodeticDatum": c.TargetCRS.GeodeticDatum,
         "MapProjection": getattr(c.TargetCRS, "MapProjection", None), "MapZone": getattr(c.TargetCRS, "MapZone", None),
         "MapUnit": _unit(c.TargetCRS.MapUnit) if getattr(c.TargetCRS, "MapUnit", None) else None,
         "E": r(c.Eastings), "N": r(c.Northings), "H": r(c.OrthogonalHeight),
         "xaxis": r([c.XAxisAbscissa, c.XAxisOrdinate]), "scale": r(c.Scale)}
        for c in model.by_type("IfcMapConversion")
    ]

    grids = {}
    for grid in model.by_type("IfcGrid"):
        axes = {}
        for kind in ("UAxes", "VAxes", "WAxes"):
            for axis in getattr(grid, kind) or []:
                pts = [list(p.Coordinates) for p in axis.AxisCurve.Points] if axis.AxisCurve.is_a("IfcPolyline") else axis.AxisCurve.is_a()
                axes[f"{kind}/{axis.AxisTag}"] = r(pts)
        container = E.get_container(grid)
        grids[grid.Name or "grid"] = {"container": container.Name if container else None, "axes": axes}
    fp["grids"] = grids

    fp["libraries"] = sorted(
        [lib.Name, sorted(f"{d.is_a()}/{d.Name}" for rel in lib.Declares for d in rel.RelatedDefinitions)]
        for lib in model.by_type("IfcProjectLibrary")
    )

    types = {}
    for t in model.by_type("IfcTypeObject"):
        types[f"{t.is_a()}/{t.Name}"] = {"PredefinedType": getattr(t, "PredefinedType", None), "material": material(t), "psets": psets(t),
                                         "occurrences": len(E.get_types(t)), "item_styles": _item_styles(t)}
    fp["types"] = types

    fp["relationships"] = {
        cls: len(model.by_type(cls))
        for cls in ("IfcRelConnectsPathElements", "IfcRelVoidsElement", "IfcRelFillsElement", "IfcRelAssignsToGroup",
                    "IfcRelAssociatesClassification", "IfcRelSpaceBoundary", "IfcRelNests")
    }
    fp["materials"] = sorted([m.Name, m.Description, m.Category] for m in model.by_type("IfcMaterial"))
    fp["classification_systems"] = sorted(
        [c.Name, c.Source, c.Edition, c.Location] for c in model.by_type("IfcClassification"))
    fp["classifications"] = sorted(
        [o.is_a(), o.Name, _system(rel.RelatingClassification), getattr(rel.RelatingClassification, "Identification", None),
         rel.RelatingClassification.Name, rel.RelatingClassification.Location]
        for rel in model.by_type("IfcRelAssociatesClassification") for o in rel.RelatedObjects
        if rel.RelatingClassification.is_a("IfcClassificationReference"))
    fp["material_details"] = {m.Name: material_details(m) for m in model.by_type("IfcMaterial")
                              if material_details(m) != {"psets": {}, "styles": []}}

    fp["groups"] = sorted(
        [g.is_a(), g.Name, g.ObjectType, psets(g),
         sorted(f"{o.is_a()}/{getattr(o, 'ObjectType', None)}/{o.Name}" for rel in g.IsGroupedBy for o in rel.RelatedObjects)]
        for g in model.by_type("IfcGroup") if not g.is_a("IfcSystem") or g.is_a("IfcZone"))
    fp["annotations"] = sorted((annotation(a) for a in model.by_type("IfcAnnotation")),
                               key=lambda i: json.dumps(i, sort_keys=True, default=str))
    fp["documents"] = documents(model)
    fp["costs"] = costs(model)
    fp["work_schedules"] = work_schedules(model)
    fp["structural"] = structural(model)
    fp["services"] = services(model)
    fp["actors"] = actors(model)

    elements = []
    for el in model.by_type("IfcElement"):
        if el.is_a("IfcOpeningElement") or el.is_a("IfcFeatureElement"):
            continue
        t = E.get_type(el)
        c = E.get_container(el)
        m = P.get_local_placement(el.ObjectPlacement) if el.ObjectPlacement else None
        item = {
            "class": el.is_a(), "Name": el.Name, "PredefinedType": getattr(el, "PredefinedType", None),
            "type": t.Name if t else None, "container": c.Name if c else None,
            "origin": r([float(v) for v in m[:3, 3]]) if m is not None else None,
            "material": material(el), "psets": psets(el),
            "openings": len(getattr(el, "HasOpenings", []) or []),
            "aspects": sorted([a.Name, [[r.ContextOfItems.ContextIdentifier, len(r.Items)] for r in a.ShapeRepresentations]]
                              for a in (el.Representation.HasShapeAspects if el.Representation else [])),
        }
        if with_geometry:
            item["geometry"] = geometry(el, settings)
        elements.append(item)
    fp["elements"] = sorted(elements, key=lambda i: json.dumps(i, sort_keys=True, default=str))
    return fp


def diff(a, b, path=""):
    """Yield readable differences between two fingerprints."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                yield f"+ {path}/{k}: {json.dumps(b[k], default=str)[:200]}"
            elif k not in b:
                yield f"- {path}/{k}: {json.dumps(a[k], default=str)[:200]}"
            else:
                yield from diff(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and path.endswith(("elements", "annotations", "documents", "groups", "costs", "items", "models", "load_groups", "systems", "ports", "people", "organisations", "pairs", "applications")):
        sa = {json.dumps(x, sort_keys=True, default=str) for x in a}
        sb = {json.dumps(x, sort_keys=True, default=str) for x in b}
        for x in sorted(sa - sb):
            yield f"- {path}: {x[:300]}"
        for x in sorted(sb - sa):
            yield f"+ {path}: {x[:300]}"
    elif a != b:
        yield f"~ {path}: {json.dumps(a, default=str)[:150]} -> {json.dumps(b, default=str)[:150]}"


def main():
    if len(sys.argv) == 2:
        print(json.dumps(fingerprint(sys.argv[1]), indent=1, default=str))
    else:
        differences = list(diff(fingerprint(sys.argv[1]), fingerprint(sys.argv[2])))
        print("\n".join(differences) or "identical")
        sys.exit(1 if differences else 0)


if __name__ == "__main__":
    main()
