"""Chapter 34: quantities. Quantity take-off with the IFC4 base quantity rules on the building
elements: walls, slabs, columns, the beam, the door and the railing. It recalculates what Bonsai
already stored and adds weights (volume × the material's MassDensity from Chapter 24) and the
door's and railing's quantities, which nothing had calculated yet. Opening the cost tools also
creates Bonsai's internal BBIM_Cost_Documents document."""
import ifc5d.qto
import ifcopenshell.api.document
import ifcopenshell.api.pset
import ifcopenshell.geom
import ifcopenshell.util.shape as shape

CHECKPOINT = "34-quantities"

CLASSES = ("IfcWall", "IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcRailing")


def build(model):
    products = sorted((e for c in CLASSES for e in model.by_type(c)), key=lambda e: e.id())
    results = ifc5d.qto.quantify(model, products, ifc5d.qto.rules["IFC4QtoBaseQuantities"])
    ordered = {e: {q: dict(sorted(v.items())) for q, v in sorted(results[e].items())}
               for e in sorted(results, key=lambda e: e.id())}
    ifc5d.qto.edit_qtos(model, ordered)

    # ifc5d's IfcOpenShell calculator has no door or railing quantities; Bonsai's Blender
    # calculator does. The same definitions from the element's shape:
    settings = ifcopenshell.geom.settings()
    for door in sorted(model.by_type("IfcDoor"), key=lambda e: e.id()):
        g = ifcopenshell.geom.create_shape(settings, door).geometry
        width, height = shape.get_x(g), shape.get_z(g)
        _qto(model, door, "Qto_DoorBaseQuantities", {"Area": shape.get_side_area(g, "Y"), "Height": height,
                                                     "Perimeter": 2 * (width + height), "Width": width})
    for railing in sorted(model.by_type("IfcRailing"), key=lambda e: e.id()):
        g = ifcopenshell.geom.create_shape(settings, railing).geometry
        _qto(model, railing, "Qto_RailingBaseQuantities", {"Length": max(shape.get_x(g), shape.get_y(g))})

    document = ifcopenshell.api.document.add_information(model)
    ifcopenshell.api.document.edit_information(model, information=document, attributes={
        "Identification": "X", "Name": "BBIM_Cost_Documents",
        "Description": "Bonsai internal document containing references to cost CSV files"})
    return model


def _qto(model, element, name, quantities):
    qto = ifcopenshell.api.pset.add_qto(model, product=element, name=name)
    ifcopenshell.api.pset.edit_qto(model, qto=qto, properties={k: float(v) for k, v in sorted(quantities.items())})
