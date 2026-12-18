"""DET-02: Building A's roof edge on the south façade (Chapters 106 and 108).

A 1.35 m length of the parapet above the curtain wall's seventh module, x 9.15 to 10.50: the top
of Level 5's ETICS wall, the 280 mm roof slab, the concrete upstand, the green roof's build-up,
the insulated upstand with its membrane, a gravel strip, and the aluminium coping on its cleat.

The roof's top of structure is +21.50 (the Roof storey's level), and the parapet's coping stands
1.10 m above it (BRIEF.md § 6, PARAPET). From outside in, at the wall:

    y 0.000–0.010  render, silicone, 10 mm
    y 0.010–0.170  mineral wool lamellas, 160 mm (ETICS), as the brief's EW-385
    y 0.170–0.370  reinforced concrete wall, and above the slab its upstand

(Chapter 108 found 200 mm of EPS here; the brief's EW-385, 160 mm of mineral wool, won.)

Licence: GPL-3.0-or-later.
"""
from detail import Detail  # first: it puts the harbour's build on the path

import definitions as D  # noqa: E402

CHECKPOINT = "DET-02-roof-edge"
X0 = 1.05 + 6 * D.CURTAIN_WALL_MODULE
X1 = X0 + D.CURTAIN_WALL_MODULE
ROOF = 21.50                                     # top of the roof slab
SLAB = D.ROOF_SLAB
COPING_TOP = ROOF + D.PARAPET                    # +22.60
WALL = (0.170, 0.370)
UPSTAND_TOP = COPING_TOP - 0.10                  # the concrete stops under the coping's fall
INSIDE = 1.60                                    # how far into the roof the detail runs

# The roof's build-up, upwards from the slab (RF type, step 28, and the green roof).
BUILD_UP = [("Vapour barrier", "membrane", (0.15, 0.15, 0.16), 0.005, "IfcCovering", "MEMBRANE"),
            ("EPS insulation, falls", "insulation", (0.92, 0.92, 0.94), 0.240, "IfcCovering", "INSULATION"),
            ("Bitumen membrane, two layers", "membrane", (0.12, 0.12, 0.13), 0.010, "IfcCovering", "MEMBRANE"),
            ("Drainage and retention board", "plastic", (0.25, 0.25, 0.27), 0.025, "IfcCovering", "USERDEFINED"),
            ("Extensive substrate", "soil", (0.36, 0.30, 0.22), 0.080, "IfcCovering", "USERDEFINED")]


