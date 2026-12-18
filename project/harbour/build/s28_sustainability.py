"""Step 28: the energy review (Chapter 81).

Five changes. Each material gets its thermal conductivity and density, in the standard property sets,
and the global warming potential of its production (modules A1-A3), in the office's own set; Chapter
82's scripts work out U-values, the envelope's heat loss and the embodied carbon from them. And
Building A's flat roof, modelled until now as the bare 280 mm structural slab, gets its warm roof:
an RC-250 covering (bitumen membrane on 240 mm of EPS) on the main roof inside the parapets and on
the east core's housing, classified like the other roof types. And two stand-ins that the carbon count shows up are made honest: the
curtain wall's mullions and transoms, solid 60 × 200 rectangles until now, become the hollow
extrusions they are (3 mm walls; same outside, so nothing moves), and the market hall roof's
30 mm "Steel" layer, which is the standing seam's zone rather than solid steel, gets a material of
its own whose density is the sheet's mass spread over the zone. Last, the façade's walls, curtain
walls and windows say they're external (IsExternal in their common property sets), which space
boundaries take their side from.

The values come from the office's material table, `standard/materials.csv`: typical figures of the kind published in DIN 4108-4 and ÖKOBAUDAT, rounded for
teaching; a real assessment takes them from the products' own data and environmental declarations.

Licence: GPL-3.0-or-later.
"""
import csv
import pathlib

import ifcopenshell
import ifcopenshell.api.classification
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.api.geometry
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifc5d.qto

import definitions as D
import kit

CHECKPOINT = "ARC-28-sustainability"

NEW_MATERIALS = {
    "Bitumen membrane": (None, "Two-layer polymer-modified bitumen membrane"),
    "Steel standing seam": ("steel", "Standing-seam steel sheet, 0.7 mm, in a 30 mm zone"),
    "EPS insulation": (None, "Expanded polystyrene roof insulation boards"),
}

# The office's material table: thermal conductivity W/(m·K), density kg/m³, GWP A1-A3 kg CO2e/kg.
TABLE = pathlib.Path(__file__).resolve().parent.parent / "standard" / "materials.csv"
with open(TABLE, newline="", encoding="utf-8") as _stream:
    MATERIALS = {row["Material"]: (float(row["ThermalConductivity"]), float(row["MassDensity"]), float(row["GWP_A1A3"]))
                 for row in csv.DictReader(_stream)}


