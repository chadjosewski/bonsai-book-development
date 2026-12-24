"""STR, step 1: Statik Rhein's structural model, design stage (BRIEF.md § 4 and § 7).

The load-bearing elements of both buildings as the structural engineer models them: taken from
the architecture of design issue 1 (ARC-09) with IfcPatch's ExtractElements, as an engineer
starting from the architect's model would, the demolished elements left out, and given a project
of their own. Part 10 federates it; Chapter 68 finds the services that clash with its transfer beams.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.attribute
import ifcopenshell.api.root
import ifcopenshell.util.element
import ifcpatch

CHECKPOINT = "STR-01-structure"
QUERY = ("IfcColumn + IfcBeam + IfcSlab, type!=BS-200 + IfcWall, type=/CW-250|BW-300|MW-.*/ "
         "+ IfcRampFlight + IfcStairFlight + IfcMember, type=/HEA-200|TR-.*|TN-.*/ "
         "+ IfcPlate, type=GP-20")


def build(model=None):
    source = ifcopenshell.open(str(HERE.parent.parent / "harbour" / "ARC-09-warehouse-phases.ifc"))
    model = ifcpatch.execute({"input": "ARC-09", "file": source, "recipe": "ExtractElements", "arguments": [QUERY]})
    for element in list(model.by_type("IfcElement")):
        status = ifcopenshell.util.element.get_pset(element, f"Pset_{element.is_a()[3:]}Common", "Status")
        if status and status[0] == "DEMOLISH":
            ifcopenshell.api.root.remove_product(model, product=element)
    project = model.by_type("IfcProject")[0]
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={
        "LongName": "Rheinhafen Quarter, Karlsruhe: structure (Statik Rhein GmbH)", "Phase": "Design"})
    return model
