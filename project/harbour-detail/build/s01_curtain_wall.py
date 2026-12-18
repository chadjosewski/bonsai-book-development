"""DET-01: one module of Building A's curtain wall at the Level 1 slab edge (Chapters 106 and 108).

The south façade's seventh module from the west, x 9.15 to 10.50, from 3.20 to 6.20 m: two
mullions and two transoms in their real aluminium sections, the triple glazing above and below, the
spandrel at the slab edge, the slab, the fire stop, and the brackets that carry the mullions. The slab
is the brief's SL-250, 250 mm of concrete to the finished floor (Chapter 108 found a 230 mm slab under
70 mm of screed here, 50 mm deeper than the building; the brief's type won).

The curtain wall's depth is the brief's 200 mm, outer face on grid A (y 0), inner face at y 0.20,
where the brief stops the slab (BRIEF.md § 6). At this scale the slab's edge is 20 mm further in,
for the fire stop: a detail decision the 1:100 model doesn't need. From outside in:

    y 0.000–0.015  cover cap, 60 × 15, rounded r 4: the only part seen from outside
    y 0.015–0.023  pressure plate, 50 × 8
    y 0.025–0.065  glazing, 40 mm (6 / 12 / 4 / 14 / 4, low-e, argon), in EPDM gaskets
    y 0.065–0.200  mullion, 60 × 135 extruded box with two chambers and a screw port

Licence: GPL-3.0-or-later.
"""
from detail import Detail  # first: it puts the harbour's build on the path

import definitions as D  # noqa: E402

CHECKPOINT = "DET-01-curtain-wall"
X0 = 1.05 + 6 * D.CURTAIN_WALL_MODULE            # the module's west mullion centre
X1 = X0 + D.CURTAIN_WALL_MODULE                  # its east mullion centre
Z0, Z1 = 3.20, 6.20
FFL = 4.50                                       # Level 1
SLAB = 0.25
SPANDREL = (FFL - SLAB - 0.35, FFL + 0.45)       # the opaque band: hides the slab and its build-up

MULLION_OUTER = [(-0.030, 0.065), (0.030, 0.065), (0.030, 0.200), (-0.030, 0.200)]
MULLION_VOIDS = [   # two chambers, 2.5 mm walls, a 3 mm web, and a screw port behind the glazing line
    [(-0.0275, 0.0675), (0.0275, 0.0675), (0.0275, 0.1315), (-0.0275, 0.1315)],
    [(-0.0275, 0.1345), (0.0275, 0.1345), (0.0275, 0.1975), (-0.0275, 0.1975)],
]


