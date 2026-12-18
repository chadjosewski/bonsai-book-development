"""Give the bollard type a 2D plan symbol: its outline and a cross (Chapter 51.2).

    python add_plan_symbol.py KMU-Library.ifc KMU-Library-plan.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import ifcopenshell
import ifcopenshell.api.geometry
import ifcopenshell.util.representation
import ifcopenshell.util.shape_builder

library = ifcopenshell.open(sys.argv[1])
bollard = next(t for t in library.by_type("IfcFurnitureType") if t.Name == "BL-150")
plan = ifcopenshell.util.representation.get_context(library, "Plan", "Body", "PLAN_VIEW")

builder = ifcopenshell.util.shape_builder.ShapeBuilder(library)
r = 0.075
items = [builder.circle(radius=r),                                         # the outline
         builder.polyline([(-r, 0.0), (r, 0.0)]), builder.polyline([(0.0, -r), (0.0, r)])]   # a cross
representation = builder.get_representation(plan, items)
ifcopenshell.api.geometry.assign_representation(library, product=bollard, representation=representation)
library.write(sys.argv[2])
print([(m.MappedRepresentation.ContextOfItems.ContextType, m.MappedRepresentation.RepresentationIdentifier,
        m.MappedRepresentation.RepresentationType) for m in bollard.RepresentationMaps])
