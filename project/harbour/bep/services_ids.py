"""Chapter 98: the design-stage requirements for the building-services models, proposed to the
consultants, and how their current models measure up.

    python bep/services_ids.py                  # writes ids/RHQ-EIR-services.ids
    python bep/services_ids.py --check          # and checks MEC, PLU and ELE against it

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

import ifcopenshell
from ifctester import ids

HERE = pathlib.Path(__file__).resolve().parent.parent
OUT = HERE / "ids" / "RHQ-EIR-services.ids"
SERVICES = ["IFCDUCTSEGMENT", "IFCDUCTFITTING", "IFCAIRTERMINAL", "IFCFAN", "IFCUNITARYEQUIPMENT",
            "IFCPIPESEGMENT", "IFCPIPEFITTING", "IFCSANITARYTERMINAL", "IFCFIRESUPPRESSIONTERMINAL",
            "IFCLIGHTFIXTURE", "IFCPROTECTIVEDEVICE", "IFCSOLARDEVICE", "IFCELECTRICDISTRIBUTIONBOARD",
            "IFCTRANSFORMER"]          # not cable trays: they carry many circuits and belong to none
SYSTEMS = ids.Restriction(options={"enumeration": ["IFCDISTRIBUTIONSYSTEM", "IFCDISTRIBUTIONCIRCUIT"]})
services = ids.Restriction(options={"enumeration": SERVICES})
spec_ids = ids.Ids(title="Rheinhafen Quarter: information requirements, building services, design stage (HOAI 3)",
                   author="coordination@kmu-architekten.example", version="0.1", date="2027-01-15",
                   description="Proposed to HTS and EPK for agreement; not yet in the register.")


def spec(name, applicability, requirements, description=None):
    s = ids.Specification(name=name, ifcVersion=["IFC4"], description=description)
    s.applicability.extend(applicability)
    s.requirements.extend(requirements)
    spec_ids.specifications.append(s)


spec("Services elements belong to a system", [ids.Entity(name=services)],
     [ids.PartOf(name=SYSTEMS, relation="IFCRELASSIGNSTOGROUP")],
     "So that every element can be traced to the system it serves, and schedules be made per system")
spec("Services elements are classified in Uniclass", [ids.Entity(name=services)],
     [ids.Classification(system="Uniclass")], "Products (Pr) or systems (Ss), on the type or the occurrence")
spec("Air terminals have a design air flow", [ids.Entity(name="IFCAIRTERMINAL")],
     [ids.Property(propertySet="Pset_AirTerminalOccurrence", baseName="AirFlowRate",
                   dataType="IFCVOLUMETRICFLOWRATEMEASURE")])
spec("Sanitary terminals have discharge units", [ids.Entity(name="IFCSANITARYTERMINAL")],
     [ids.Property(propertySet="KMU_Drainage", baseName="DischargeUnits", dataType="IFCREAL")],
     "DIN EN 12056-2 discharge units, for sizing the stacks")
spec("Light fixtures have a wattage", [ids.Entity(name="IFCLIGHTFIXTURE")],
     [ids.Property(propertySet="Pset_LightFixtureTypeCommon", baseName="TotalWattage", dataType="IFCPOWERMEASURE")])
spec("Equipment has a manufacturer and model", [ids.Entity(name=ids.Restriction(options={"enumeration": [
     "IFCFAN", "IFCUNITARYEQUIPMENT", "IFCTRANSFORMER", "IFCELECTRICDISTRIBUTIONBOARD"]}))],
     [ids.Property(propertySet="Pset_ManufacturerTypeInformation", baseName="Manufacturer", dataType="IFCLABEL"),
      ids.Property(propertySet="Pset_ManufacturerTypeInformation", baseName="ModelLabel", dataType="IFCLABEL")])
spec_ids.to_xml(str(OUT))
print("wrote", OUT.relative_to(HERE), f"({len(spec_ids.specifications)} specifications)")

if "--check" in sys.argv:
    models = {"MEC": "../harbour-mec/MEC-03-handover.ifc", "PLU": "../harbour-plu/PLU-03-systems.ifc",
              "ELE": "../harbour-ele/ELE-02-circuits.ifc"}
    checked = ids.open(str(OUT))
    print(f"{'Specification':<46}" + "".join(f"{k:>14}" for k in models))
    results = {}
    for key, path in models.items():
        checked.validate(ifcopenshell.open(HERE / path))
        results[key] = [(len(s.applicable_entities), len(s.failed_entities)) for s in checked.specifications]
    for i, s in enumerate(checked.specifications):
        cells = []
        for key in models:
            n, failed = results[key][i]
            cells.append("-" if n == 0 else ("ok" if failed == 0 else f"{failed}/{n} fail"))
        print(f"{s.name:<46}" + "".join(f"{c:>14}" for c in cells))
