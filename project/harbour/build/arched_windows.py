"""The Quarter's original brick arches and their replacement steel windows.

Use the same dimensions as the Chapter 18 custom part. The elevation profile drives the
actual wall cut in s06_openings. The 1928 survey and the reuse model share the retained voids.
Licence: GPL-3.0-or-later.
"""
import json

import ifcopenshell.api.feature as feature
import ifcopenshell.api.geometry as geometry
import ifcopenshell.api.material as material
import ifcopenshell.api.pset as pset
import ifcopenshell.api.style as style
import ifcopenshell.util.element as element
from ifcopenshell.util.placement import get_local_placement
from ifcopenshell.util.shape_builder import ShapeBuilder

import definitions as D
import kit
import s06_openings as openings


def _surface(model, name, rgb, transparency=0.0):
    red, green, blue = rgb
    surface = style.add_style(model, name=name)
    style.add_surface_style(model, style=surface, ifc_class="IfcSurfaceStyleShading", attributes={
        "SurfaceColour": {"Red": red, "Green": green, "Blue": blue}, "Transparency": transparency})
    return surface


def expose_brick(model, brick):
    style.assign_material_style(model, material=brick, context=kit.context(model, "Body", "MODEL_VIEW"),
                                style=_surface(model, "Exposed brick", (0.49, 0.16, 0.075)))


def window_types(model, names, *, existing):
    """Keep survey materials separate from the replacements and Building A's triple glazing."""
    prefix = "1928" if existing else "Market hall"
    steel = material.add_material(model, name=f"{prefix} window steel", category="steel")
    glass = material.add_material(model, name=f"{prefix} window glass", category="glass")
    finishes = {
        "Framing": (steel, _surface(model, steel.Name, (0.06, 0.085, 0.11))),
        "Glazing": (glass, _surface(model, glass.Name, (0.39, 0.68, 0.76), 0.72)),
    }
    return {name: _window_type(model, name, finishes) for name in names}


def _window_type(model, name, finishes):
    kind = kit.element_type(model, name)
    kind.PredefinedType = "WINDOW"
    kind.PartitioningType = "SINGLE_PANEL"
    kind.Description += ", semicircular steel frame"
    width, height = D.TYPES_BY_NAME[name].size
    spring = height - width / 2
    frame, setback, depth = 0.065, 0.17, 0.08
    builder = ShapeBuilder(model)

    def arch(inset=0.0, elevation=False):
        points = [(inset, inset), (width - inset, inset), (width - inset, spring),
                  (width / 2, height - inset), (inset, spring)]
        if elevation:
            points = [(x, 0.0, z) for x, z in points]
        return builder.polyline(points, closed=True, arc_points=(3,))

    def sweep(profile, offset, thickness):
        return builder.extrude(profile, thickness, position=(0.0, offset, 0.0), **builder.extrude_kwargs("Y"))

    # Concentric semicircles give a constant frame section around the head.
    ring = sweep(builder.profile(arch(), inner_curves=[arch(frame)]), setback, depth)
    # A hole and a face have opposite winding. Sharing a curve can close the hole
    # in the mapped mesh even though the individual solids validate.
    pane = sweep(arch(frame), 0.21, 0.008)
    def bar(x, z, w, h):
        return sweep(builder.rectangle((w, h), (x, z)), .184, .026)

    # H4: four vertical lights. Three lower courses, then the same
    # three uprights into the fanlight. Butt the bars so glass take-off
    # subtracts each area once, even at the crossings.
    bars = []
    pitch = (width - 2 * frame) / 4
    transom = spring - .04
    rise = (transom - frame) / 3
    for z, thickness in [(frame + rise - .012, .024), (frame + 2 * rise - .012, .024), (transom, .04)]:
        bars.append(bar(frame, z, width - 2 * frame, thickness))
    for index in (1, 2, 3):
        centre = frame + pitch * index
        gauge = .036 if index == 2 else .024
        left = centre - gauge / 2
        for row in range(3):
            bottom = frame + row * rise + (.012 if row else 0.)
            top = frame + (row + 1) * rise - (.012 if row < 2 else 0.)
            bars.append(bar(left, bottom, gauge, top - bottom))
        # Terminate at the inner arc. Both top corners are on or inside the ring.
        offset = abs(centre - width / 2) + gauge / 2
        bars.append(bar(left, spring, gauge, ((width / 2 - frame)**2 - offset**2)**.5))
    parts = {"Framing": [ring, *bars], "Glazing": [pane]}
    profile_ctx, body_ctx, plan_ctx = openings._contexts(model)
    plan = builder.rectangle((width, depth), (0.0, setback))
    body = builder.get_representation(body_ctx, [*parts["Framing"], pane])
    for representation in (builder.get_representation(profile_ctx, [arch(elevation=True)]),
                           body, builder.get_representation(plan_ctx, [plan])):
        geometry.assign_representation(model, product=kind, representation=representation)

    mapping = next(r for r in kind.RepresentationMaps if r.MappedRepresentation == body)
    constituents = model.createIfcMaterialConstituentSet()
    for label, items in parts.items():
        mat, finish = finishes[label]
        aspect = geometry.add_shape_aspect(model, name=label, items=items, representation=body,
                                           part_of_product=mapping)
        aspect.ProductDefinitional = False
        material.add_constituent(model, constituent_set=constituents, name=label, material=mat)
        for item in items:
            style.assign_item_style(model, item=item, style=finish)
    material.assign_material(model, products=[kind], type="IfcMaterialConstituentSet", material=constituents)
    parameters = dict(width=width, height=height, radius=width / 2, spring=round(spring, 6),
                      frame=frame, setback=setback, lights=4, courses=3)
    pset.edit_pset(model, pset=pset.add_pset(model, product=kind, name="KMU_CustomPart"),
                   properties={"Generator": "arched_windows.py", "Parameters": json.dumps(parameters, sort_keys=True)})
    openings._common(model, kind, "Pset_WindowCommon", True)
    return kind


def replace_windows(model, types, west):
    """Keep the demolition records in place. Give each surviving arch just one active filling."""
    replacements = []
    for old in model.by_type("IfcWindow"):
        if not (old.Name or "").startswith("Warehouse window "):
            continue
        old_type = element.get_type(old)
        if not element.get_pset(old_type, "KMU_CustomPart"):
            raise ValueError("Rebuild the arched ARC-08 survey before replacing the windows")
        opening = old.FillsVoids[0].RelatingOpeningElement
        host = opening.VoidsElements[0].RelatingBuildingElement
        matrix = get_local_placement(old.ObjectPlacement)
        container = element.get_container(old)
        feature.remove_filling(model, element=old)
        geometry.edit_object_placement(model, product=old, matrix=matrix)
        if host == west:
            # The portal shares the old centre. Rebuild the masonry above the
            # lower door head rather than retaining two overlapping cuts.
            feature.remove_feature(model, feature=opening)
            continue
        kind = types[old_type.Name.replace("W-EX-", "W-ST-")]
        new = openings._filling(model, container, kind, old.Name.replace("Warehouse", "Market hall"))
        new.ObjectPlacement = model.createIfcLocalPlacement(opening.ObjectPlacement, openings._axis(model, (0., 0., 0.)))
        feature.add_filling(model, opening=opening, element=new)
        replacements.append(new)
    return replacements