def build(model=None):
    d = Detail("Detail DET-01: curtain wall at the Level 1 slab edge", "Building A", "Level 1", FFL)
    alu = d.material("Aluminium, anodised", "aluminium", (0.42, 0.43, 0.44), specular=0.6)
    glass = d.material("Glass", "glass", (0.55, 0.68, 0.72), transparency=0.85, specular=0.9)
    enamel = d.material("Glass, enamelled", "glass", (0.20, 0.23, 0.25), specular=0.7)
    concrete = d.material("Concrete", "concrete", (0.62, 0.62, 0.60))
    wool = d.material("Mineral wool", "insulation", (0.80, 0.72, 0.45))
    epdm = d.material("EPDM", "rubber", (0.08, 0.08, 0.08))
    steel = d.material("Steel, galvanised", "steel", (0.55, 0.57, 0.58), specular=0.5)

    mullion = d.profile("MU-60x200 mullion", MULLION_OUTER, MULLION_VOIDS)
    cap = d.rounded("MU-60x200 cover cap", 0.060, 0.015, 0.004, (0.0, 0.0075))
    plate = d.model.createIfcRectangleProfileDef("AREA", "MU-60x200 pressure plate", d.model.createIfcAxis2Placement2D(
        d.model.createIfcCartesianPoint([0.0, 0.019])), 0.050, 0.008)
    gasket = d.model.createIfcRectangleProfileDef("AREA", "Gasket 10 x 6", d.model.createIfcAxis2Placement2D(
        d.model.createIfcCartesianPoint([0.0, 0.0])), 0.010, 0.006)

    # Mullions: vertical, the profile in plan (x along the façade, y into the building).
    for i, x in enumerate((X0, X1), start=1):
        e = d.element("IfcMember", f"Mullion {i}", "MULLION", "MU-60x200", alu)
        items = [d.extrude(p, (x, 0, Z0), (0, 0, 1), (1, 0, 0), Z1 - Z0) for p in (mullion, cap, plate)]
        d.represent(e, items)
        d.pset(e, "Pset_MemberCommon", {"Reference": "MU-60x200", "IsExternal": True, "LoadBearing": False})
    # Two transoms, at the spandrel's bottom and top: the same section turned to run along x, its
    # profile in the YZ plane (the placement's x is down, so the profile's y stays +y, inwards).
    for name, z in (("Transom below the spandrel", SPANDREL[0]), ("Transom above the spandrel", SPANDREL[1])):
        t = d.element("IfcMember", name, "MULLION", "MU-60x200", alu)
        d.represent(t, [d.extrude(p, (X0 + 0.030, 0, z), (1, 0, 0), (0, 0, -1), X1 - X0 - 0.060)
                        for p in (mullion, cap, plate)])

    # Glazing: a 40 mm unit below and above the spandrel, the enamelled spandrel glass between
    # the transoms, all in the glazing line and set 30 mm into the frames.
    for name, z0, z1, mat, type_name in (("Glazing unit below", Z0, SPANDREL[0] - 0.030, glass, "GL-40"),
                                         ("Spandrel panel", SPANDREL[0] + 0.030, SPANDREL[1] - 0.030, enamel,
                                          "SP-40 spandrel"),
                                         ("Glazing unit above", SPANDREL[1] + 0.030, Z1, glass, "GL-40")):
        e = d.element("IfcPlate", name, "CURTAIN_PANEL", type_name, mat)
        d.represent(e, [d.box(X0 + 0.015, 0.025, z0, X1 - 0.015, 0.065, z1)])
    # The spandrel's insulated back pan, behind the glass, between the mullions.
    pan = d.element("IfcCovering", "Spandrel back pan, insulated", "INSULATION", "BP-100 back pan", wool)
    d.represent(pan, [d.box(X0 + 0.030, 0.090, SPANDREL[0] + 0.030, X1 - 0.030, 0.190, SPANDREL[1] - 0.030)])
    # Gaskets: inside and outside the glass, along both mullions.
    for i, x in enumerate((X0, X1), start=1):
        e = d.element("IfcCovering", f"Glazing gaskets, mullion {i}", "USERDEFINED", "EPDM 10 x 6", epdm)
        e.ObjectType = "GASKET"
        d.represent(e, [d.extrude(gasket, (x + s * 0.020, y, Z0), (0, 0, 1), (1, 0, 0), Z1 - Z0)
                        for s in (-1, 1) for y in (0.022, 0.068)])

    # The slab, 250 mm of concrete to the finished floor, power floated (the brief's SL-250: no
    # screed; the floor finish is laid on the slab), and the fire stop in the joint against the
    # curtain wall.
    slab = d.element("IfcSlab", "Level 1 slab, edge", "FLOOR", "SL-250", concrete)
    d.represent(slab, [d.box(X0 - 0.3, 0.220, FFL - SLAB, X1 + 0.3, 1.20, FFL)])
    stop = d.element("IfcCovering", "Fire stop, mineral wool and smoke seal", "INSULATION", "FS-20 fire stop", wool)
    d.represent(stop, [d.box(X0 - 0.3, 0.200, FFL - SLAB, X1 + 0.3, 0.220, FFL)])
    d.pset(stop, "Pset_CoveringCommon", {"FireRating": "EI 90"})

    # Brackets: a galvanised angle for each mullion, its foot in a 10 mm pocket cast in the slab's
    # top so the floor finish runs over it, anchored with two bolts.
    for i, x in enumerate((X0, X1), start=1):
        b = d.element("IfcPlate", f"Mullion bracket {i}", "USERDEFINED", "BR-L120 bracket", steel)
        b.ObjectType = "BRACKET"
        d.represent(b, [d.box(x - 0.050, 0.200, FFL - 0.010, x + 0.050, 0.340, FFL),
                        d.box(x - 0.050, 0.200, FFL, x + 0.050, 0.210, FFL + 0.060)])
        # The pocket: cut from the slab and the fire stop's top, 1 mm proud so the cut opens at the top.
        d.recess(slab, f"Bracket {i} pocket", [d.box(x - 0.050, 0.220, FFL - 0.010, x + 0.050, 0.340, FFL + 0.001)])
        d.recess(stop, f"Bracket {i} pocket", [d.box(x - 0.050, 0.200, FFL - 0.010, x + 0.050, 0.220, FFL + 0.001)])
        for k, dx in enumerate((-0.025, 0.025), start=1):
            a = d.element("IfcMechanicalFastener", f"Bracket {i} anchor {k}", "ANCHORBOLT", "M12 anchor", steel)
            a.NominalDiameter, a.NominalLength = 0.012, 0.110
            d.represent(a, [d.cylinder((x + dx, 0.290, FFL - 0.100), (0, 0, 1), 0.012, 0.110)])
    return d.model
