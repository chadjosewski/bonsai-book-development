"""Make 42-validation-exercise.ifc, the deliberately defective model of Chapter 67.1.

The book's 42-render.ifc is clean: its railing type has its ElementType and no representation is
left unused, so validating it finds nothing. Chapter 67.1 teaches finding and repairing those two
faults, so it starts from this file instead: 42-render.ifc with 24 annotation representations
that belong to nothing, as the first edition's drawings left behind, and the railing type's
ElementType cleared. Validation with rules finds 25 issues: 24 unused
representations and the USERDEFINED railing type without an ElementType.

    python make_exercise.py        (from project/kmu/validation/)
"""
import ifcopenshell
import ifcopenshell.validate

source = ifcopenshell.open("../42-render.ifc")

# 24 annotation shapes that belong to no product: what the first edition's drawings left behind
# (one short line each, in the plan annotation context).
context = next(c for c in source.by_type("IfcGeometricRepresentationSubContext")
               if c.ContextIdentifier == "Annotation" and c.TargetView == "PLAN_VIEW")
for i in range(24):
    line = source.createIfcPolyline([source.createIfcCartesianPoint((float(i), 0.0)),
                                     source.createIfcCartesianPoint((float(i), 1.0))])
    source.createIfcShapeRepresentation(context, "Annotation", "Curve2D", [line])
for railing in source.by_type("IfcRailingType"):
    railing.ElementType = None

logger = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(source, logger, express_rules=True)
assert len(logger.statements) == 25, len(logger.statements)
source.write("42-validation-exercise.ifc")
print(f"42-validation-exercise.ifc: {len(logger.statements)} validation issues with rules")
