"""Generate kmu-requirements.ids for the Bonsai book (Chapter 28).

Usage: python make_ids.py kmu-requirements.ids   (needs ifctester, tested with 0.9.0)
"""
import sys
from ifctester import ids
s = ids.Ids(title="KMU reference building requirements", author="office@example.com", version="1.0",
            description="Information requirements for the Bonsai book's reference building", purpose="Teaching",
            milestone="Design")
def spec(name, desc, instr):
    return ids.Specification(name=name, ifcVersion=["IFC4"], description=desc, instructions=instr)

sp = spec("Wall fire and exposure data", "Every wall states whether it is external and its fire rating.",
          "Fill in Pset_WallCommon on the wall type. Override FireRating on an occurrence only where it differs.")
sp.applicability.append(ids.Entity(name="IFCWALL"))
sp.requirements.append(ids.Property(propertySet="Pset_WallCommon", baseName="IsExternal", dataType="IFCBOOLEAN", cardinality="required"))
sp.requirements.append(ids.Property(propertySet="Pset_WallCommon", baseName="FireRating", dataType="IFCLABEL", cardinality="required"))
s.specifications.append(sp)

sp = spec("Structural elements have materials", "Walls, slabs, columns and beams have a material.",
          "Assign a material layer set or profile set to the type.")
sp.applicability.append(ids.Entity(name=ids.Restriction(options={"enumeration": ["IFCWALL", "IFCSLAB", "IFCCOLUMN", "IFCBEAM"]})))
sp.requirements.append(ids.Material(cardinality="required"))
s.specifications.append(sp)

sp = spec("Elements are classified with Uniclass", "Walls, slabs, columns, beams, doors and windows carry a Uniclass reference.",
          "Classify the type with a Uniclass EF code.")
sp.applicability.append(ids.Entity(name=ids.Restriction(options={"enumeration": ["IFCWALL", "IFCSLAB", "IFCCOLUMN", "IFCBEAM", "IFCDOOR", "IFCWINDOW"]})))
sp.requirements.append(ids.Classification(system="Uniclass", cardinality="required"))
s.specifications.append(sp)

sp = spec("Spaces are numbered and named", "Space numbers follow storey.room, such as 1.01, and every space has a name.",
          "Name is the number; LongName is the room name.")
sp.applicability.append(ids.Entity(name="IFCSPACE"))
sp.requirements.append(ids.Attribute(name="Name", value=ids.Restriction(options={"pattern": r"[0-9]\.[0-9]{2}"}, base="string"), cardinality="required"))
sp.requirements.append(ids.Attribute(name="LongName", cardinality="required"))
s.specifications.append(sp)

sp = spec("External walls have handover data", "External walls carry the office's KMU_Handover set, complete.",
          "Use the KMU_Handover template, or the Bulk Property Editor with the right measure types.")
sp.applicability.append(ids.Entity(name="IFCWALL"))
sp.applicability.append(ids.Property(propertySet="Pset_WallCommon", baseName="IsExternal", value="TRUE", dataType="IFCBOOLEAN"))
sp.requirements.append(ids.Property(propertySet="KMU_Handover", baseName="CostGroup", dataType="IFCLABEL", cardinality="required"))
sp.requirements.append(ids.Property(propertySet="KMU_Handover", baseName="Supplier", dataType="IFCLABEL", cardinality="required"))
sp.requirements.append(ids.Property(propertySet="KMU_Handover", baseName="Warranty", dataType="IFCCOUNTMEASURE", cardinality="required"))
s.specifications.append(sp)

s.to_xml(sys.argv[1])
print("written")
