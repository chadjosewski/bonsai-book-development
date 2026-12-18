"""Chapter 12: georeferencing to ETRS89 / UTM zone 32N."""
import ifcopenshell.api.georeference

CHECKPOINT = "12-georeferenced"


def build(model):
    ifcopenshell.api.georeference.add_georeferencing(model)
    metre = next(u for u in model.by_type("IfcSIUnit") if u.UnitType == "LENGTHUNIT")
    ifcopenshell.api.georeference.edit_georeferencing(
        model,
        projected_crs={"Name": "EPSG:25832", "Description": "ETRS89 / UTM zone 32N", "GeodeticDatum": "ETRS89",
                       "MapProjection": "UTM", "MapZone": "32N", "MapUnit": metre},
        coordinate_operation={"Eastings": 456500.0, "Northings": 5428500.0, "OrthogonalHeight": 115.0, "Scale": 1.0},
    )
    return model