def build(model=None):
    d = Detail("Detail DET-02: roof edge, south parapet", "Building A", "Roof", ROOF)
    render = d.material("Render, silicone", "render", (0.93, 0.92, 0.88))
    wool = d.material("Mineral wool lamellas", "insulation", (0.80, 0.72, 0.45))
    concrete = d.material("Concrete", "concrete", (0.62, 0.62, 0.60))
    alu = d.material("Aluminium, polyester powder coated", "aluminium", (0.30, 0.31, 0.32), specular=0.5)
    gravel = d.material("Gravel 16/32", "gravel", (0.58, 0.56, 0.52))
    membrane = d.material("Bitumen membrane", "membrane", (0.12, 0.12, 0.13))
    xps = d.material("XPS insulation", "insulation", (0.55, 0.75, 0.85))
    timber = d.material("Timber, treated", "timber", (0.62, 0.48, 0.32))

    wall = d.element("IfcWall", "Level 5 south wall and parapet", "SOLIDWALL", "EW-385", concrete)
    d.represent(wall, [d.box(X0, WALL[0], ROOF - 1.20, X1, WALL[1], UPSTAND_TOP)])
    insul = d.element("IfcCovering", "ETICS insulation", "CLADDING", "ETICS MW 160", wool)
    d.represent(insul, [d.box(X0, 0.010, ROOF - 1.20, X1, WALL[0], UPSTAND_TOP)])
    skin = d.element("IfcCovering", "ETICS render", "CLADDING", "ETICS render 10", render)
    d.represent(skin, [d.box(X0, 0.000, ROOF - 1.20, X1, 0.010, UPSTAND_TOP)])

    slab = d.element("IfcSlab", "Roof slab", "ROOF", "RS-280", concrete)
    d.represent(slab, [d.box(X0, WALL[1], ROOF - SLAB, X1, WALL[1] + INSIDE, ROOF)])

    # The build-up on the slab, layer by layer, up to the gravel strip by the parapet.
    z = ROOF
    strip = 0.30                                 # gravel instead of substrate along the upstand
    inner = WALL[1] + 0.080                      # inside face of the upstand's insulation
    for name, category, colour, thickness, cls, pre in BUILD_UP:
        mat = d.material(name, category, colour)
        e = d.element(cls, name, pre, name, mat)
        if pre == "USERDEFINED":
            e.ObjectType = "GREEN ROOF"
        start = inner + strip if name == "Extensive substrate" else inner
        d.represent(e, [d.box(X0, start, z, X1, WALL[1] + INSIDE, z + thickness)])
        z += thickness
    green_top = z
    g = d.element("IfcCovering", "Gravel strip", "USERDEFINED", "Gravel strip 300", gravel)
    g.ObjectType = "GRAVEL"
    d.represent(g, [d.box(X0, inner, green_top - 0.080, X1, inner + strip, green_top)])

    # The upstand: insulation against the concrete, the membrane turned up over it and onto the top.
    up = d.element("IfcCovering", "Upstand insulation", "INSULATION", "XPS 80 upstand", xps)
    d.represent(up, [d.box(X0, WALL[1], ROOF + 0.005, X1, inner - 0.010, UPSTAND_TOP)])
    turn = d.element("IfcCovering", "Membrane upstand", "MEMBRANE", "Bitumen membrane, two layers", membrane)
    d.represent(turn, [d.box(X0, inner - 0.010, ROOF + 0.255, X1, inner, UPSTAND_TOP + 0.010),
                       d.box(X0, WALL[0], UPSTAND_TOP, X1, inner, UPSTAND_TOP + 0.010)])
    batten = d.element("IfcMember", "Timber batten under the coping, falling inwards", "MEMBER", "Batten 60", timber)
    d.represent(batten, [d.box(X0, WALL[0] + 0.02, UPSTAND_TOP + 0.010, X1, inner - 0.02, UPSTAND_TOP + 0.060)])

    # The coping: 3 mm folded aluminium, its top falling 5 % inwards, a drip 40 mm clear of the render
    # outside and a 60 mm leg inside. The profile is the section, drawn in the YZ plane.
    t = 0.003
    out_y, in_y = -0.040, inner + 0.030
    top_out, top_in = COPING_TOP, COPING_TOP - 0.05 * (in_y - out_y)
    section = [(out_y, top_out - 0.120), (out_y + t, top_out - 0.120), (out_y + t, top_out - t),
               (in_y - t, top_in - t), (in_y - t, top_in - 0.060), (in_y, top_in - 0.060), (in_y, top_in),
               (out_y, top_out)]
    # Extrude along x: the placement's z is +x and its x is +y, so the section's (u, v) is (y, z).
    coping = d.element("IfcCovering", "Parapet coping", "COPING", "CP-500 coping", alu)
    d.represent(coping, [d.extrude(d.profile("CP-500 coping section", section), (X0, 0, 0), (1, 0, 0), (0, 1, 0),
                                   X1 - X0)])
    cleat = d.element("IfcPlate", "Coping cleat", "USERDEFINED", "Coping cleat", alu)
    cleat.ObjectType = "CLEAT"
    cleat_end = WALL[0] + 0.015
    under = top_out - 0.05 * (cleat_end - out_y) - t - 0.001   # the coping's underside where the cleat ends
    d.represent(cleat, [d.box(X0 + 0.60, out_y + 0.004, top_out - 0.085, X0 + 0.75, cleat_end, under)])
    return d.model
