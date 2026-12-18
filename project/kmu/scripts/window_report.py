# Chapter 81: list every window with its type, storey, size and thermal data.
# Run outside Blender:  python window_report.py 58-validated.ifc windows.csv

import csv
import sys

import ifcopenshell
import ifcopenshell.util.element as E

model = ifcopenshell.open(sys.argv[1])

with open(sys.argv[2], "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["Name", "Type", "Storey", "Width", "Height", "U-value", "GlobalId"])
    for window in model.by_type("IfcWindow"):
        window_type = E.get_type(window)
        storey = E.get_container(window)
        writer.writerow([
            window.Name,
            window_type.Name if window_type else "",
            storey.Name if storey else "",
            round(window.OverallWidth, 3),
            round(window.OverallHeight, 3),
            E.get_pset(window, "Pset_WindowCommon", "ThermalTransmittance"),
            window.GlobalId,
        ])

print(f"{len(model.by_type('IfcWindow'))} windows written to {sys.argv[2]}")
