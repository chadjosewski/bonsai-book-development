"""Chapter 42: visualisation in Cycles. Glass and Aluminium materials; each window type's shape
regenerated with lining, framing and glazing materials (Bonsai's window edit: new shapes, the
material constituents matched to the shape aspects, which styles each part); render styles for
Glass and Aluminium; and external styles that point Render, Concrete and Glass at Cycles
materials in render/kmu-materials.blend.

One difference from v1 that the fingerprint ignores: in v1, Bonsai's window edit stamped owner
histories on the eight windows and their openings; here the two edited types carry them."""
import json
import sys
import pathlib

import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.style
import ifcopenshell.util.element as E
import ifcopenshell.util.representation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import as_owner, body_context  # noqa: E402

CHECKPOINT = "42-render"

STAMP = 1796424000
# material: (category, colour, transparency, roughness)
MATERIALS = {"Glass": ("glass", (0.55, 0.70, 0.75), 0.8, 0.05), "Aluminium": ("aluminium", (0.35, 0.36, 0.38), 0.0, 0.35)}
EDITED = ("W01-01", "W02-01")       # the windows the chapter edits, one per type
EXTERNAL = {"Render": "KMU Render", "Concrete": "KMU Concrete", "Glass": "KMU Glass"}
LIBRARY = "render/kmu-materials.blend"


def build(model):
    body = body_context(model)
    with as_owner(model, STAMP):
        materials = {}
        for name, (category, colour, transparency, _) in MATERIALS.items():
            material = ifcopenshell.api.material.add_material(model, name=name, category=category)
            style = ifcopenshell.api.style.add_style(model, name=name)
            ifcopenshell.api.style.add_surface_style(model, style=style, ifc_class="IfcSurfaceStyleShading", attributes={
                "SurfaceColour": _rgb(colour), "Transparency": transparency})
            ifcopenshell.api.style.assign_material_style(model, material=material, style=style, context=body)
            materials[name] = material

        for name in EDITED:
            window = next(w for w in model.by_type("IfcWindow") if w.Name == name)
            _edit_window(model, window, {"Lining": materials["Aluminium"], "Framing": materials["Aluminium"],
                                         "Glazing": materials["Glass"]})
            # Bonsai records the set on the edited window, not its type (erratum E-22); the chapter
            # moves it in the console.
            material_set = E.get_material(window, should_skip_usage=True)
            ifcopenshell.api.material.unassign_material(model, products=[window])
            ifcopenshell.api.material.assign_material(model, products=[E.get_type(window)], material=material_set)

        # Render styles: Save Rendering Style replaces the Shade element with a Render element.
        styles = {s.Name: s for s in model.by_type("IfcSurfaceStyle")}
        for name, (_, colour, transparency, roughness) in MATERIALS.items():
            style = styles[name]
            for shading in [s for s in style.Styles if s.is_a("IfcSurfaceStyleShading")]:
                ifcopenshell.api.style.remove_surface_style(model, style=shading)
            ifcopenshell.api.style.add_surface_style(model, style=style, ifc_class="IfcSurfaceStyleRendering", attributes={
                "SurfaceColour": _rgb(colour), "Transparency": transparency, "DiffuseColour": _rgb(colour),
                "SpecularHighlight": {"IfcSpecularRoughness": roughness}, "ReflectanceMethod": "NOTDEFINED"})

        for name, material in EXTERNAL.items():
            ifcopenshell.api.style.add_surface_style(model, style=styles[name], ifc_class="IfcExternallyDefinedSurfaceStyle",
                                                     attributes={"Location": LIBRARY, "Identification": f"materials/{material}",
                                                                 "Name": material})
    return model


def _rgb(colour):
    return {"Name": None, "Red": colour[0], "Green": colour[1], "Blue": colour[2]}


def _edit_window(model, window, constituents):
    """Bonsai's window Finish Editing: regenerate every view of the type's shape from its BBIM_Window
    data (Body parts keep their shape aspects), then match the materials to the aspects."""
    element_type = E.get_type(window)
    data = json.loads(E.get_pset(element_type, "BBIM_Window", "Data"))
    lining = {"".join(w.capitalize() for w in k.split("_")): v for k, v in data["lining_properties"].items()}
    panels = data["panel_properties"]
    panels = [{"FrameDepth": panels["frame_depth"][i], "FrameThickness": panels["frame_thickness"][i]}
              for i in range(len(panels["frame_depth"]))]
    for context_type, identifier, view in (("Model", "Profile", "ELEVATION_VIEW"), ("Model", "Body", "MODEL_VIEW"),
                                           ("Plan", "Body", "PLAN_VIEW")):
        context = ifcopenshell.util.representation.get_context(model, context_type, identifier, view)
        part_of_product = window.Representation if (identifier, view) == ("Body", "MODEL_VIEW") else None
        new = ifcopenshell.api.geometry.add_window_representation(
            model, context=context, overall_height=data["overall_height"], overall_width=data["overall_width"],
            partition_type=data["window_type"], lining_properties=lining, panel_properties=panels,
            part_of_product=part_of_product)
        old = ifcopenshell.util.representation.get_representation(element_type, context)
        if old:
            ifcopenshell.api.geometry.unassign_representation(model, product=element_type, representation=old)
            ifcopenshell.api.geometry.remove_representation(model, representation=old)
        ifcopenshell.api.geometry.assign_representation(model, product=element_type, representation=new)
    ifcopenshell.api.material.set_shape_aspect_constituents(
        model, element=window, context=ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW"),
        materials=constituents)
