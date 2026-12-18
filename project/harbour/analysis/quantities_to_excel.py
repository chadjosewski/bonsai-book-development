"""Wall and slab quantities by type, from the SQLite database, as a spreadsheet (Chapter 91).

    python quantities_to_excel.py ARC-28.sqlite ARC-28-quantities.xlsx
"""
import sqlite3
import sys

import pandas as pd

db = sqlite3.connect(sys.argv[1])
# Every wall and slab with its type's name, through IfcRelDefinesByType.
elements = pd.read_sql("""
    SELECT e.ifc_id, e.ifc_class, t.Name AS type
    FROM id_map AS e
    JOIN IfcRelDefinesByType AS rel ON e.ifc_id IN (SELECT value FROM json_each(rel.RelatedObjects))
    JOIN (SELECT ifc_id, Name FROM IfcWallType UNION ALL SELECT ifc_id, Name FROM IfcSlabType) AS t
      ON t.ifc_id = rel.RelatingType
    WHERE e.ifc_class IN ('IfcWall', 'IfcSlab')""", db)
quantities = pd.read_sql("""
    SELECT ifc_id, name, CAST(value AS REAL) AS value FROM psets
    WHERE pset_name IN ('Qto_WallBaseQuantities', 'Qto_SlabBaseQuantities')
      AND name IN ('NetSideArea', 'NetArea', 'NetVolume')""", db)
wide = quantities.pivot_table(index="ifc_id", columns="name", values="value").reset_index()
table = elements.merge(wide, on="ifc_id", how="left")
table["area"] = table["NetSideArea"].fillna(table.get("NetArea"))
summary = (table.groupby(["ifc_class", "type"])
           .agg(count=("ifc_id", "count"), area_m2=("area", "sum"), volume_m3=("NetVolume", "sum"))
           .round(1).reset_index())
with pd.ExcelWriter(sys.argv[2]) as excel:
    summary.to_excel(excel, sheet_name="By type", index=False)
    table.drop(columns=["NetSideArea", "NetArea"], errors="ignore").to_excel(excel, sheet_name="Elements", index=False)
print(summary.to_string(index=False))
