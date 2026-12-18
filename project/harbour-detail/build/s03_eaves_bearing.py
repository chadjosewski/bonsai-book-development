"""DET-03: the warehouse's new steel rafter bearing on its 1928 brick wall, at the south eaves
(Chapters 106 and 108).

The first rafter from the west gable, on bay line x 61.0, where it lands on the first floor's
380 mm brick wall: a concrete padstone built into the wall's top, a 10 mm bearing plate with two
resin anchors, a tapered sole plate welded under the rafter to take up the roof's 23.2° pitch,
the HEA 200 rafter itself, the roof build-up over it, and the internal insulation on the wall.

The rafter is exactly where the architecture model has it (build step 9, s09_refurbishment.py):
its axis starts on the wall's outer face (y 0) with its top flange at the eaves, +8.40. The
brick carries a texture with real texture coordinates (detail.py, textured_boxes), so the 1928
brick renders at its true size: Reichsformat, 250 × 120 × 65 mm, in English bond.

Licence: GPL-3.0-or-later.
"""
import math

from detail import HERE, Detail, save_texture  # first: it puts the harbour's build on the path

import definitions as D  # noqa: E402

CHECKPOINT = "DET-03-eaves-bearing"
X = D.ORIGIN_B[0] + D.WAREHOUSE_BAY              # rafter 1 south, on the first bay line
WALL = D.WAREHOUSE_WALLS["First floor"]          # 0.380
EAVES = D.EAVES_B                                # 8.40
PITCH = math.radians(D.roof_pitch_b())
TEXTURE = "textures/brick-1928.png"              # relative to the IFC file
TILE = (2.08, 0.60)                              # the texture's size in metres (detail.save_texture)
PAD = (X - 0.15, 0.05, EAVES - 0.37, X + 0.15, 0.33, EAVES - 0.22)   # padstone, in the wall's top
HEA = (0.20, 0.19, 0.0065, 0.010, 0.018)         # b, h, tw, tf, r


def underside(y):
    """The rafter's bottom flange, underneath, at y."""
    return EAVES - HEA[1] / math.cos(PITCH) + y * math.tan(PITCH)


