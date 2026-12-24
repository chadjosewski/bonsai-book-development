"""Reconcile the ARC-08 survey, ARC-26 tender and ARC-28 material and programme data.

Run from any directory. Add --check to compare with the supplied CSVs without writing.
Licence: GPL-3.0-or-later.
"""
import argparse
from collections import Counter
import csv
import io
import math
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom as geom
import ifcopenshell.util.cost as cost
import ifcopenshell.util.element as element
import ifcopenshell.util.placement as placement
import ifcopenshell.util.sequence as sequence
import ifcopenshell.util.shape as shape

FOLDER = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def phase(window):
    common = "Pset_DoorCommon" if window.is_a("IfcDoor") else "Pset_WindowCommon"
    value = element.get_pset(window, common, "Status")
    if isinstance(value, list):
        require(len(value) == 1, f"Ambiguous phase for {window.GlobalId}")
        return value[0]
    return value


def occurrences(model):
    """Identify the priced population by GlobalId, including the unphased Building A windows."""
    item, = [i for i in model.by_type("IfcCostItem") if i.Identification == "334"]
    assigned = [w for rel in item.Controls for w in rel.RelatedObjects]
    counted = set(assigned)
    eligible = {w for w in model.by_type("IfcWindow") if phase(w) != "DEMOLISH"}
    # A balcony door takes a French window's place and its rate.
    eligible |= {d for d in model.by_type("IfcDoor") if element.get_type(d) and element.get_type(d).Name == "D-135-250"}
    require(counted == eligible and len(counted) == cost.get_total_quantity(item) == 134, "KG 334 selection")
    require(len(assigned) == len({w.GlobalId for w in assigned}), "Duplicate KG 334 assignment")
    doors, = [i for i in model.by_type("IfcCostItem") if i.Identification == "344"]
    require(not counted & {d for rel in doors.Controls for d in rel.RelatedObjects}, "Priced in both 334 and 344")
    rate = cost.calculate_applied_value(item, item.CostValues[0])
    require(rate == 1450, "Historical window rate")
    rows = [["GlobalId", "Tag", "Building", "Storey", "Type", "Status", "Rate_EUR"]]
    for window in sorted(counted, key=lambda w: w.GlobalId):
        storey = element.get_container(window)
        building = element.get_aggregate(storey)
        status = phase(window) or "UNPHASED"
        rows.append([window.GlobalId, window.Tag, building.Name, storey.Name, element.get_type(window).Name,
                     status, f"{rate:.2f}"])
    return rows


def prices(model, replacements, details):
    rows = [["Building", "Status", "Type", "Count", "Rate_EUR", "Amount_EUR"]]
    groups = Counter((b, status, kind, rate) for _, _, b, _, kind, status, rate in details[1:])
    for (building, status, kind, rate), number in sorted(groups.items()):
        rows.append([building.removeprefix("Building "), status, kind, number, rate, f"{number * float(rate):.2f}"])
    priced_new = {row[0] for row in details[1:] if row[5] == "NEW"}
    require(priced_new == {w.GlobalId for w in replacements}, "Replacement window selection")
    schedules = model.by_type("IfcWorkSchedule")
    require(len(schedules) == 2, "Expect the tender and contractor programmes")
    for schedule in schedules:
        tasks = sequence.get_root_tasks(schedule)
        task, = [t for t in tasks if t.Name == "Building B arched steel windows"]
        require(set(sequence.get_task_outputs(task)) == replacements, schedule.Name)
        require(sum(len(sequence.get_task_outputs(t)) for t in tasks) == 724, schedule.Name)
    return rows


def parts(kind):
    mapping, = [m for m in kind.RepresentationMaps
                if m.MappedRepresentation.ContextOfItems.TargetView == "MODEL_VIEW"]
    return {a.Name: a.ShapeRepresentations[0].Items for a in mapping.HasShapeAspects}


