"""Chapter 65: the surveyor's second issue of the site model, for the reissue check.

    python make_p02.py ../SIT-01-survey.ifc SIT-01-survey-P02.ifc

A made-up reissue, built from P01 the way a surveyor's software would export it after a return
visit, with the changes a reissue typically brings:

- every element gets a new GlobalId, because the model was exported again, not edited;
- plane tree 4's trunk centre is re-measured 0.60 m further east, and tree 2's height is 16.5 m, not 15;
- the old concrete hardstanding north of Building A, x 20 to 45 and y 22 to 32, has been broken out,
  so the ground there is re-surveyed 0.15 m lower.

Licence: GPL-3.0-or-later.
"""
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.guid
import ifcopenshell.util.element as U

source, target = sys.argv[1:3]
model = ifcopenshell.open(source)
for element in model.by_type("IfcRoot"):
    element.GlobalId = ifcopenshell.guid.new()
model.header.file_name.name = target

trees = {e.Name: e for e in model.by_type("IfcGeographicElement")}
point = trees["Plane tree 4"].ObjectPlacement.RelativePlacement.Location
point.Coordinates = (point.Coordinates[0] + 0.60, *point.Coordinates[1:])
pset = U.get_pset(trees["Plane tree 2"], "VMW_Tree")
ifcopenshell.api.pset.edit_pset(model, pset=model.by_id(pset["id"]), properties={"Height": 16.5})

ground = trees["Existing ground"].Representation.Representations[0].Items[0].Coordinates
xyz = np.array(ground.CoordList)
inside = (xyz[:, 0] >= 20) & (xyz[:, 0] <= 45) & (xyz[:, 1] >= 22) & (xyz[:, 1] <= 32)
xyz[inside, 2] -= 0.15
ground.CoordList = [tuple(float(c) for c in v) for v in xyz]
model.write(target)
print(f"wrote {target}: tree 4 moved 0.60 m, tree 2 now 16.5 m high, {inside.sum()} ground points 0.15 m lower")
