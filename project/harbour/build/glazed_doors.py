"""Two glazed leaves in an aluminium frame, for the bridge and the balconies (Chapter 18).

A window's frame and glass for the body, a door's swing for the plan, and one elevation for the
cut through the wall. Bonsai's door tool draws solid leaves, so the type carries its own shape.
Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.geometry as geometry
import ifcopenshell.api.material as material
import ifcopenshell.api.style as style

import arched_windows
import definitions as D
import kit
import s06_openings as openings

SETBACK = D.WINDOW_SETBACK


def pair_type(model, name, glass, frames, colour, *, external):
    kind = kit.element_type(model, name)
    width, height = D.TYPES_BY_NAME[kind.Name].size
    kind.PredefinedType, kind.OperationType = "DOOR", "DOUBLE_DOOR_SINGLE_SWING"
    profile, body, plan = openings._contexts(model)
    lining = dict(LiningDepth=.07, LiningThickness=.06, LiningOffset=SETBACK)
    panel = dict(FrameDepth=.06, FrameThickness=.08)
    for ctx in (profile, plan):
        rep = geometry.add_door_representation(
            model, context=ctx, overall_width=width, overall_height=height, operation_type=kind.OperationType,
            lining_properties=lining.copy(), panel_properties={"PanelDepth": .06, "PanelWidth": 1.})
        geometry.assign_representation(model, product=kind, representation=rep)

    holder = model.createIfcProductDefinitionShape()
    rep = geometry.add_window_representation(
        model, context=body, overall_width=width, overall_height=height, partition_type="DOUBLE_PANEL_VERTICAL",
        lining_properties=dict(lining, FirstMullionOffset=width / 2),
        panel_properties=[panel.copy(), panel.copy()], part_of_product=holder)
    geometry.assign_representation(model, product=kind, representation=rep)
    # The 3D body must precede the plan Body in the mapped occurrences.
    kind.RepresentationMaps = sorted(kind.RepresentationMaps,
                                     key=lambda m: m.MappedRepresentation.ContextOfItems == plan)
    mapping = next(m for m in kind.RepresentationMaps if m.MappedRepresentation == rep)
    materials = {m.Name: m for m in model.by_type("IfcMaterial")}
    finishes = {"Glass": arched_windows._surface(model, glass, (.39, .68, .76), .72),
                "Aluminium": arched_windows._surface(model, frames, colour)}
    parts = model.createIfcMaterialConstituentSet()
    panes = 0.
    for aspect in list(holder.HasShapeAspects):
        aspect.PartOfProductDefinitionShape = mapping
        aspect.ProductDefinitional = False
        name = "Glass" if aspect.Name == "Glazing" else "Aluminium"
        material.add_constituent(model, constituent_set=parts, name=aspect.Name, material=materials[name])
        for item in aspect.ShapeRepresentations[0].Items:
            style.assign_item_style(model, item=item, style=finishes[name])
            if name == "Glass":
                panes += _outline_area(item)
    model.remove(holder)
    material.assign_material(model, products=[kind], type="IfcMaterialConstituentSet", material=parts)
    # An outside pair lights the room behind it, so it says how much of it is glass.
    openings._common(model, kind, "Pset_DoorCommon", external,
                     round(panes / (width * height), 3) if external else None)
    openings._bbim(model, kind, "KMU_CustomPart", dict(width=width, height=height, leaves=2,
                                                        operation=kind.OperationType, lining=lining, panel=panel))
    return kind


def balcony_type(model):
    return pair_type(model, D.BALCONY_DOOR, "Balcony door glass", "Balcony door frames", (.60, .62, .64), external=True)


def _outline_area(pane):
    """A pane's area in elevation, from its extruded outline."""
    points = pane.SweptArea.OuterCurve.Points.CoordList
    return abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(points, points[1:] + points[:1]))) / 2
