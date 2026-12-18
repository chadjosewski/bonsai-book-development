"""Chapter 35: costs. Euro as the project currency, then two cost plans grouped by DIN 276 cost
group. The first is built by hand: one item per cost group, a rate per unit, and the quantities
linked to the elements' own base quantities, so the estimate follows the model. The second is
imported from costs/design-estimate.csv, as Bonsai's Import Cost Schedule CSV does, and adds
columns and beams."""
import pathlib

import ifc5d.csv2ifc
import ifcopenshell.api.cost
import ifcopenshell.api.document
import ifcopenshell.api.unit
import ifcopenshell.util.selector

CHECKPOINT = "35-costs"

PROJECT = pathlib.Path(__file__).resolve().parents[2] / "kmu"
CSV = "costs/design-estimate.csv"
UPDATED = "2026-12-04T00:00:00"     # Bonsai stamps the time of the last change; fixed here

# DIN 276 group, name, rate in EUR, elements (IfcOpenShell selector), quantity to link
# (None: count the elements).
ITEMS = [
    ("330", "External walls", 420.0, 'IfcWall, type="EW-340"', "NetSideArea"),
    ("334", "External windows and doors", 1100.0, "IfcWindow + IfcDoor", None),
    ("351", "Floor structures", 190.0, "IfcSlab", "NetArea"),
    ("352", "Floor finishes", 75.0, 'IfcCovering, type="FL-80"', "NetArea"),
    ("363", "Roof coverings", 160.0, 'IfcCovering, type="RF-260"', "NetArea"),
]


def build(model):
    ifcopenshell.api.unit.assign_unit(model, units=[ifcopenshell.api.unit.add_monetary_unit(model, currency="EUR")])

    schedule = ifcopenshell.api.cost.add_cost_schedule(model, name="Design-stage estimate", predefined_type="COSTPLAN")
    root = ifcopenshell.api.cost.add_cost_item(model, cost_schedule=schedule)
    root.Identification, root.Name = "300", "Building construction"
    ifcopenshell.api.cost.add_cost_value(model, parent=root).Category = "*"     # the sum of its children
    for identification, name, rate, query, quantity in ITEMS:
        item = ifcopenshell.api.cost.add_cost_item(model, cost_item=root)
        item.Identification, item.Name = identification, name
        ifcopenshell.api.cost.add_cost_value(model, parent=item).AppliedValue = model.createIfcMonetaryMeasure(rate)
        products = sorted(ifcopenshell.util.selector.filter_elements(model, query), key=lambda e: e.id())
        ifcopenshell.api.cost.assign_cost_item_quantity(model, cost_item=item, products=products, prop_name=quantity or "")

    importer = ifc5d.csv2ifc.Csv2Ifc(str(PROJECT / CSV), model)
    importer.execute()
    imported = importer.cost_schedule
    imported.PredefinedType = "COSTPLAN"    # the import leaves it NOTDEFINED; the chapter sets it
    documents = next(d for d in model.by_type("IfcDocumentInformation") if d.Name == "BBIM_Cost_Documents")
    reference = ifcopenshell.api.document.add_reference(model, information=documents)
    reference.Location = CSV
    reference.Description = f"Cost Schedule ID: {imported.id()}"
    reference.Identification = "COST_SCHEDULE"

    for cost_schedule in (schedule, imported):
        cost_schedule.Status = "DRAFT"      # Bonsai's default for a new schedule
        cost_schedule.UpdateDate = UPDATED
    # CostQuantities is an ordered list but the API fills it from a Python set: fix the order.
    for item in model.by_type("IfcCostItem"):
        if item.CostQuantities:
            item.CostQuantities = sorted(item.CostQuantities, key=lambda q: q.id())
    return model
