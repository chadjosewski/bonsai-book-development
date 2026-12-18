# Chapter 81: record each space's window-to-floor ratio in a property set.
# Run in Blender's Text Editor with the reference model open in Bonsai.

import bonsai.tool as tool
import ifcopenshell.api.pset
import ifcopenshell.util.element as E

TARGET = 0.10  # the brief: windows at least 10% of the floor area

model = tool.Ifc.get()

spaces = model.by_type("IfcSpace")
for space in spaces:
    storey = E.get_aggregate(space)
    # Every window on the storey is counted for the space, so this only works
    # with one space per storey, as in the reference building.
    if sum(E.get_aggregate(other) == storey for other in spaces) > 1:
        print(f"{space.Name}: skipped, its storey has more than one space")
        continue
    windows = [e for e in E.get_contained(storey) if e.is_a("IfcWindow")]
    window_area = sum((w.OverallWidth or 0) * (w.OverallHeight or 0) for w in windows)
    floor_area = E.get_pset(space, "Qto_SpaceBaseQuantities", "NetFloorArea")
    if not floor_area or floor_area <= 0:
        print(f"{space.Name}: skipped, no floor area (run the quantity take-off)")
        continue
    ratio = window_area / floor_area

    pset = E.get_pset(space, "KMU_Daylight")
    if pset:
        pset = model.by_id(pset["id"])
    else:
        pset = ifcopenshell.api.pset.add_pset(model, product=space, name="KMU_Daylight")
    ifcopenshell.api.pset.edit_pset(
        model,
        pset=pset,
        properties={
            "WindowArea": round(window_area, 2),
            "WindowToFloorRatio": round(ratio, 3),
            "MeetsTarget": ratio >= TARGET,
        },
    )
    print(f"{space.Name} {space.LongName}: {window_area:.2f} m² of windows, {ratio:.1%}")

# Tell Bonsai's panels the data changed.
import bonsai.bim.handler
bonsai.bim.handler.refresh_ui_data()
