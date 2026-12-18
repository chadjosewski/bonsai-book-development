"""Chapter 67.1: validating before patching. Validate, purge unused representations, give the
railing type its ElementType, validate again. In v1 the validation found 24 unused axis
representations and RL01 missing the ElementType its USERDEFINED type requires; the build
scripts never leave orphaned representations, and Chapter 19's step already gives RL01 an
ElementType, so here the purge finds nothing and the edit only renames it to v1's value."""
import sys
import pathlib

import ifcopenshell.api.attribute
import ifcopenshell.validate

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import as_owner  # noqa: E402

CHECKPOINT = "58-validated"

STAMP = 1796422309      # owner history time; fixed so rebuilds are identical

# v2 moved the rendering chapter (v1 46, now 40) into the Core tier, before this one, so from here
# on the model already has the render's window materials and styles, which v1's 38-validated and
# 43-scripted didn't. Everything else matches v1.
_RENDER = "the rendering chapter (v1 46) now comes before this one (v2 40), so its window materials are already here"
V1_CORRECTIONS = [('"class": "IfcWindow"', _RENDER), ("/material_details/", _RENDER), ("/materials:", _RENDER),
                  ("/types/IfcWindowType/", _RENDER)]


def build(model):
    # Purge Unused Representations: shape representations nothing refers to.
    for representation in sorted(model.by_type("IfcShapeRepresentation"), key=lambda r: r.id()):
        if not model.get_inverse(representation):
            model.remove(representation)

    with as_owner(model, STAMP):
        railing_type = next(t for t in model.by_type("IfcRailingType") if t.Name == "RL01")
        ifcopenshell.api.attribute.edit_attributes(model, product=railing_type, attributes={"ElementType": "Balustrade"})

    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(model, logger, express_rules=True)
    assert not logger.statements, logger.statements
    return model