def reconcile(survey, model):
    originals = [w for w in survey.by_type("IfcWindow") if (w.Name or "").startswith("Warehouse window ")]
    require(len(originals) == 36, "Expected 36 original windows")
    openings = {o.GlobalId: o for o in model.by_type("IfcOpeningElement")}
    portal, = [o for o in openings.values() if o.Name == "Bridge door, warehouse opening"]
    rows = [["Host", "SurveyOpeningId", "RemovedWindowId", "Outcome", "CurrentOpeningId", "NewWindowId",
             "ReplacementType", "Width_m", "Height_m", "Opening_m2", "Pane_m2", "ClearGlass_m2"]]
    replacements, outgoing = set(), set()
    for old in sorted(originals, key=lambda w: w.Name):
        removed = model.by_guid(old.GlobalId)
        require(phase(old) == "EXISTING" and phase(removed) == "DEMOLISH" and not removed.FillsVoids, old.Name)
        outgoing.add(removed)
        original = old.FillsVoids[0].RelatingOpeningElement
        host = original.VoidsElements[0].RelatingBuildingElement
        row = [host.Name, original.GlobalId, old.GlobalId]
        if host.Name == "Warehouse wall west first floor":
            require(original.GlobalId not in openings and len(portal.HasFillings) == 1
                    and portal.HasFillings[0].RelatedBuildingElement.is_a("IfcDoor"), "Portal replaces old cut")
            require(portal.VoidsElements[0].RelatingBuildingElement.GlobalId == host.GlobalId, "Portal host")
            rows.append(row + ["Portal", portal.GlobalId] + [""] * 7)
            continue
        opening = openings[original.GlobalId]
        require(opening.VoidsElements[0].RelatingBuildingElement.GlobalId == host.GlobalId, host.Name)
        filling, = opening.HasFillings
        new = filling.RelatedBuildingElement
        kind = element.get_type(new)
        require(phase(new) == "NEW" and new not in replacements, new.Name)
        require(kind.Name == element.get_type(old).Name.replace("W-EX-", "W-ST-"), new.Name)
        replacements.add(new)
        here = placement.get_local_placement(new.ObjectPlacement)
        require(abs(here - placement.get_local_placement(old.ObjectPlacement)).max() < 1e-6, new.Name)
        w, h = new.OverallWidth, new.OverallHeight
        area = w * (h - w / 2) + math.pi * w ** 2 / 8
        q = element.get_pset(new, "Qto_WindowBaseQuantities")
        require(all(math.isclose(q[k], v, abs_tol=1e-5) for k, v in
                    [("Width", w), ("Height", h), ("Area", area)]), new.Name)
        pieces = parts(kind)
        pane, = pieces["Glazing"]
        # The pane is concentric with the opening. Extract the inset from the pane profile.
        inset = pane.SweptArea.OuterCurve.Points.CoordList[0][0]
        glass = (w - 2 * inset) * (h - w / 2 - inset) + math.pi * (w / 2 - inset)**2 / 2
        _, *muntins = pieces["Framing"]
        bars = sum(shape.get_volume(geom.create_shape(geom.settings(), part)) / part.Depth
                   for part in muntins)
        rows.append(row + ["Retained", opening.GlobalId, new.GlobalId, kind.Name, f"{w:.2f}", f"{h:.2f}",
                           f"{area:.6f}", f"{glass:.6f}", f"{glass - bars:.6f}"])
    require(len(replacements) == 35 and len(outgoing) == 36, "Expected 35 replacements and one portal")
    return rows, replacements, outgoing


