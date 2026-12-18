"""Write an IFC model to an SQLite database, with a property table of its own (Chapter 91).

    python to_sqlite.py ARC-28-sustainability.ifc ARC-28.sqlite
"""
import json
import sqlite3
import sys

import ifcopenshell
import ifcopenshell.util.element as U
import ifcpatch

source, target = sys.argv[1], sys.argv[2]
model = ifcopenshell.open(source)
# SQLite, then host, username, password (unused for SQLite), the database file, full_schema,
# is_strict, should_expand, should_get_inverses, should_get_psets (off: E-36), should_get_geometry
ifcpatch.execute({"input": source, "file": model, "recipe": "Ifc2Sql",
                  "arguments": ["SQLite", "", "", "", target, False, False, False, True, False, False]})

# The psets table, written here: complex, table and bounded properties as JSON.
db = sqlite3.connect(target)
db.execute("CREATE TABLE psets (ifc_id INTEGER, pset_name TEXT, name TEXT, value TEXT)")
rows = []
for element in model.by_type("IfcObjectDefinition"):
    for pset, properties in U.get_psets(element).items():
        for name, value in properties.items():
            if name != "id":
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, default=str)
                rows.append((element.id(), pset, name, value))
db.executemany("INSERT INTO psets VALUES (?, ?, ?, ?)", rows)
db.commit()
print(len(rows), "property values")
