"""ARC, step 16: area measurement (BRIEF.md § 3, § 9, § 11).

Every space gets its DIN 277 usage group, from the office's classification file
standard/classification/KMU-DIN277.ifc, which this step writes, and its base quantities, measured
with IfcOpenShell's rule set as Bonsai's Quantity Take-off does. The planted problem of step 7 is
fixed first: on Level 5 the end apartments' spaces ran out over their corner balconies, so they
measured about 162 m² against the brief's 120. Each is redrawn on the outline of the apartment
below it. Chapter 56 measures, finds and fixes them.

DIN 277 is a published standard: the office file holds only the usage groups, by number and title.

Licence: GPL-3.0-or-later.
"""
import pathlib

import ifc5d.qto
import ifcopenshell
import ifcopenshell.api.classification
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.root

import kit

CHECKPOINT = "ARC-16-areas"
DIN_FILE = pathlib.Path(__file__).resolve().parent.parent / "standard" / "classification" / "KMU-DIN277.ifc"

# DIN 277:2021-08, the floor area's parts and its usage groups (Nutzungsgruppen).
GROUPS = {
    "NUF 1": "Wohnen und Aufenthalt", "NUF 2": "Büroarbeit",
    "NUF 3": "Produktion, Hand- und Maschinenarbeit, Forschung und Entwicklung",
    "NUF 4": "Lagern, Verteilen und Verkaufen", "NUF 5": "Bildung, Unterricht und Kultur",
    "NUF 6": "Heilen und Pflegen", "NUF 7": "Sonstige Nutzungen",
    "TF 8": "Technische Anlagen", "VF 9": "Verkehrserschließung und -sicherung",
}
PARTS = {"NUF": "Nutzungsfläche", "TF": "Technikfläche", "VF": "Verkehrsfläche"}
SPACES = {
    "Office west": "NUF 2", "Office east": "NUF 2", "Meeting room": "NUF 2",
    "West shop": "NUF 4", "Double shop": "NUF 4", "East shop": "NUF 4",
    "West shop back of house": "NUF 4", "Double shop back of house": "NUF 4", "East shop back of house": "NUF 4",
    "Refuse store": "NUF 7",
    "Office lobby": "VF 9", "Apartment lobby": "VF 9", "Corridor": "VF 9", "Bridge": "VF 9", "West core": "VF 9", "East core": "VF 9",
    **{f"{n}-room apartment {side}": "NUF 1" for n in (2, 3, 4) for side in ("west", "east")},
}


def din_file():
    f = ifcopenshell.api.project.create_file(version="IFC4")
    ifcopenshell.api.root.create_entity(f, ifc_class="IfcProject", name="KMU classification: DIN 277")
    system = f.createIfcClassification("DIN", "2021-08", None, "DIN 277",
                                       "Grundflächen und Rauminhalte im Hochbau: usage groups, as used by KMU Architekten",
                                       None, None)
    parts = {k: f.createIfcClassificationReference(None, k, title, system, None, None) for k, title in PARTS.items()}
    for code, title in GROUPS.items():
        f.createIfcClassificationReference(None, code, title, parts[code.split()[0]], None, None)
    DIN_FILE.parent.mkdir(parents=True, exist_ok=True)
    f.header.file_name.time_stamp = "2026-12-04T00:00:00"
    f.write(str(DIN_FILE))


def _outline(space):
    item = space.Representation.Representations[0].Items[0]
    return item, [tuple(p) for p in item.SweptArea.OuterCurve.Points.CoordList]


def build(model):
    din_file()
    spaces = {s.Name: s for s in model.by_type("IfcSpace")}
    for wrong, right in (("05.01", "04.01"), ("05.04", "04.04")):
        space = spaces[wrong]
        item, _ = _outline(space)
        _, points = _outline(spaces[right])
        old = space.Representation.Representations[0]
        ifcopenshell.api.geometry.unassign_representation(model, product=space, representation=old)
        ifcopenshell.api.geometry.remove_representation(model, representation=old)
        ifcopenshell.api.geometry.assign_representation(model, product=space,
                                                        representation=kit.extrusion(model, points, item.Depth))

    din = ifcopenshell.api.classification.add_classification(model, classification="DIN 277")
    din.Source, din.Edition = "DIN", "2021-08"
    for space in model.by_type("IfcSpace"):
        code = SPACES[space.LongName]
        ifcopenshell.api.classification.add_reference(model, products=[space], classification=din,
                                                      identification=code, name=GROUPS[code])

    rules = ifc5d.qto.rules["IFC4QtoBaseQuantities"]
    results = ifc5d.qto.quantify(model, set(model.by_type("IfcSpace")), rules)
    ifc5d.qto.edit_qtos(model, results)
    return model
