"""What Building A's raft stands on (Chapter 94).

Reads the borehole model, the surveyor's terrain and the architecture model from the current
folder, and for each borehole prints its collar against the survey, and the stratum, the gravel
and the groundwater at the raft's underside.

    python founding.py      # beside GEO-01-boreholes.ifc, SIT-01-survey.ifc, ARC-28-sustainability.ifc

Licence: GPL-3.0-or-later.
"""
import numpy as np
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P

geo = ifcopenshell.open("GEO-01-boreholes.ifc")
survey = ifcopenshell.open("SIT-01-survey.ifc")
architecture = ifcopenshell.open("ARC-28-sustainability.ifc")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)


def mesh(element):
    geometry = ifcopenshell.geom.create_shape(settings, element).geometry
    return np.array(geometry.verts).reshape(-1, 3), np.array(geometry.faces).reshape(-1, 3)


terrain = mesh(next(e for e in survey.by_type("IfcGeographicElement") if e.PredefinedType == "TERRAIN"))


def ground_at(x, y):
    """The surveyed ground's height at (x, y): the triangle of the terrain under the point."""
    verts, faces = terrain
    for a, b, c in verts[faces]:
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
        l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
        if min(l1, l2, 1 - l1 - l2) >= -1e-9:
            return l1 * a[2] + l2 * b[2] + (1 - l1 - l2) * c[2]


raft = next(s for s in architecture.by_type("IfcSlab") if U.get_type(s) and U.get_type(s).Name == "RF-400")
raft_verts, _ = mesh(raft)
underside = raft_verts[:, 2].min()
print(f"Raft underside {underside:+.2f} m ({107.50 + underside:.2f} m NHN)")

for borehole in sorted(geo.by_type("IfcBorehole"), key=lambda b: b.Name):
    x, y, collar = P.get_local_placement(borehole.ObjectPlacement)[:3, 3]
    surveyed = ground_at(x, y)
    water = collar - U.get_pset(borehole, "Pset_BoreholeCommon", "GroundwaterDepth")
    strata = sorted(U.get_decomposition(borehole), key=lambda s: -P.get_local_placement(s.ObjectPlacement)[2, 3])
    at_raft = next((s for s in strata if P.get_local_placement(s.ObjectPlacement)[2, 3] <= underside), None)
    gravel = next(s for s in strata if s.Tag == "SAGR")
    gravel_top = P.get_local_placement(gravel.ObjectPlacement)[2, 3] + U.get_pset(gravel, "Qto_LinearStratumBaseQuantities", "Length")
    print(f"{borehole.Name}: collar {collar:+.2f}, survey {surveyed:+.2f} ({collar - surveyed:+.2f}); "
          f"water {water:+.2f}; at the raft's underside: {at_raft.Tag}, gravel from {gravel_top:+.2f} "
          f"({underside - gravel_top:+.2f}); water {water - underside:+.2f} above the underside")