def build(model=None):
    (HERE.parent / "textures").mkdir(exist_ok=True)
    save_texture(HERE.parent / "textures" / "brick-1928.png")
    d = Detail("Detail DET-03: rafter bearing at the warehouse's south eaves", "Building B", "Gallery", 4.20)
    brick = d.material("Brick, 1928", "brick", (0.53, 0.26, 0.18), texture=TEXTURE)
    concrete = d.material("Concrete", "concrete", (0.62, 0.62, 0.60))
    steel = d.material("Steel S355", "steel", (0.35, 0.37, 0.40), specular=0.5)
    calsil = d.material("Calcium silicate insulation", "insulation", (0.93, 0.91, 0.86))
    wool = d.material("Mineral wool", "insulation", (0.80, 0.72, 0.45))
    timber = d.material("Timber, OSB", "timber", (0.72, 0.58, 0.40))
    sheet = d.material("Steel, standing seam, coated", "steel", (0.33, 0.35, 0.36), specular=0.6)

    # The brick wall, around the pocket that takes the padstone and the rafter's end.
    x0, x1, z0, top = X - 1.0, X + 1.0, EAVES - 1.40, EAVES
    pieces = [(x0, 0, z0, PAD[0], WALL, top), (PAD[3], 0, z0, x1, WALL, top),
              (PAD[0], 0, z0, PAD[3], WALL, PAD[2]),                         # under the padstone
              (PAD[0], 0, PAD[2], PAD[3], PAD[1], underside(0) - 0.01),      # the face course in front of it
              (PAD[0], PAD[4], PAD[2], PAD[3], WALL, PAD[5])]                # and the brick behind it
    wall = d.element("IfcWall", "Warehouse south wall, first floor (1928)", "SOLIDWALL", "MW-380", brick)
    d.represent(wall, [d.textured_boxes(pieces, "Brick, 1928", TILE)])
    d.pset(wall, "Pset_WallCommon", {"Status": "EXISTING", "IsExternal": True, "LoadBearing": True})

    pad = d.element("IfcFooting", "Padstone", "PAD_FOOTING", "Padstone 300 x 280 x 150", concrete)
    d.represent(pad, [d.box(*PAD)])
    plate = d.element("IfcPlate", "Bearing plate", "USERDEFINED", "Bearing plate 10", steel)
    plate.ObjectType = "BEARING PLATE"
    seat = PAD[5] + 0.010
    d.represent(plate, [d.box(PAD[0] + 0.02, 0.10, PAD[5], PAD[3] - 0.02, 0.26, seat)])
    for k, dx in enumerate((-0.07, 0.07), start=1):
        a = d.element("IfcMechanicalFastener", f"Resin anchor {k}", "ANCHORBOLT", "M16 resin anchor", steel)
        a.NominalDiameter, a.NominalLength = 0.016, 0.190
        d.represent(a, [d.cylinder((X + dx, (PAD[1] + PAD[4]) / 2, PAD[5] - 0.150), (0, 0, 1), 0.016, 0.190)])

    # The sole plate: a wedge under the flange, from the level bearing plate up to the sloping rafter.
    y0, y1 = 0.10, 0.26                           # a 160 mm seat, so the taper stays under 100 mm
    wedge = [(y0, seat), (y1, seat), (y1, underside(y1)), (y0, underside(y0))]
    sole = d.element("IfcPlate", "Sole plate, tapered, welded to the rafter", "USERDEFINED", "Sole plate", steel)
    sole.ObjectType = "SOLE PLATE"
    d.represent(sole, [d.extrude(d.profile("Sole plate section", wedge), (X - HEA[0] / 2, 0, 0), (1, 0, 0), (0, 1, 0),
                                 HEA[0])])

    # The rafter: HEA 200 from the wall's outer face, along the slope, 1.4 m of it.
    u = (0.0, math.cos(PITCH), math.sin(PITCH))
    start = (X, 0.0, EAVES - (HEA[1] / 2) / math.cos(PITCH))
    profile = d.model.createIfcIShapeProfileDef("AREA", "HEA200", None, *HEA)
    rafter = d.element("IfcMember", "Warehouse rafter 1 south", "RAFTER", "HEA-200", steel)
    d.represent(rafter, [d.extrude(profile, start, u, (1, 0, 0), 1.40)])
    for k, along in enumerate((0.10, 0.25), start=1):   # web stiffeners over the bearing, both sides
        stiffener = d.element("IfcPlate", f"Web stiffener {k}", "USERDEFINED", "Stiffener 10", steel)
        stiffener.ObjectType = "STIFFENER"
        y = along
        d.represent(stiffener, [d.box(X - HEA[0] / 2 + 0.005, y, underside(y) + HEA[3], X + HEA[0] / 2 - 0.005,
                                      y + 0.010, underside(y) + HEA[1] / math.cos(PITCH) - HEA[3])])

    # The roof over it, layer by layer (RM-300): OSB on the rafters, mineral wool, standing-seam steel.
    t = math.tan(PITCH)
    over = -0.30                                  # the eaves overhang, as in the architecture model
    base = EAVES
    for name, mat, thickness in (("Roof deck, OSB", timber, 0.030), ("Roof insulation, mineral wool", wool, 0.240),
                                 ("Standing-seam roof", sheet, 0.030)):
        k = thickness / math.cos(PITCH)
        section = [(over, base + over * t), (1.40, base + 1.40 * t), (1.40, base + 1.40 * t + k),
                   (over, base + over * t + k)]
        e = d.element("IfcCovering", name, "ROOFING", name, mat)
        d.represent(e, [d.extrude(d.profile(f"{name} section", section), (x0, 0, 0), (1, 0, 0), (0, 1, 0), x1 - x0)])
        base += k

    lining = d.element("IfcCovering", "Internal insulation", "INSULATION", "IN-80", calsil)
    d.represent(lining, [d.box(x0, WALL, z0, PAD[0], WALL + 0.080, EAVES - 0.10),
                         d.box(PAD[3], WALL, z0, x1, WALL + 0.080, EAVES - 0.10),
                         d.box(PAD[0], WALL, z0, PAD[3], WALL + 0.080, underside(WALL) - 0.02)])
    return d.model
