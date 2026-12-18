"""Added, deleted and changed elements between two issues, counted by kind (Chapter 72).

    python diff_summary.py OLD.ifc NEW.ifc ["IfcDoor, IfcFurniture"]

Licence: GPL-3.0-or-later.
"""
import re
import sys
from collections import Counter
import ifcopenshell
from ifcdiff import IfcDiff

old, new = ifcopenshell.open(sys.argv[1]), ifcopenshell.open(sys.argv[2])
def label(e):
    return f"{e.is_a()} " + re.sub(r"[\d.\-]+[a-z]?$", "…", e.Name or "")

query = sys.argv[3] if len(sys.argv) > 3 else "IfcElement"
diff = IfcDiff(old, new, ["attributes", "type", "container", "property"], filter_elements=query)
diff.diff()

print(f"\nAdded: {len(diff.added_elements)}")
for name, n in Counter(label(new.by_guid(g)) for g in diff.added_elements).most_common():
    print(f"  {n} x {name}")
print(f"Deleted: {len(diff.deleted_elements)}")
for name, n in Counter(label(old.by_guid(g)) for g in diff.deleted_elements).most_common():
    print(f"  {n} x {name}")
print(f"Changed: {len(diff.change_register)}")
changes = Counter()
for guid, change in diff.change_register.items():
    element = new.by_guid(guid)
    for key, value in change.items():
        if key == "properties_changed" and isinstance(value, dict):
            for path, values in value.get("values_changed", {}).items():
                prop = path.replace("root['", "").replace("']['", ".").rstrip("']")
                changes[f"{element.is_a()}: {prop} {values['old_value']} → {values['new_value']}"] += 1
            for kind in value.keys() - {"values_changed"}:
                changes[f"{element.is_a()}: properties {kind.replace('_', ' ')}"] += 1
        else:
            changes[f"{element.is_a()}: {key}"] += 1
for what, n in changes.most_common():
    print(f"  {n} x {what}")
