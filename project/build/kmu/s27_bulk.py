"""Chapter 27: bulk editing. Select every EW-340 wall and set KMU_Handover on all of them at once:
the supplier is now known, so walls that already had the set get Supplier updated, and walls that
didn't get the set with CostGroup and Supplier (Warranty stays only where it was entered by hand)."""
import ifcopenshell.api.pset
import ifcopenshell.util.element

CHECKPOINT = "27-bulk"

WALL_TYPE = "EW-340"
VALUES = {"CostGroup": "331", "Supplier": "Muster Bau GmbH"}


def build(model):
    walls = sorted((w for w in model.by_type("IfcWall") if w.Name == WALL_TYPE), key=lambda w: w.id())
    for wall in walls:
        pset = ifcopenshell.util.element.get_pset(wall, "KMU_Handover", should_inherit=False)
        if pset:
            pset = model.by_id(pset["id"])
        else:
            pset = ifcopenshell.api.pset.add_pset(model, product=wall, name="KMU_Handover")
        ifcopenshell.api.pset.edit_pset(model, pset=pset, properties=dict(VALUES))  # edit_pset consumes the dict it is given
    return model
