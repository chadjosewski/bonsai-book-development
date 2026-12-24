"""ARC, step 12: the office's own property sets, beyond single values (BRIEF.md § 9).

KMU_Door on the door types: SecurityClass, an enumeration from the office's template
(standard/psets/KMU-psets.ifc); HardwareItems, a list; and FireProtection, a complex property.
KMU_Window on the apartments' French windows: SoundReduction, a table of reduction by frequency.
KMU_Space on the offices: OperativeTemperature, a bounded value. And the planted problem the IDS
chapter finds (§ 11): the core doors' fire rating, Pset_DoorCommon.FireRating, was typed on the
west core's doors only, on the occurrences, so the east core's doors have none. Chapter 52 makes
the template and the sets; Chapter 55 finds and fixes the fire ratings.

Licence: GPL-3.0-or-later.
"""
import pathlib

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.api.pset_template
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.unit
import ifcopenshell.util.element

CHECKPOINT = "ARC-12-psets"
TEMPLATES = pathlib.Path(__file__).resolve().parent.parent / "standard" / "psets" / "KMU-psets.ifc"

SECURITY = {"D-360-315": "NONE", "D-220-260": "NONE", "D-135-230": "RC2", "D-129-230": "RC2", "D-100-210": "NONE", "DP-100-210": "NONE",
            "D-135-250": "NONE"}
HARDWARE = {"D-360-315": ["Pull handle pair", "Door closer", "Door coordinator"],
            "D-220-260": ["Pull handle", "Door closer", "Hold-open magnet", "Door coordinator"],
            "D-135-230": ["Lever handle", "Panic bar", "Mortice lock", "Door closer"],
            "D-129-230": ["Pull handle", "Mortice lock", "Door closer", "Electric strike"],
            "D-100-210": ["Lever handle", "Mortice lock", "Door closer", "Hold-open magnet"],
            "DP-100-210": ["Lever handle", "Latch"],
            "D-135-250": ["Lever handle", "Espagnolette lock", "Door stay"]}
FIRE = {"D-220-260": ("T30-RS", True, True), "D-100-210": ("T30-RS", True, True)}                     # rating, self-closing, smoke-tight
SOUND = ([125, 250, 500, 1000, 2000, 4000], [26, 31, 37, 41, 43, 45])   # Hz, dB: Rw 40, the street side


def templates():
    """The office's property set templates file: KMU_Door, KMU_Window, KMU_Space."""
    f = ifcopenshell.api.project.create_file(version="IFC4")
    ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name="KMU property set templates")
    door = ifcopenshell.api.pset_template.add_pset_template(f, name="KMU_Door", template_type="PSET_TYPEDRIVENOVERRIDE",
                                                             applicable_entity="IfcDoor,IfcDoorType")
    ifcopenshell.api.pset_template.add_prop_template(f, pset_template=door, name="SecurityClass",
        description="Burglar resistance to DIN EN 1627", template_type="P_ENUMERATEDVALUE", primary_measure_type="IfcLabel")
    enum = f.createIfcPropertyEnumeration("KMU_SecurityClass", [f.createIfcLabel(v) for v in ("NONE", "RC1N", "RC2", "RC3")], None)
    door.HasPropertyTemplates[-1].Enumerators = enum
    ifcopenshell.api.pset_template.add_prop_template(f, pset_template=door, name="HardwareSet",
        description="The ironmongery set, as in the ironmonger's schedule", template_type="P_SINGLEVALUE",
        primary_measure_type="IfcLabel")
    window = ifcopenshell.api.pset_template.add_pset_template(f, name="KMU_Window", template_type="PSET_TYPEDRIVENOVERRIDE",
                                                               applicable_entity="IfcWindow,IfcWindowType")
    ifcopenshell.api.pset_template.add_prop_template(f, pset_template=window, name="SoundReductionIndex",
        description="Weighted sound reduction index Rw, dB", template_type="P_SINGLEVALUE", primary_measure_type="IfcReal")
    space = ifcopenshell.api.pset_template.add_pset_template(f, name="KMU_Space", template_type="PSET_OCCURRENCEDRIVEN",
                                                              applicable_entity="IfcSpace")
    ifcopenshell.api.pset_template.add_prop_template(f, pset_template=space, name="Tenancy",
        description="Who rents it", template_type="P_SINGLEVALUE", primary_measure_type="IfcLabel")
    TEMPLATES.parent.mkdir(parents=True, exist_ok=True)
    f.header.file_name.time_stamp = "2026-12-04T00:00:00"
    f.write(str(TEMPLATES))


