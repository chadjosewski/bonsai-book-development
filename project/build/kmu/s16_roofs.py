"""Chapter 16: the flat roof. A roof slab of the SL-220 type in the Roof storey, hung below
+10.400 with PredefinedType ROOF, and the Level 2 walls stopped under it."""
from common import by_name
from s15_slabs import extend_to_underside, make_slab

CHECKPOINT = "16-roofs"


def build(model):
    slab_type = by_name(model, "IfcSlabType", "SL-220")
    roof = make_slab(model, by_name(model, "IfcBuildingStorey", "Roof"), slab_type, "ROOF", 18.0,
                     [(0, 0), (0, 12), (-18, 12), (-18, 0)])
    extend_to_underside(model, "Level 2", "Roof", roof)
    return model
