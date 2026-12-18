"""Chapter 40: federation. The mechanical consultant's model replaces the architect's trial duct:
the ducts and their system are deleted, Purge Unused Types removes the duct and bend types, and
disciplines/kmu-mep.ifc is linked. A link is a document: an IfcDocumentInformation with scope
LINKED_MODEL attached to the project, whose reference points at the file and records the link's
placement matrix (identity: both models share true coordinates)."""
import sys
import pathlib

import ifcopenshell.api.document
import ifcopenshell.api.root
import ifcopenshell.api.system

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from common import as_owner  # noqa: E402

CHECKPOINT = "40-federated"

LINK = "disciplines/kmu-mep.ifc"
IDENTITY = ",".join(["1.0", "0.0", "0.0", "0.0"] + ["0.0", "1.0", "0.0", "0.0"] + ["0.0", "0.0", "1.0", "0.0"] + ["0.0", "0.0", "0.0", "1.0"])
STAMP = 1796421666      # owner history time; fixed so rebuilds are identical


def build(model):
    # Remove the architect's duct: the elements (with their ports), the system, then the unused types.
    # As with Bonsai's Purge Unused Types, the duct type's material profile set stays in the file.
    for element in sorted(model.by_type("IfcDuctSegment") + model.by_type("IfcDuctFitting"), key=lambda e: e.id()):
        # Ports first: their placements are relative to the element's, which would otherwise stay behind.
        for port in [p for rel in element.IsNestedBy for p in rel.RelatedObjects if p.is_a("IfcDistributionPort")]:
            ifcopenshell.api.root.remove_product(model, product=port)
        ifcopenshell.api.root.remove_product(model, product=element)
    for system in model.by_type("IfcDistributionSystem"):
        ifcopenshell.api.system.remove_system(model, system=system)
    for element_type in sorted(model.by_type("IfcDuctSegmentType") + model.by_type("IfcDuctFittingType"), key=lambda e: e.id()):
        ifcopenshell.api.root.remove_product(model, product=element_type)

    # Link IFC, with the owner from Chapter 39 stamping the new relationship.
    with as_owner(model, STAMP):
        information = ifcopenshell.api.document.add_information(model)
        ifcopenshell.api.document.edit_information(model, information=information, attributes={
            "Identification": "X", "Name": LINK.split("/")[-1], "Scope": "LINKED_MODEL"})
        reference = ifcopenshell.api.document.add_reference(model, information=information)
        ifcopenshell.api.document.edit_reference(model, reference=reference, attributes={
            "Location": LINK, "Identification": IDENTITY})
    return model

