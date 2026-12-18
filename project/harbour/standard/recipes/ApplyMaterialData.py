"""KMU office recipe: material data from the office's table (Chapter 89).

Licence: GPL-3.0-or-later.
"""
import csv
from logging import Logger

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.util.element
import ifcpatch

SETS = {"ThermalConductivity": "Pset_MaterialThermal", "MassDensity": "Pset_MaterialCommon", "GWP_A1A3": "KMU_Carbon"}


class Patcher(ifcpatch.BasePatcher):
    def __init__(self, file: ifcopenshell.file, logger: Logger, table: str = "materials.csv",
                 overwrite: bool = False):
        """Fill in each material's thermal, density and carbon data from the office's table.

        Matches materials by name. Values already in the model are kept unless Overwrite is
        ticked. Materials the table doesn't know are listed in the log, so they can be added.

        :param table: The office's material table, a CSV file with the columns Material,
            ThermalConductivity (W/(m·K)), MassDensity (kg/m³) and GWP_A1A3 (kg CO2e/kg).
        :param overwrite: Replace values the model already has.
        """
        super().__init__(file, logger)
        self.table = table
        self.overwrite = overwrite in (True, "True", "true", "1")

    def patch(self) -> None:
        with open(self.table, newline="", encoding="utf-8") as stream:
            rows = {row["Material"]: row for row in csv.DictReader(stream)}
        filled, unknown = 0, []
        for material in self.file.by_type("IfcMaterial"):
            row = rows.get(material.Name)
            if row is None:
                unknown.append(material.Name)
                continue
            for column, set_name in SETS.items():
                current = ifcopenshell.util.element.get_pset(material, set_name)
                if current and current.get(column) is not None and not self.overwrite:
                    continue
                pset = self.file.by_id(current["id"]) if current else ifcopenshell.api.pset.add_pset(
                    self.file, product=material, name=set_name)
                ifcopenshell.api.pset.edit_pset(self.file, pset=pset, properties={column: float(row[column])})
                filled += 1
        self.logger.info("%d values filled in on %d materials", filled, len(self.file.by_type("IfcMaterial")))
        for name in sorted(unknown):
            self.logger.warning("Not in the table: %s", name)
