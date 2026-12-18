"""ELE, step 2: the electrical model after KMU's patching (Chapter 67).

What the coordinator does to ELE-01 to make it usable while the consultant fixes their export:
IfcPatch's MergeDuplicateTypes (by Name) and UnsharePsets, then the distribution boards reassigned
from IfcBuildingElementProxy to IfcElectricDistributionBoard, as Bonsai's Reassign IFC Class does.

Licence: GPL-3.0-or-later.
"""
import ifcopenshell.api.root
import ifcpatch

CHECKPOINT = "ELE-01-patched"


def build(model):
    model = ifcpatch.execute({"input": "ELE-01", "file": model, "recipe": "MergeDuplicateTypes", "arguments": ["Name"]})
    model = ifcpatch.execute({"input": "ELE-01", "file": model, "recipe": "UnsharePsets", "arguments": [""]})
    for proxy in list(model.by_type("IfcBuildingElementProxy")):
        if proxy.ObjectType == "Distribution board":
            board = ifcopenshell.api.root.reassign_class(model, product=proxy, ifc_class="IfcElectricDistributionBoard",
                                                         predefined_type="DISTRIBUTIONBOARD")
            board.ObjectType = None
    return model
