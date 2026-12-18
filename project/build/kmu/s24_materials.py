"""Chapter 24: give each material a display colour (a surface style in the Body context)
and the properties energy and structural tools read: density and thermal conductivity."""
import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.api.style

from common import body_context, by_name

CHECKPOINT = "24-materials"

# material: (style name, colour, density kg/m3, thermal conductivity W/mK)
MATERIALS = {
    "Render": ("Render", (0.93, 0.90, 0.84), 1800.0, 0.87),
    "Mineral wool": ("Mineral wool", (0.90, 0.80, 0.45), 30.0, 0.035),
    "Calcium silicate masonry": ("Masonry", (0.86, 0.84, 0.78), 1800.0, 0.99),
    "Gypsum plaster": ("Plaster", (0.96, 0.96, 0.94), 1200.0, 0.51),
    "Reinforced concrete": ("Concrete", (0.62, 0.62, 0.60), 2400.0, 2.3),
    "Cement screed": ("Screed", (0.70, 0.69, 0.66), 2000.0, 1.4),
    "Ceramic tiles": ("Tiles", (0.78, 0.72, 0.62), 2300.0, 1.3),
    "EPS insulation": ("EPS", (0.95, 0.95, 0.97), 20.0, 0.035),
    "Bituminous membrane": ("Membrane", (0.20, 0.20, 0.22), 1100.0, 0.23),
    "Gravel": ("Gravel", (0.55, 0.54, 0.50), 1700.0, 2.0),
}


def build(model):
    context = body_context(model)
    for name, (style_name, colour, density, conductivity) in MATERIALS.items():
        material = by_name(model, "IfcMaterial", name)
        style = ifcopenshell.api.style.add_style(model, name=style_name)
        ifcopenshell.api.style.add_surface_style(model, style=style, ifc_class="IfcSurfaceStyleShading", attributes={
            "SurfaceColour": {"Name": None, "Red": colour[0], "Green": colour[1], "Blue": colour[2]}})
        ifcopenshell.api.style.assign_material_style(model, material=material, style=style, context=context)
        for pset_name, prop, value in (("Pset_MaterialCommon", "MassDensity", density),
                                       ("Pset_MaterialThermal", "ThermalConductivity", conductivity)):
            pset = ifcopenshell.api.pset.add_pset(model, product=material, name=pset_name)
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={prop: value})
    return model