def entrances(survey, model):
    """Trace each original timber pair through one retained opening to a single, unpriced set."""
    rows = [["Side", "OpeningId", "RemovedDoorId", "NewDoorId", "Mark", "Type", "Width_m", "Height_m",
             "Pricing"]]
    items = [item for item in model.by_type("IfcCostItem") if item.Identification in ("334", "344")]
    charged = {obj for item in items for rel in item.Controls for obj in rel.RelatedObjects}
    for side, mark in [("south", "B00-D001"), ("north", "B00-D002")]:
        old, = [d for d in survey.by_type("IfcDoor") if d.Name == "Warehouse loading door " + side]
        removed = model.by_guid(old.GlobalId)
        original = old.FillsVoids[0].RelatingOpeningElement
        opening = model.by_guid(original.GlobalId)
        filling, = opening.HasFillings
        new = filling.RelatedBuildingElement
        require(phase(old) == "EXISTING" and phase(removed) == "DEMOLISH" and not removed.FillsVoids, side)
        require(new.Tag == mark and phase(new) == "NEW" and element.get_type(new).Name == "D-360-315", side)
        require(new not in charged and removed not in charged, "Check the specialist door allowance")
        for schedule in model.by_type("IfcWorkSchedule"):
            tasks = {t.Name: t for t in sequence.get_root_tasks(schedule)}
            for door, task in [(removed, "strip-out and demolition"), (new, "fit-out")]:
                require(door in sequence.get_task_outputs(tasks["Building B " + task]), schedule.Name)
        rows.append([side, opening.GlobalId, old.GlobalId, new.GlobalId, mark, element.get_type(new).Name,
                     f"{new.OverallWidth:.2f}", f"{new.OverallHeight:.2f}", "Supplier quote pending"])
    return rows


def ledger(windows):
    rows = [["Status", "Type", "Count", "Material", "ModelVolume_m3", "Density_kg_m3", "GWP_A1A3_kgCO2e_kg"]]
    occurrences = Counter((phase(w), element.get_type(w)) for w in windows)
    for (status, kind), count in sorted(occurrences.items(), key=lambda k: (k[0][0], k[0][1].Name)):
        materials = {c.Name: c.Material for c in element.get_material(kind).MaterialConstituents}
        components = parts(kind)
        require(set(materials) == set(components) == {"Framing", "Glazing"}, kind.Name)
        for label in ("Glazing", "Framing"):
            mat = materials[label]
            volume = sum(shape.get_volume(geom.create_shape(geom.settings(), item)) for item in components[label])
            density = element.get_pset(mat, "Pset_MaterialCommon", "MassDensity")
            gwp = element.get_pset(mat, "KMU_Carbon", "GWP_A1A3")
            require(volume > 0 and density and gwp, mat.Name)
            rows.append([status, kind.Name, count, mat.Name, f"{volume * count:.4f}", density, gwp])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail for inconsistent IFCs or stale CSVs")
    args = parser.parse_args()
    survey = ifcopenshell.open(FOLDER.parent / "ARC-08-warehouse-existing.ifc")
    model = ifcopenshell.open(FOLDER.parent / "ARC-28-sustainability.ifc")
    rows, new, removed = reconcile(survey, model)
    details = occurrences(ifcopenshell.open(FOLDER.parent / "ARC-26-costs.ifc"))
    require(details == occurrences(model), "KG 334 changed between ARC-26 and ARC-28")
    plans = {"warehouse-entrances.csv": entrances(survey, model),
             "warehouse-windows.csv": rows, "KG334-occurrences.csv": details,
             "KG334-windows.csv": prices(model, new, details),
             "warehouse-materials.csv": ledger(new | removed)}
    for name, data in plans.items():
        buffer = io.StringIO()
        csv.writer(buffer, lineterminator="\n").writerows(data)
        path = FOLDER / name
        if args.check:
            require(path.read_text(encoding="utf-8") == buffer.getvalue(), f"Stale schedule: {path}")
        else:
            path.write_text(buffer.getvalue(), encoding="utf-8", newline="\n")
        print(f"{name}: {len(data) - 1} rows")
    totals = [sum(float(row[col] or 0) for row in rows[1:]) for col in (-3, -2, -1)]
    print("35 replacements, m²: opening %.2f, pane %.2f, clear glass %.2f" % tuple(totals))


if __name__ == "__main__":
    main()