def build(model):
    made = {m.Name: m for m in model.by_type("IfcMaterial")}
    for name, (category, description) in NEW_MATERIALS.items():
        made[name] = ifcopenshell.api.material.add_material(model, name=name, category=category)
        made[name].Description = description
    for spec in D.TYPES:
        if spec.step == 28:
            kit.make_type(model, spec, made)

    # The standing seam's own material, in RM-300's outer layer.
    outer = ifcopenshell.util.element.get_material(kit.element_type(model, "RM-300")).MaterialLayers[0]
    ifcopenshell.api.material.edit_layer(model, layer=outer, attributes={"Name": "Steel standing seam"},
                                         material=made["Steel standing seam"])

    # Hollow mullions: a new profile in the profile set and in every extrusion that used the solid one.
    solid = ifcopenshell.util.element.get_material(kit.element_type(model, "MU-60x200")).MaterialProfiles[0].Profile
    hollow = model.create_entity("IfcRectangleHollowProfileDef", ProfileType="AREA", ProfileName=solid.ProfileName,
                                 XDim=solid.XDim, YDim=solid.YDim, WallThickness=0.003)
    for inverse in model.get_inverse(solid):
        ifcopenshell.util.element.replace_attribute(inverse, solid, hollow)
    model.remove(solid)
    members = [m for m in model.by_type("IfcMember") if ifcopenshell.util.element.get_type(m)
               and ifcopenshell.util.element.get_type(m).Name == "MU-60x200"]
    ifc5d.qto.edit_qtos(model, ifc5d.qto.quantify(model, set(members), ifc5d.qto.rules["IFC4QtoBaseQuantities"]))

    for material in model.by_type("IfcMaterial"):
        if material.Name not in MATERIALS:
            continue
        conductivity, density, gwp = MATERIALS[material.Name]
        thermal = ifcopenshell.api.pset.add_pset(model, product=material, name="Pset_MaterialThermal")
        ifcopenshell.api.pset.edit_pset(model, pset=thermal, properties={"ThermalConductivity": conductivity})
        common = ifcopenshell.api.pset.add_pset(model, product=material, name="Pset_MaterialCommon")
        ifcopenshell.api.pset.edit_pset(model, pset=common, properties={"MassDensity": float(density)})
        carbon = ifcopenshell.api.pset.add_pset(model, product=material, name="KMU_Carbon")
        ifcopenshell.api.pset.edit_pset(model, pset=carbon, properties={"GWP_A1A3": gwp, "Source": "Teaching value"})

    # External or not: the envelope's walls, the curtain walls and the windows.
    external = {"EW-385", "MW-510", "MW-380", "BW-300"}
    for element in model.by_type("IfcWall") + model.by_type("IfcCurtainWall") + model.by_type("IfcWindow"):
        element_type = ifcopenshell.util.element.get_type(element)
        if element.is_a("IfcWall") and not (element_type and element_type.Name in external):
            continue
        name = f"Pset_{element.is_a()[3:]}Common"
        pset = ifcopenshell.util.element.get_pset(element, name)
        pset = model.by_id(pset["id"]) if pset else ifcopenshell.api.pset.add_pset(model, product=element, name=name)
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": True})

    # The roof covering's classification, as step 13 classified every other type (Chapter 53).
    systems = {c.Name: c for c in model.by_type("IfcClassification")}
    covering_type = kit.element_type(model, "RC-250")
    for system, code, title in [("Uniclass", "EF_30_10_30", "Flat roofs"), ("DIN 276", "363", "Dachbeläge")]:
        ifcopenshell.api.classification.add_reference(model, products=[covering_type], identification=code,
                                                      name=title, classification=systems[system])

    # The warm roof: on the main roof, inside the parapets and around the core's housing; and on the housing.
    roof = kit.storey(model, "Roof")
    parapet = D.thickness("EW-385")
    x1, y1 = D.FOOTPRINT_A
    housing = kit.by_name(model, "IfcSlab", "East core housing roof")
    (hx0, hy0), _, (hx1, hy1), _ = [tuple(p) for p in housing.Representation.Representations[0].Items[0]
                                    .SweptArea.OuterCurve.Points.CoordList]
    main = [(parapet, parapet), (x1 - parapet, parapet), (x1 - parapet, y1 - parapet), (hx1, y1 - parapet),
            (hx1, hy0), (hx0, hy0), (hx0, y1 - parapet), (parapet, y1 - parapet)]
    housing_top = float(ifcopenshell.util.placement.get_local_placement(housing.ObjectPlacement)[2][3])
    for name, outline, z in [("Warm roof", main, roof.Elevation),
                             ("East core housing warm roof", [(hx0, hy0), (hx1, hy0), (hx1, hy1), (hx0, hy1)],
                              housing_top)]:
        covering = ifcopenshell.api.root.create_entity(model, ifc_class="IfcCovering", name=name,
                                                       predefined_type="ROOFING")
        ifcopenshell.api.type.assign_type(model, related_objects=[covering], relating_type=kit.element_type(model, "RC-250"))
        ifcopenshell.api.spatial.assign_container(model, products=[covering], relating_structure=roof)
        kit.place(model, covering, 0.0, 0.0, z)
        ifcopenshell.api.geometry.assign_representation(model, product=covering,
                                                        representation=kit.extrusion(model, outline, D.thickness("RC-250")))
    return model
