"""ARC, step 1: the project as KMU Architekten set it up (BRIEF.md §§ 2, 3, 5, 9).

IFC4 in metres; georeferenced to EPSG:25832 with grid A/1 at the project origin and the grid
turned 2.3° from the map's north; the site, Building A with its eight storeys and Building B (the
warehouse) with its two; Building A's grid; and every type in § 5 with its materials. Part 7's
first chapter (44) makes the same in Bonsai.

Licence: GPL-3.0-or-later.
"""
import math

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.attribute
import ifcopenshell.api.georeference
import ifcopenshell.api.grid
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.unit
import numpy as np

import definitions as D
import kit

CHECKPOINT = "ARC-01-setup"
GRID_EXTENSION = 2.0   # as Bonsai's Add Grids draws them (Chapter 44)


def build(model=None):
    model = ifcopenshell.api.project.create_file(version=D.SCHEMA)
    model.header.file_description.description = (f"ViewDefinition [{D.MVD}]",)
    project = ifcopenshell.api.root.create_entity(model, ifc_class="IfcProject", name=D.PROJECT)
    ifcopenshell.api.attribute.edit_attributes(model, product=project, attributes={
        "LongName": "Rheinhafen Quarter, Karlsruhe: architecture", "Phase": "Design"})
    ifcopenshell.api.unit.assign_unit(model, units=[
        ifcopenshell.api.unit.add_si_unit(model, unit_type="LENGTHUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="AREAUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="VOLUMEUNIT"),
    ])
    kit.contexts(model)
    _georeference(model)

    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Rheinhafen Quarter")
    site.RefElevation = D.ORIGIN[2]
    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    kit.place(model, site)

    for name, long_name, origin, storeys in [
        ("Building A", "New block", (0.0, 0.0), D.STOREYS_A),
        ("Building B", "Warehouse", D.ORIGIN_B, D.STOREYS_B),
    ]:
        building = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuilding", name=name)
        building.LongName = long_name
        building.ElevationOfRefHeight = D.ORIGIN[2]
        ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
        kit.place(model, building, *origin)
        for spec in storeys:
            storey = ifcopenshell.api.root.create_entity(model, ifc_class="IfcBuildingStorey", name=spec.name)
            storey.Elevation = spec.elevation
            storey.Description = spec.use
            ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)
            kit.place(model, storey, origin[0], origin[1], spec.elevation)

    _grid(model)
    made = kit.materials(model)
    for spec in D.TYPES:
        if spec.step == 1:                  # later steps add their own (LD-250 in step 4)
            kit.make_type(model, spec, made)
    return model


def _georeference(model):
    ifcopenshell.api.georeference.add_georeferencing(model)
    metre = next(u for u in model.by_type("IfcSIUnit") if u.UnitType == "LENGTHUNIT")
    abscissa, ordinate = D.map_x_axis()
    ifcopenshell.api.georeference.edit_georeferencing(
        model,
        projected_crs={"Name": D.CRS, "Description": "ETRS89 / UTM zone 32N", "GeodeticDatum": "ETRS89",
                       "VerticalDatum": "DHHN2016", "MapProjection": "UTM", "MapZone": "32N", "MapUnit": metre},
        coordinate_operation={"Eastings": D.ORIGIN[0], "Northings": D.ORIGIN[1], "OrthogonalHeight": D.ORIGIN[2],
                              "XAxisAbscissa": abscissa, "XAxisOrdinate": ordinate, "Scale": 1.0},
    )
    # True north in project coordinates: the grid (+y) is 1.80° east of true north, so true
    # north is +y turned 1.80° anticlockwise.
    angle = math.radians(D.TRUE_NORTH)
    ifcopenshell.api.georeference.edit_true_north(model, true_north=(-math.sin(angle), math.cos(angle)))


def _grid(model):
    grid = ifcopenshell.api.root.create_entity(model, ifc_class="IfcGrid", name="Grid A")
    kit.place(model, grid)
    ifcopenshell.api.spatial.assign_container(model, products=[grid],
                                              relating_structure=kit.storey(model, "Ground floor"))
    e = GRID_EXTENSION
    x_min, x_max = min(D.GRID_X.values()) - e, max(D.GRID_X.values()) + e
    y_min = min(D.GRID_Y.values()) - e
    # Chapter 44 adds the grid with Add Grids at an even 6.0 m and then moves C and D 1.2 m south,
    # so the number axes keep the length Add Grids gave them: to 2.0 m past an even D at 18.0.
    y_max = 6.0 * (len(D.GRID_Y) - 1) + e
    for tag, y in D.GRID_Y.items():
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="UAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x_min, y, 0.0]), p2=np.array([x_max, y, 0.0]),
                                                grid_axis=axis)
    for tag, x in D.GRID_X.items():
        axis = ifcopenshell.api.grid.create_grid_axis(model, axis_tag=tag, uvw_axes="VAxes", grid=grid)
        ifcopenshell.api.grid.create_axis_curve(model, p1=np.array([x, y_min, 0.0]), p2=np.array([x, y_max, 0.0]),
                                                grid_axis=axis)
