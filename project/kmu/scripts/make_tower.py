"""A synthetic office tower for Chapter 93: large enough to feel, small enough to share.

    python scripts/make_tower.py large/kmu-tower.ifc [storeys]

Each storey is 36 x 24 m: a slab, four facade walls with window openings,
35 columns, 24 partitions and 192 desks. The desks share one type and one
mapped representation, as library furniture would. The south facade has
36 openings per storey, more than Bonsai's default void limit of 30.
"""
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.feature
import ifcopenshell.api.geometry
import ifcopenshell.api.material
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.type
import ifcopenshell.api.unit
import ifcopenshell.util.shape_builder

target = sys.argv[1]
storeys = int(sys.argv[2]) if len(sys.argv) > 2 else 20
height = 3.6

f = ifcopenshell.api.project.create_file(version="IFC4")
api = ifcopenshell.api
project = api.root.create_entity(f, ifc_class="IfcProject", name="KMU Tower")
api.unit.assign_unit(f, length={"is_metric": True, "raw": "METERS"})
model = api.context.add_context(f, context_type="Model")
body = api.context.add_context(
    f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model
)
builder = ifcopenshell.util.shape_builder.ShapeBuilder(f)

site = api.root.create_entity(f, ifc_class="IfcSite", name="Site")
building = api.root.create_entity(f, ifc_class="IfcBuilding", name="Tower")
api.aggregate.assign_object(f, products=[site], relating_object=project)
api.aggregate.assign_object(f, products=[building], relating_object=site)
for product in (site, building):
    api.geometry.edit_object_placement(f, product=product)

concrete = api.material.add_material(f, name="Concrete", category="concrete")
timber = api.material.add_material(f, name="Timber", category="wood")


def place(product, x, y, z, rotation=0.0):
    matrix = np.eye(4)
    c, s = np.cos(rotation), np.sin(rotation)
    matrix[:2, :2] = [[c, -s], [s, c]]
    matrix[:3, 3] = (x, y, z)
    api.geometry.edit_object_placement(f, product=product, matrix=matrix)


def box(product, x, y, z):
    item = builder.extrude(builder.rectangle(size=np.array([x, y])), magnitude=z)
    rep = builder.get_representation(body, [item])
    api.geometry.assign_representation(f, product=product, representation=rep)


desk_type = api.root.create_entity(f, ifc_class="IfcFurnitureType", name="DK-1600", predefined_type="DESK")
desk_rep = builder.get_representation(
    body, [builder.extrude(builder.rectangle(size=np.array([1.6, 0.8])), magnitude=0.75)]
)
api.geometry.assign_representation(f, product=desk_type, representation=desk_rep)
api.material.assign_material(f, products=[desk_type], material=timber)

for level in range(storeys):
    z = level * height
    storey = api.root.create_entity(f, ifc_class="IfcBuildingStorey", name=f"Level {level:02d}")
    storey.Elevation = z
    api.aggregate.assign_object(f, products=[storey], relating_object=building)
    place(storey, 0, 0, z)
    contents = []

    slab = api.root.create_entity(f, ifc_class="IfcSlab", name="Floor slab", predefined_type="FLOOR")
    place(slab, 0, 0, z - 0.25)
    box(slab, 36, 24, 0.25)
    contents.append(slab)

    # Facade walls: (start x, start y, length, rotation, openings)
    for name, x, y, length, rotation, count in (
        ("South facade", 0, 0, 36, 0, 36),
        ("East facade", 36, 0, 24, np.pi / 2, 12),
        ("North facade", 36, 24, 36, np.pi, 18),
        ("West facade", 0, 24, 24, -np.pi / 2, 12),
    ):
        wall = api.root.create_entity(f, ifc_class="IfcWall", name=name)
        place(wall, x, y, z, rotation)
        box(wall, length, 0.3, height - 0.25)
        api.material.assign_material(f, products=[wall], material=concrete)
        step = length / count
        # Window width: 1.2 m, narrowed where the windows are closer together,
        # so that neighbouring openings never overlap or run past the wall's ends.
        width = min(1.2, 0.6 * step)
        for i in range(count):
            opening = api.root.create_entity(f, ifc_class="IfcOpeningElement")
            local = np.array([step * (i + 0.5) - width / 2, -0.1, 0.9])
            matrix = np.eye(4)
            c, s = np.cos(rotation), np.sin(rotation)
            matrix[:2, :2] = [[c, -s], [s, c]]
            matrix[:3, 3] = np.array([x, y, z]) + matrix[:3, :3] @ local
            api.geometry.edit_object_placement(f, product=opening, matrix=matrix)
            box(opening, width, 0.5, 1.5)
            api.feature.add_feature(f, feature=opening, element=wall)
        contents.append(wall)

    for cx in range(7):
        for cy in range(5):
            column = api.root.create_entity(f, ifc_class="IfcColumn", name="Column")
            place(column, 3 + cx * 5 - 0.2, 2 + cy * 5 - 0.2, z)
            box(column, 0.4, 0.4, height - 0.25)
            contents.append(column)

    for i in range(24):
        partition = api.root.create_entity(f, ifc_class="IfcWall", name="Partition")
        place(partition, 1.5 * i + 0.5, 12.5, z)
        box(partition, 0.1, 6, height - 0.25)
        contents.append(partition)

    for i in range(192):
        desk = api.root.create_entity(f, ifc_class="IfcFurniture", name=f"Desk {level:02d}-{i + 1:03d}")
        api.type.assign_type(f, related_objects=[desk], relating_type=desk_type)
        place(desk, 1 + (i % 16) * 2.1, 1.5 + (i // 16) * 1.8, z)
        contents.append(desk)

    api.spatial.assign_container(f, products=contents, relating_structure=storey)

f.write(target)
print(target, storeys, "storeys,", len(f.by_type("IfcElement")), "elements")
