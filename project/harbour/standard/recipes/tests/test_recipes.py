"""The office's recipes, on the Rheinhafen Quarter (Chapter 89; run in CI, Chapter 90)."""
import os
import pathlib

import pytest

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.util.element as U

RECIPES = pathlib.Path(__file__).resolve().parents[1]
STANDARD = RECIPES.parent
HARBOUR = STANDARD.parent
os.environ["IFCPATCH_RECIPE_DIR"] = str(RECIPES)
import ifcpatch  # noqa: E402  (reads the recipe folder from the environment)

SETS = [("Pset_MaterialThermal", "ThermalConductivity"), ("Pset_MaterialCommon", "MassDensity"),
        ("KMU_Carbon", "GWP_A1A3")]


def apply(model, *arguments):
    return ifcpatch.execute({"input": "model.ifc", "file": model, "recipe": "ApplyMaterialData",
                             "arguments": [str(STANDARD / "materials.csv"), *arguments]})


def values(model):
    return {(m.Name, s, k): U.get_pset(m, s, k) for m in model.by_type("IfcMaterial") for s, k in SETS}


def test_matches_step_28():
    """The recipe on the model before step 28 gives every material the values step 28 gives it."""
    patched = apply(ifcopenshell.open(HARBOUR / "ARC-27-programme.ifc"))
    expected = values(ifcopenshell.open(HARBOUR / "ARC-28-sustainability.ifc"))
    got = values(patched)
    assert all(got[key] == expected[key] for key in got), [k for k in got if got[k] != expected[k]]
    assert None not in got.values()


def test_twice_changes_nothing(caplog):
    model = apply(ifcopenshell.open(HARBOUR / "ARC-27-programme.ifc"))
    before = values(model)
    with caplog.at_level("INFO"):
        apply(model)
    assert values(model) == before
    assert "0 values filled in" in caplog.text


def test_keeps_existing_values_unless_told():
    model = ifcopenshell.open(HARBOUR / "ARC-28-sustainability.ifc")
    concrete = next(m for m in model.by_type("IfcMaterial") if m.Name == "Concrete")
    pset = model.by_id(U.get_pset(concrete, "Pset_MaterialThermal")["id"])
    ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"ThermalConductivity": 2.0})
    apply(model)
    assert U.get_pset(concrete, "Pset_MaterialThermal", "ThermalConductivity") == 2.0
    apply(model, "True")
    assert U.get_pset(concrete, "Pset_MaterialThermal", "ThermalConductivity") == 2.3


def test_lists_unknown_materials(caplog):
    with caplog.at_level("WARNING"):
        apply(ifcopenshell.open(HARBOUR.parent / "harbour-str" / "STR-02-analysis.ifc"))
    assert "Not in the table: B500B" in caplog.text