def build(model):
    templates()
    # Temperatures in °C: the project has had only lengths, areas and volumes until now.
    celsius = ifcopenshell.api.unit.add_si_unit(model, unit_type="THERMODYNAMICTEMPERATUREUNIT")
    celsius.Name = "DEGREE_CELSIUS"
    ifcopenshell.api.unit.assign_unit(model, units=[celsius])
    types = {t.Name: t for t in model.by_type("IfcDoorType")}
    enumeration = model.createIfcPropertyEnumeration(
        "KMU_SecurityClass", [model.createIfcLabel(v) for v in ("NONE", "RC1N", "RC2", "RC3")], None)
    for name, security in SECURITY.items():
        t = types[name]
        pset = ifcopenshell.api.pset.add_pset(model, product=t, name="KMU_Door")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"HardwareSet": f"HS-{name}"})
        pset.HasProperties = list(pset.HasProperties) + [model.createIfcPropertyEnumeratedValue(
            "SecurityClass", "Burglar resistance to DIN EN 1627", [model.createIfcLabel(security)], enumeration)]
        pset.HasProperties = list(pset.HasProperties) + [model.createIfcPropertyListValue(
            "HardwareItems", "What the hardware set holds", [model.createIfcLabel(i) for i in HARDWARE[name]], None)]
        if name in FIRE:
            rating, closing, smoke = FIRE[name]
            pset.HasProperties = list(pset.HasProperties) + [model.createIfcComplexProperty(
                "FireProtection", "The fire door's requirements, together", "FireDoor", [
                    model.createIfcPropertySingleValue("Rating", None, model.createIfcLabel(rating), None),
                    model.createIfcPropertySingleValue("SelfClosing", None, model.createIfcBoolean(closing), None),
                    model.createIfcPropertySingleValue("SmokeTight", None, model.createIfcBoolean(smoke), None)])]

    french = next(t for t in model.by_type("IfcWindowType") if t.Name == "W-135-240")
    pset = ifcopenshell.api.pset.add_pset(model, product=french, name="KMU_Window")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"SoundReductionIndex": 40.0})
    hz, db = SOUND
    pset.HasProperties = list(pset.HasProperties) + [model.createIfcPropertyTableValue(
        "SoundReduction", "Sound reduction R by third-octave band centre", [model.createIfcFrequencyMeasure(v) for v in hz],
        [model.createIfcReal(v) for v in db], None, None, None, "LINEAR")]

    for space in model.by_type("IfcSpace"):
        if (space.LongName or "").startswith("Office"):
            pset = ifcopenshell.api.pset.add_pset(model, product=space, name="KMU_Space")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"Tenancy": space.LongName})
            pset.HasProperties = list(pset.HasProperties) + [model.createIfcPropertyBoundedValue(
                "OperativeTemperature", "The range the services keep the space in, °C",
                model.createIfcThermodynamicTemperatureMeasure(26.0), model.createIfcThermodynamicTemperatureMeasure(20.0),
                None, model.createIfcThermodynamicTemperatureMeasure(22.0))]

    # The planted problem: fire ratings typed on the west core's doors only.
    for door in model.by_type("IfcDoor"):
        if (door.Name or "").startswith("West core door"):
            pset = ifcopenshell.api.pset.add_pset(model, product=door, name="Pset_DoorCommon")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"FireRating": "T30-RS"})
    return model
