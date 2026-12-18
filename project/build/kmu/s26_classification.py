"""Chapter 26: classification. Uniclass 2015 (July 2023 edition) codes on the types and spaces, and
the German room-use classes of DIN 277-2 on the spaces, referenced from the buildingSMART
Data Dictionary (bSDD)."""
import ifcopenshell
import ifcopenshell.api.attribute
import ifcopenshell.api.classification

CHECKPOINT = "26-classification"

UNICLASS = {"Source": "RIBA Enterprises Ltd", "Edition": "July 2023", "EditionDate": "2023-07-01",
            "Description": "Uniclass is a unified classification system made up of a set of tables that can be used by different parts of the industry in various ways.",
            "Location": "https://uniclass.thenbs.com/", "ReferenceTokens": ["_"]}
DIN277 = {"Location": "https://identifier.buildingsmart.org/uri/cafmring/din277-2/2024.0.1"}

# (code, name, [(class, name), ...])
UNICLASS_REFERENCES = [
    ("EF_25_10", "Walls", [("IfcWallType", "EW-340")]),
    ("EF_30_20", "Floors", [("IfcCoveringType", "FL-80"), ("IfcSlabType", "SL-220")]),
    ("EF_20_10_30", "Framed structures", [("IfcColumnType", "CO-300"), ("IfcBeamType", "BE-300x500")]),
    ("EF_25_30_25", "Doors", [("IfcDoorType", "D01")]),
    ("EF_25_30_97", "Windows", [("IfcWindowType", "W01"), ("IfcWindowType", "W02")]),
    ("EF_35_10_40", "Internal stairs", [("IfcStairFlightType", "ST01")]),
    ("EF_25_55", "Barriers", [("IfcRailingType", "RL01")]),
    ("EF_30_10_30", "Flat roofs", [("IfcCoveringType", "RF-260")]),
    ("SL_20_50", "Commercial spaces", [("IfcSpace", "0.01")]),
    ("SL_20_15_59", "Offices", [("IfcSpace", "1.01"), ("IfcSpace", "2.01")]),
]
DIN277_REFERENCES = [
    ("2.1", "Büroräume", [("IfcSpace", "1.01"), ("IfcSpace", "2.01")]),
    ("4.5", "Verkaufsräume", [("IfcSpace", "0.01")]),
]


def build(model):
    uniclass = ifcopenshell.api.classification.add_classification(model, classification="Uniclass")
    ifcopenshell.api.attribute.edit_attributes(model, product=uniclass, attributes=UNICLASS)
    din277 = ifcopenshell.api.classification.add_classification(model, classification="Raumnutzungsarten nach DIN 277-2")
    ifcopenshell.api.attribute.edit_attributes(model, product=din277, attributes=DIN277)

    for system, references, base in ((uniclass, UNICLASS_REFERENCES, None), (din277, DIN277_REFERENCES, DIN277["Location"])):
        for code, name, targets in references:
            products = [next(e for e in model.by_type(c) if e.Name == n) for c, n in targets]
            reference = ifcopenshell.api.classification.add_reference(
                model, products=products, identification=code, name=name, classification=system)
            if base:
                reference.Location = f"{base}/class/{code}"
    return model
