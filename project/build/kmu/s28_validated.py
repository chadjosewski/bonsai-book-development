"""Chapter 28: IDS validation. Run the project's IDS, fix what fails (Warranty missing on the ten
walls the Chapter 27 bulk edit gave only CostGroup and Supplier), then run it again: every
specification must pass, or the build stops."""
import pathlib

import ifcopenshell.api.pset
import ifcopenshell.util.element
import ifctester.ids

CHECKPOINT = "28-validated"

IDS = pathlib.Path(__file__).resolve().parents[2] / "kmu" / "ids" / "kmu-requirements.ids"


def build(model):
    specs = _run(model)
    failing = [s for s in specs.specifications if not s.status]
    assert [s.name for s in failing] == ["External walls have handover data"], [s.name for s in failing]

    walls = {e for s in failing for e in s.failed_entities}
    assert len(walls) == 10, len(walls)
    for wall in sorted(walls, key=lambda w: w.id()):
        pset = ifcopenshell.util.element.get_pset(wall, "KMU_Handover", should_inherit=False)
        ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={
            "Warranty": model.create_entity("IfcCountMeasure", 5.0)})

    specs = _run(model)
    assert all(s.status for s in specs.specifications), [s.name for s in specs.specifications if not s.status]
    return model


def _run(model):
    specs = ifctester.ids.open(str(IDS))
    specs.validate(model)
    return specs
