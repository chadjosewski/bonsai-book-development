"""Chapter 100: test the exercises' checker with wrong answers.

    python mutants.py

For each exercise, takes the reference solution and makes "mutants": copies with one plausible
mistake a trainee could make, such as a door taken out of its opening or a fire rating set on each
door instead of on the door type. Runs the checker on each and reports which mistakes it catches.
A mistake that passes is a gap in the exercise, or a limit to write down.

Licence: GPL-3.0-or-later.
"""
import json
import logging
import pathlib
import sys
import tempfile

import ifcopenshell
import ifcopenshell.api.material
import ifcopenshell.api.pset
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.util.element as element

HERE = pathlib.Path(__file__).resolve().parent
KMU = HERE.parents[2] / "kmu"
sys.path.insert(0, str(HERE))
import check_exercise  # noqa: E402


def first(model, ifc_class, test=lambda e: True):
    return next(e for e in model.by_type(ifc_class) if test(e))


def untype(model, ifc_class):
    e = first(model, ifc_class, element.get_type)
    ifcopenshell.api.type.unassign_type(model, related_objects=[e])
    return f"one {ifc_class[3:].lower()} untyped"


def unfill(model):
    door = first(model, "IfcDoor", lambda e: e.FillsVoids)
    model.remove(door.FillsVoids[0])
    return "a door taken out of its opening, left standing where it was"


def no_storey(model):
    wall = first(model, "IfcWall", lambda e: e.ContainedInStructure)
    ifcopenshell.api.spatial.unassign_container(model, products=[wall])
    return "a wall not on any storey"


def no_layers(model):
    wall = first(model, "IfcWall", element.get_material)
    for e in [wall, element.get_type(wall)]:
        if e and e.HasAssociations:
            ifcopenshell.api.material.unassign_material(model, products=[e])
    return f"{element.get_type(wall).Name}'s layers removed, a type all the walls share"


def unnamed_space(model):
    first(model, "IfcSpace").LongName = None
    return "a space without its name"


def zero_area(model):
    space = first(model, "IfcSpace", lambda s: element.get_pset(s, "Qto_SpaceBaseQuantities", "NetFloorArea"))
    quantities = model.by_id(element.get_pset(space, "Qto_SpaceBaseQuantities")["id"]).Quantities
    quantity = next(q for q in quantities if q.Name == "NetFloorArea")
    quantity.AreaValue = 0.0
    return "a space whose floor area is 0 m²"


def no_density(model):
    material = first(model, "IfcMaterial", lambda m: element.get_pset(m, "Pset_MaterialCommon", "MassDensity"))
    pset = model.by_id(element.get_pset(material, "Pset_MaterialCommon")["id"])
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"MassDensity": None})
    return "a material without its density"


def density_typo(model):
    material = first(model, "IfcMaterial", lambda m: element.get_pset(m, "Pset_MaterialCommon", "MassDensity"))
    pset = model.by_id(element.get_pset(material, "Pset_MaterialCommon")["id"])
    value = element.get_pset(material, "Pset_MaterialCommon", "MassDensity")
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"MassDensity": value / 1000})
    return f"a density typed in t/m³, {value / 1000:g} for {value:g}"


def unclassify(model):
    """A door type left unclassified: its doors inherit nothing."""
    classified = lambda e: any(r.is_a("IfcRelAssociatesClassification") for r in e.HasAssociations)  # noqa: E731
    door = first(model, "IfcDoor", lambda e: classified(e) or classified(element.get_type(e)))
    holder = door if classified(door) else element.get_type(door)
    for rel in [r for r in holder.HasAssociations if r.is_a("IfcRelAssociatesClassification")]:
        model.remove(rel)
    return f"{holder.Name} left unclassified"


def fire_rating_on_doors(model):
    """The fire rating set on every door instead of on its type: right values, wrong place."""
    moved = 0
    for door_type in model.by_type("IfcDoorType"):
        rating = element.get_pset(door_type, "Pset_DoorCommon", "FireRating")
        if rating is None:
            continue
        pset = model.by_id(element.get_pset(door_type, "Pset_DoorCommon")["id"])
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"FireRating": None})
        for door in element.get_types(door_type):
            p = ifcopenshell.api.pset.add_pset(model, product=door, name="Pset_DoorCommon")
            ifcopenshell.api.pset.edit_pset(model, pset=p, properties={"FireRating": rating})
            moved += 1
    return f"the fire rating set on each of {moved} doors, not on the door type"


def external_as_internal(model):
    """An external wall type marked internal: a value of the right kind, and wrong."""
    wall = first(model, "IfcWall", lambda e: element.get_pset(e, "Pset_WallCommon", "IsExternal") is True)
    holder = element.get_type(wall) if element.get_pset(element.get_type(wall) or wall, "Pset_WallCommon") else wall
    pset = model.by_id(element.get_pset(holder, "Pset_WallCommon")["id"])
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"IsExternal": False})
    return f"{holder.Name}, an external wall type, marked internal"


def text_not_boolean(model):
    """IsExternal typed as the word TRUE: what a spreadsheet import can do."""
    wall = first(model, "IfcWall", lambda e: element.get_pset(e, "Pset_WallCommon", "IsExternal") is not None)
    holder = element.get_type(wall) if element.get_pset(element.get_type(wall) or wall, "Pset_WallCommon") else wall
    pset = model.by_id(element.get_pset(holder, "Pset_WallCommon")["id"])
    prop = next(p for p in pset.HasProperties if p.Name == "IsExternal")
    prop.NominalValue = model.createIfcLabel("TRUE")
    return f"{holder.Name}'s IsExternal written as the text TRUE"


def untyped_window(model):
    return untype(model, "IfcWindow")


MUTANTS = {1: [no_layers, no_storey], 2: [unfill, untyped_window], 3: [unnamed_space, zero_area],
           4: [no_density, density_typo], 5: [unclassify], 6: [fire_rating_on_doors, external_as_internal,
                                                                                   text_not_boolean]}

# Mistakes no check on the model alone can see: they need someone who knows the building (Chapter 100,
# "What the checks can't see").
KNOWN_LIMITS = {"external_as_internal"}

logging.disable(logging.WARNING)
sys.stdout.reconfigure(encoding="utf-8")          # the ✗ marks, on a Windows console too
exercises = json.loads((HERE / "exercises.json").read_text())["exercises"]
caught_all, total, unexpected = 0, 0, []
for exercise in exercises:
    print(f"Exercise {exercise['id']}: {exercise['title']}")
    for mutate in MUTANTS.get(exercise["id"], []):
        model = ifcopenshell.open(str(KMU / exercise["solution"]))
        mistake = mutate(model)
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "mutant.ifc"
            model.write(str(path))
            passed, text = check_exercise.feedback(exercise["id"], str(path))
        total += 1
        caught_all += not passed
        if passed and mutate.__name__ not in KNOWN_LIMITS:
            unexpected.append(mistake)
        line = next((l.strip() for l in text.splitlines() if l.strip().startswith("✗")), "")
        print(f"  {'caught' if not passed else 'MISSED'}  {mistake}" + (f"\n          {line[:110]}" if line else ""))
print(f"{caught_all} of {total} mistakes caught; missed and not a known limit: {len(unexpected)}")
sys.exit(1 if unexpected else 0)
