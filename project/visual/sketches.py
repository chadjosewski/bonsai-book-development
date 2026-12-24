"""Reference sketches of the reference projects, for briefing image generation.

Usage: python project/visual/sketches.py   (writes PNGs next to this file)

Simple, labelled line drawings with real dimensions: a site plan, elevations and
a massing view. They're reference material, not book figures.

Licence: GPL-3.0-or-later.
"""
import math

import numpy as np
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, FancyArrow

HERE = pathlib.Path(__file__).resolve().parent
plt.rcParams.update({"font.family": ["Source Sans 3", "DejaVu Sans"], "font.size": 9})

INK, MID, LIGHT, GLASS, BRICK, RENDER, GREEN, WATER = "#222", "#777", "#bbb", "#9fc3d6", "#a65a3c", "#ece6da", "#8fb56b", "#a9cbe0"


def save(fig, name):
    fig.savefig(HERE / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def label(ax, x, y, text, **kw):
    kw.setdefault("ha", "center")
    kw.setdefault("va", "center")
    if kw.pop("box", True):
        kw.setdefault("bbox", dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    ax.text(x, y, text, **kw)


# --------------------------------------------------------------------------- harbour site plan
def harbour_site():
    fig, ax = plt.subplots(figsize=(11, 6.6))
    ax.set_aspect("equal")
    # plot, quay, street
    ax.add_patch(Rectangle((-10, 46), 112, 10, color=WATER, lw=0))
    label(ax, 46, 51, "RHINE HARBOUR BASIN", color="#456", fontsize=10, style="italic")
    ax.add_patch(Rectangle((-10, 44.5), 112, 1.5, color="#999", lw=0))
    label(ax, 46, 45.25, "quay wall (kept)", fontsize=7, color="white", box=False)
    ax.add_patch(Rectangle((-10, -10), 112, 7, color="#d8d8d8", lw=0))
    label(ax, 46, -6.5, "HAFENSTRASSE (street)", fontsize=10)
    ax.add_patch(Rectangle((0, 0), 92, 44.5, fill=False, ec=INK, lw=1, ls=(0, (6, 3))))
    label(ax, 40, 36.5, "plot 92 × 46 m (dashed)", fontsize=7)
    # basement outline under building A and yard
    ax.add_patch(Rectangle((2, 2), 48, 32, fill=False, ec=MID, lw=1, ls=(0, (2, 2))))
    label(ax, 26, 31.5, "basement car park below (48 × 32 m), ramp down at the east end", fontsize=7, color=MID)
    ax.add_patch(Rectangle((44, 22), 4, 10, fc="#ddd", ec=MID, lw=0.8))
    label(ax, 46, 27, "ramp", rotation=90, fontsize=7)
    # yard with planting
    ax.add_patch(Rectangle((2, 18.8), 40, 15.2, fc="#e9efe2", ec="none"))
    label(ax, 22, 26, "YARD (over basement)\nplanting, play, seating", fontsize=8)
    # building A
    ax.add_patch(Rectangle((2, 2), 48, 16.8, fc=RENDER, ec=INK, lw=1.6))
    for i in range(7):
        x = 2 + 8 * i
        ax.plot([x, x], [-1.5, 20.3], color=MID, lw=0.5, ls=(0, (8, 3)))
        label(ax, x, -2.4, str(i + 1), fontsize=7, color=MID)
    for y, t in [(2, "A"), (8, "B"), (12.8, "C"), (18.8, "D")]:
        ax.plot([0.5, 51.5], [y, y], color=MID, lw=0.5, ls=(0, (8, 3)))
        label(ax, -0.4, y, t, fontsize=7, color=MID)
    for x in (10, 42):
        ax.add_patch(Rectangle((x - 3, 8), 6, 4.8, fc="#cfc6b6", ec=INK, lw=0.8))
    label(ax, 10, 10.4, "west\ncore", fontsize=7)
    label(ax, 42, 10.4, "east\ncore", fontsize=7)
    label(ax, 26, 15.5, "BUILDING A  ·  new mixed-use block\n48 × 16.8 m, 6 storeys + basement", fontsize=9, weight="bold")
    ax.add_patch(Rectangle((2, 1.2), 48, 0.8, fc=GLASS, ec=INK, lw=0.6))
    for xr in (1.2, 50):  # curtain wall returns to grid B at both ends
        ax.add_patch(Rectangle((xr, 1.2), 0.8, 6.8, fc=GLASS, ec=INK, lw=0.6))
    label(ax, 26, 0.3, "curtain wall ground to level 3, turning both corners to grid B", fontsize=6.5)
    # warehouse
    ax.add_patch(Rectangle((59, 2), 32, 14, fc="#e7c7b8", ec=INK, lw=1.6))
    ax.plot([59, 91], [9, 9], color=BRICK, lw=0.8, ls=(0, (4, 2)))
    label(ax, 75, 12.6, "BUILDING B  ·  1928 brick warehouse (kept)", fontsize=9, weight="bold")
    label(ax, 75, 5.2, "32 × 14 m, 2 storeys, market hall + café", fontsize=8)
    label(ax, 88, 9, "ridge", fontsize=6.5, color=BRICK)
    # bridge
    # Drawing origin lies 2 m west and 2 m south of the building grid.
    ax.add_patch(Polygon([(50, 8.9), (59, 7.5), (59, 10.5), (50, 11.9)], fc=GLASS, ec=INK, lw=1.2))
    label(ax, 54.5, 13.5, "glazed bridge\nat level 1", fontsize=7)
    # forecourt
    ax.add_patch(Polygon([(50, 0), (59, 0), (59, 7.5), (50, 8.9)], fc="#efe9df", ec="none"))
    label(ax, 54.5, 3.5, "forecourt\n(paved)", fontsize=7)
    # demolished shed
    ax.add_patch(Rectangle((59, 18), 18, 9, fill=False, ec="#c33", lw=1, ls=(0, (3, 2))))
    label(ax, 68, 22.5, "lean-to shed\n(demolished)", fontsize=7, color="#c33")
    # parking and cycles
    for i in range(8):
        ax.add_patch(Rectangle((60 + i * 3.2, 30), 2.6, 5, fill=False, ec=MID, lw=0.7))
    label(ax, 72.5, 28.6, "8 parking bays", fontsize=7, color=MID)
    for i in range(6):
        ax.plot([51 + i * 1.2, 51 + i * 1.2], [-1.0, 0.2], color=INK, lw=0.8)
    # trees
    for (x, y, kept) in [(10, 40, True), (30, 40, True), (68, 40, False), (85, 40, False)]:
        ax.add_patch(plt.Circle((x, y), 3.2, fc=GREEN if kept else "none", ec="#4a7a2e", lw=1, ls="-" if kept else "--"))
    label(ax, 20, 40, "plane trees (2 kept)", fontsize=7, color="#4a7a2e")
    label(ax, 76.5, 40, "2 removed", fontsize=7, color="#4a7a2e")
    ax.add_patch(Rectangle((0, 43), 92, 1.5, fc="#c9dbb8", ec="none"))
    # north arrows: the sheet is in project coordinates (project north up).
    # Project north is 12 deg east of true north, so true north leans 12 deg west on this sheet.
    ax.add_patch(FancyArrow(98, -2, 0, 8, width=0.6, head_width=2.2, head_length=2.5, color=INK))
    label(ax, 98, 9.8, "project N", fontsize=7)
    ang = math.radians(12)
    ax.add_patch(FancyArrow(98, 16, -8 * math.sin(ang), 8 * math.cos(ang), width=0.4, head_width=1.6, head_length=2, color=MID))
    label(ax, 97, 28.5, "true N\n(12° west of\nproject N here)", fontsize=6, color=MID)
    # scale bar
    for i in range(3):
        ax.add_patch(Rectangle((60 + i * 10, -9), 10, 1, fc=INK if i % 2 == 0 else "white", ec=INK, lw=0.6))
    label(ax, 75, -7, "0        10        20        30 m", fontsize=7)
    ax.set_xlim(-11, 106)
    ax.set_ylim(-11, 57)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · site plan (sketch, metres)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-site-plan")


# --------------------------------------------------------------------------- building A south elevation
def building_a_south():
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.set_aspect("equal")
    levels = [0.0, 4.5, 7.9, 11.3, 14.7, 18.1, 21.5]
    ax.add_patch(Rectangle((-4, -1.5), 56, 1.5, fc="#ddd", ec="none"))
    # body
    ax.add_patch(Rectangle((0, 0), 48, 22.4, fc=RENDER, ec=INK, lw=1.4))
    # curtain wall ground to level 3 (to underside of level 4 slab)
    ax.add_patch(Rectangle((0, 0), 48, 14.45, fc=GLASS, ec=INK, lw=1))
    x = 0.0
    while x <= 48.01:
        ax.plot([x, x], [0, 14.45], color="#557", lw=0.6)
        x += 1.35 * (48 / (1.35 * round(48 / 1.35)))
    for z in levels[1:4]:
        ax.add_patch(Rectangle((0, z - 0.35), 48, 0.7, fc="#6e7f8c", ec="none"))  # spandrel
    # shopfront entrances
    for xe, w, t in [(2.5, 3.0, "shop 1 door"), (22.0, 4.0, "shop 2 doors\n(double unit, bays 3–5)"), (42.5, 3.0, "shop 3 door")]:
        ax.add_patch(Rectangle((xe, 0), w, 3.2, fc="#bcd6e4", ec=INK, lw=0.8))
        label(ax, xe + w / 2, 1.6, t, fontsize=6)
    for xe, t in [(8.9, "office lobby\n(west core)"), (37.9, "apartment lobby\n(east core)")]:
        ax.add_patch(Rectangle((xe, 0), 2.2, 3.2, fc="#5d6b75", ec=INK, lw=0.8))
        label(ax, xe + 1.1, -3.2, t, fontsize=6.5)
    ax.plot([0, 48], [3.6, 3.6], color=INK, lw=0.8)
    label(ax, 24, 3.95, "signage band / canopy line", fontsize=6.5)
    # apartments: full-height windows and balconies
    for z in levels[4:6]:
        for i in range(12):
            xw = 0.8 + i * 4.0
            ax.add_patch(Rectangle((xw, z + 0.25), 1.6, 2.6, fc=GLASS, ec=INK, lw=0.6))
        for i in range(6):
            xb, wb = 2.2 + i * 8.0, 4.0
            if i == 0:          # corner balcony: wraps the west end, so it shows past the end wall
                xb, wb = -1.6, 5.8
            elif i == 5:        # and the east end
                wb = 5.8 - 0.2
            ax.add_patch(Rectangle((xb, z - 0.05), wb, 0.25, fc="#999", ec=INK, lw=0.6))
            ax.add_patch(Rectangle((xb, z + 0.2), wb, 1.0, fc="none", ec=INK, lw=0.5, hatch="||||"))
    # roof: parapet, plant enclosure, PV
    ax.add_patch(Rectangle((30, 22.4), 12, 2.8, fc="#a8a8a8", ec=INK, lw=0.8, hatch="---"))
    label(ax, 36, 26.0, "plant enclosure (metal louvres)", fontsize=7)
    for i in range(10):
        ax.add_patch(Polygon([[2 + i * 2.6, 22.5], [4.2 + i * 2.6, 22.5], [4.2 + i * 2.6, 23.3]], fc="#334", ec="none"))
    label(ax, 15, 24.0, "PV array on green roof", fontsize=7)
    # levels
    names = ["±0.00  Ground floor (shops)", "+4.50  Level 1 (offices)", "+7.90  Level 2 (offices)", "+11.30  Level 3 (offices)",
             "+14.70  Level 4 (apartments)", "+18.10  Level 5 (apartments)", "+21.50  Roof"]
    for z, n in zip(levels, names):
        ax.plot([48.3, 50.5], [z, z], color=INK, lw=0.6)
        ax.text(50.8, z, n, va="center", fontsize=7.5)
    # grid
    for i in range(7):
        ax.plot([i * 8, i * 8], [-1.2, -0.2], color=MID, lw=0.6)
        label(ax, i * 8, -1.9, str(i + 1), fontsize=7, color=MID, box=False)
    label(ax, 7, 9.5, "unitised curtain wall, 1.35 m module,\nspandrel panels at the slabs", fontsize=7.5)
    label(ax, 1.2, 12.6, "glass turns\nthe corner,\nno post", fontsize=6.5)
    label(ax, 46.8, 12.6, "glass turns\nthe corner,\nno post", fontsize=6.5)
    label(ax, -1.0, 20.0, "corner\nbalcony", fontsize=6.5)
    label(ax, 49.0, 20.0, "corner\nbalcony", fontsize=6.5)
    label(ax, 24, 21.0, "rendered ETICS, full-height windows, precast balconies", fontsize=7.5)
    ax.set_xlim(-6, 66)
    ax.set_ylim(-4.8, 27.5)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · Building A, south elevation to Hafenstraße (sketch, 48 m long)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-building-a-south")


# --------------------------------------------------------------------------- building A north elevation
def building_a_north():
    """Seen from the quay: east on the left. Two 1.35 m windows per 8 m bay on every floor."""
    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.set_aspect("equal")
    levels = [0.0, 4.5, 7.9, 11.3, 14.7, 18.1, 21.5]
    ax.add_patch(Rectangle((-4, -1.5), 56, 1.5, fc="#ddd", ec="none"))
    ax.add_patch(Rectangle((0, 0), 48, 22.4, fc=RENDER, ec=INK, lw=1.4))
    W = 1.35
    for bay in range(6):
        for offset in (2.0, 6.0):                 # window centres at the bay's quarter points
            x = bay * 8 + offset - W / 2
            for k, z in enumerate(levels[:6]):
                if k == 0:                        # ground floor: service door, then a high window
                    if offset == 2.0:
                        ax.add_patch(Rectangle((x, 0), W, 2.3, fc="#5d6b75", ec=INK, lw=0.6))
                    else:
                        ax.add_patch(Rectangle((x, 1.2), W, 1.2, fc=GLASS, ec=INK, lw=0.6))
                elif k <= 3:                      # offices
                    ax.add_patch(Rectangle((x, z + 0.9), W, 2.0, fc=GLASS, ec=INK, lw=0.6))
                else:                             # apartments: French windows with a guard rail
                    ax.add_patch(Rectangle((x, z + 0.1), W, 2.4, fc=GLASS, ec=INK, lw=0.6))
                    ax.plot([x, x + W], [z + 1.0, z + 1.0], color=INK, lw=1.0)
    # bridge to the warehouse at level 1, on the east (left) end
    bridge_section(ax, -9, 4.2, 4.5)
    label(ax, -4.5, 8.6, "bridge", fontsize=6.5)
    ax.add_patch(Rectangle((4, 22.4), 12, 2.8, fc="#a8a8a8", ec=INK, lw=0.8, hatch="---"))
    label(ax, 10, 26.0, "plant enclosure", fontsize=7)
    names = ["±0.00  shops: service doors and windows", "+4.50  offices", "+7.90  offices", "+11.30  offices",
             "+14.70  apartments: French windows", "+18.10  apartments: French windows", "+21.50  roof"]
    for z, n in zip(levels, names):
        ax.plot([48.3, 50.5], [z, z], color=INK, lw=0.6)
        ax.text(50.8, z, n, va="center", fontsize=7.5)
    for i in range(7):                            # seen from the north, grid 7 is on the left
        ax.plot([i * 8, i * 8], [-1.2, -0.2], color=MID, lw=0.6)
        label(ax, i * 8, -1.9, str(7 - i), fontsize=7, color=MID, box=False)
    label(ax, 24, -3.4, "two 1.35 m windows per 8 m bay, aligned on every floor; render (ETICS) throughout", fontsize=7.5)
    ax.set_xlim(-10, 66)
    ax.set_ylim(-4.8, 27.5)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · Building A, north elevation to the quay (sketch, 48 m long)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-building-a-north")


# --------------------------------------------------------------------------- warehouse south elevation
def round_heads(ax, colour):
    """The same eight bays in elevation and in the longitudinal section."""
    for x in range(2, 32, 4):
        for sill, spring in [(0.9, 2.9), (5.0, 7.2)]:
            ax.add_patch(Rectangle((x - .8, sill), 1.6, spring - sill, fc=colour, ec=INK, lw=.6))
            ax.add_patch(matplotlib.patches.Wedge((x, spring), .8, 0, 180, fc=colour, ec=INK, lw=.6))
            for dx in (-.3675, 0., .3675):
                ax.plot([x + dx] * 2, [sill, spring + math.sqrt(.8**2 - dx**2)], color=INK, lw=.5)
            for z in np.linspace(sill, spring, 4)[1:]:
                ax.plot([x - .8, x + .8], [z, z], color=INK, lw=.5)


def bridge_section(ax, start, z0, z1):
    """Four glazed panels and alternating braces. The ends remain vertical."""
    x, z = np.linspace(start, start + 9, 5), np.linspace(z0, z1, 5)
    ax.add_patch(Polygon([(x[0], z0), (x[-1], z1), (x[-1], z1 + 2.9), (x[0], z0 + 2.9)],
                         fc=GLASS, ec=INK, lw=1))
    ax.plot(x, z + np.array([0, 2.9, 0, 2.9, 0]), color=INK, lw=.8)
    ax.vlines(x[1:-1], z[1:-1], z[1:-1] + 2.9, colors=INK, linewidths=.45)


def warehouse_south():
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-3, -1), 38, 1, fc="#ddd", ec="none"))
    eaves, ridge = 8.4, 11.4
    ax.add_patch(Rectangle((0, 0), 32, eaves, fc="#c98a6b", ec=INK, lw=1.4, hatch="....."))
    # gable ends are east and west; south is a long side, so the roof shows as a slope
    ax.add_patch(Polygon([[-0.4, eaves], [32.4, eaves], [32.4, eaves + 0.15], [-0.4, eaves + 0.15]], fc=INK))
    ax.add_patch(Polygon([[-0.3, eaves + 0.15], [32.3, eaves + 0.15], [32.3, ridge], [-0.3, ridge]], fc="#7d858c", ec=INK, lw=1))
    for i in range(33):
        ax.plot([i, i], [eaves + 0.15, ridge], color="#5d656c", lw=0.4)
    label(ax, 16, 10.0, "new standing-seam metal roof (ridge beam, HEA rafters)", fontsize=7.5, color="white", box=False)
    # brick piers and arched windows, 8 bays of 4 m
    round_heads(ax, "#abc7d1")
    label(ax, 16.0, -1.9, "eight bays · opening 1.60 m · arch rise 0.80 m · crowns +3.70 and +8.00", fontsize=7)
    ax.plot([0, 32], [4.2, 4.2], color="#7a3f28", lw=1.6)
    label(ax, 6, 4.2, "brick string course, first floor +4.20", fontsize=6.5)
    for z, n in [(0, "±0.00"), (4.2, "+4.20 first floor"), (eaves, f"+{eaves:.2f} eaves"), (ridge, f"+{ridge:.2f} ridge")]:
        ax.plot([32.6, 34], [z, z], color=INK, lw=0.6)
        ax.text(34.2, z, n, va="center", fontsize=7.5)
    label(ax, 16, -3.2, "1928 red-brown clinker brick, cleaned and repointed · new slim steel windows in the existing arched openings", fontsize=7.5)
    ax.set_xlim(-3, 44)
    ax.set_ylim(-4, 12.5)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · Building B (warehouse), south elevation (sketch, 32 m long)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-warehouse-south")


# --------------------------------------------------------------------------- massing axonometric
def iso(x, y, z):
    a = math.radians(30)
    return (x - y) * math.cos(a) * 0.9, (x + y) * math.sin(a) * 0.55 + z


def box(ax, x, y, z, dx, dy, dz, top, left, right, lw=0.8):
    p = lambda a, b, c: iso(a, b, c)
    ax.add_patch(Polygon([p(x, y, z + dz), p(x + dx, y, z + dz), p(x + dx, y + dy, z + dz), p(x, y + dy, z + dz)], fc=top, ec=INK, lw=lw))
    ax.add_patch(Polygon([p(x, y, z), p(x + dx, y, z), p(x + dx, y, z + dz), p(x, y, z + dz)], fc=right, ec=INK, lw=lw))
    ax.add_patch(Polygon([p(x, y, z), p(x, y + dy, z), p(x, y + dy, z + dz), p(x, y, z + dz)], fc=left, ec=INK, lw=lw))


def harbour_massing():
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.set_aspect("equal")
    # ground and water: view from the south-west, looking north-east
    ax.add_patch(Polygon([iso(-5, -8, 0), iso(97, -8, 0), iso(97, 46, 0), iso(-5, 46, 0)], fc="#f1efe9", ec=LIGHT))
    ax.add_patch(Polygon([iso(-5, 46, 0), iso(97, 46, 0), iso(97, 62, 0), iso(-5, 62, 0)], fc=WATER, ec="none"))
    for x, y in [(10, 40), (30, 40)]:
        base = iso(x, y, 0)
        ax.add_patch(Rectangle((base[0] - 0.3, base[1]), 0.6, 5, fc="#6b4f2e", ec="none"))
        ax.add_patch(plt.Circle((base[0], base[1] + 8), 3.6, fc=GREEN, ec="#4a7a2e"))
    # warehouse with pitched roof (behind-right)
    box(ax, 59, 2, 0, 32, 14, 8.4, "#9a9fa4", "#c98a6b", "#d9a184")
    ridge = [iso(59, 9, 11.4), iso(91, 9, 11.4)]
    ax.add_patch(Polygon([iso(59, 2, 8.4), iso(91, 2, 8.4), ridge[1], ridge[0]], fc="#8a9197", ec=INK, lw=0.8))
    ax.add_patch(Polygon([iso(59, 2, 8.4), ridge[0], iso(59, 16, 8.4)], fc="#c98a6b", ec=INK, lw=0.8))
    # bridge
    ax.add_patch(Polygon([iso(50, 8.9, 4.5), iso(59, 7.5, 4.2), iso(59, 7.5, 7.1), iso(50, 8.9, 7.4)],
                         fc=GLASS, ec=INK, lw=.8))
    ax.add_patch(Polygon([iso(50, 8.9, 7.4), iso(59, 7.5, 7.1), iso(59, 10.5, 7.1), iso(50, 11.9, 7.4)],
                         fc="#cfe1ea", ec=INK, lw=.8))
    # building A: glazed base (levels 0-3) and rendered top (4-5)
    box(ax, 2, 2, 0, 48, 16.8, 14.7, "#ddd", "#d9d2c5", GLASS)
    box(ax, 2, 2, 14.7, 48, 16.8, 6.8, "#a9c48a", "#e4ddd0", RENDER)
    box(ax, 32, 8, 21.5, 12, 6, 2.8, "#aaa", "#999", "#b5b5b5")
    # the glass base turns the corner and returns 6 m (to grid B) along the west end
    ax.add_patch(Polygon([iso(2, 2, 0), iso(2, 8, 0), iso(2, 8, 14.7), iso(2, 2, 14.7)], fc=GLASS, ec=INK, lw=0.8))
    for zz in (4.5, 7.9, 11.3):
        a, b = iso(2, 2, zz), iso(50, 2, zz)
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#6e7f8c", lw=1.6)
        c = iso(2, 8, zz)
        ax.plot([a[0], c[0]], [a[1], c[1]], color="#6e7f8c", lw=1.6)
    for zz in (14.7, 18.1):
        box(ax, 0.6, 0.6, zz, 1.4, 4.2, 0.25, "#999", "#999", "#aaa", lw=0.5)   # corner balcony, west return
        for i in range(6):
            x0, w = 4.2 + i * 8, 4.0
            if i == 0:
                x0, w = 0.6, 7.6     # the west corner balcony runs on along the south face
            box(ax, x0, 0.6, zz, w, 1.4, 0.25, "#999", "#999", "#aaa", lw=0.5)
    bb = dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85)
    t = lambda x, y, z, s, **k: ax.text(*iso(x, y, z), s, ha="center", va="center", bbox=bb, **k)
    t(26, -6, 0, "Hafenstraße", fontsize=9, style="italic")
    t(10, 55, 0, "harbour basin", fontsize=9, style="italic", color="#456")
    t(14, 2, 30, "Building A", fontsize=10, weight="bold")
    t(80, 2, 18, "Building B (1928 warehouse)", fontsize=10, weight="bold")
    t(54.5, -4, 13, "bridge at L1", fontsize=8)
    ax.autoscale_view()
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · massing from the south-west (sketch)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-massing")


# --------------------------------------------------------------------------- KMU south elevation
def kmu_south():
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-2, -0.6), 22, 0.6, fc="#ddd", ec="none"))
    ax.add_patch(Rectangle((0, 0), 18, 10.66, fc=RENDER, ec=INK, lw=1.4))
    ax.add_patch(Rectangle((-0.05, 10.4), 18.1, 0.26, fc="#bbb", ec=INK, lw=0.8))
    for x, w, z, h in [(2.0, 2.4, 0.5, 2.4), (13.6, 2.4, 0.5, 2.4)] + [(x, 1.5, z, 1.5) for z in (4.9, 8.1) for x in (2.25, 8.25, 14.25)]:
        ax.add_patch(Rectangle((x, z), w, h, fc=GLASS, ec="#555", lw=1.2))
    ax.add_patch(Rectangle((8.1, 0), 1.8, 2.3, fc="#6b5b4a", ec=INK, lw=1))
    ax.plot([9.0, 9.0], [0, 2.3], color=INK, lw=0.6)
    for z, n in [(0, "±0.00 Ground floor (shop)"), (4.0, "+4.00 Level 1 (office)"), (7.2, "+7.20 Level 2 (office)"), (10.4, "+10.40 Roof")]:
        ax.plot([18.3, 19.4], [z, z], color=INK, lw=0.6)
        ax.text(19.6, z, n, va="center", fontsize=7.5)
    for i, x in enumerate((0, 6, 12, 18)):
        label(ax, x, -1.2, f"{i + 1:02d}", fontsize=7, color=MID)
    label(ax, 9, 6.4, "mineral render on insulation (ETICS), off-white", fontsize=7.5)
    label(ax, 3.2, 3.3, "shop window\n2.4 × 2.4 m", fontsize=6.5)
    label(ax, 9, 2.75, "double door", fontsize=6.5)
    ax.set_xlim(-2.5, 30)
    ax.set_ylim(-2, 12)
    ax.axis("off")
    ax.set_title("KMU office · south elevation (sketch, 18 m long; other façades are plain render in the model)", loc="left", fontsize=11, weight="bold")
    save(fig, "kmu-south")


# --------------------------------------------------------------------------- warehouse interior
# Local warehouse coordinates: x from the west gable (0) to the east gable (32), y from the
# south wall (0) to the north wall (14), z from the ground floor (0). The bridge arrives through
# the west gable at y 5.5-8.5 (site y 5.5-8.5).
WH_L, WH_W, EAVES, RIDGE, GALLERY = 32.0, 14.0, 8.4, 11.4, 4.2
GALLERY_DEPTH = 12.0                     # three 4 m bays of the 1928 floor kept at the west end
STAIR = (12., 18.72, 12.29, 13.49)       # 24 steel treads at 280 mm, 1.20 m wide
LIFT = (12.10, 13.95, .56, 2.66)            # west-facing doors onto the retained gallery
STALLS = [(x, y) for x in (19.5, 22.8) for y in (3.0, 9.0)] + [(x, 9.0) for x in (14.5,)]


def warehouse_interior_plan():
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-0.5, -0.5), WH_L + 1, WH_W + 1, fc=BRICK, ec=INK, lw=1.2))
    ax.add_patch(Rectangle((0, 0), WH_L, WH_W, fc="white", ec="none"))
    ax.add_patch(Rectangle((0, 0), GALLERY_DEPTH, WH_W, fc="#f3e6cf", ec=INK, lw=1, ls=(0, (5, 3))))
    label(ax, 6.0, 12.4, "GALLERY ABOVE at +4.20\ncafé on the retained 1928 floor\n(three bays, 12 m)", fontsize=8)
    ax.plot([GALLERY_DEPTH] * 2, [LIFT[3] + .025, STAIR[2]], color=INK, lw=2)
    label(ax, GALLERY_DEPTH - 0.4, 6.5, "gallery edge\nand guard rail", fontsize=6.5, ha="right")
    x0, x1, y0, y1 = STAIR
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#ddd", ec=INK, lw=0.8))
    for i in range(1, 24):
        ax.plot([x0 + i * 0.28, x0 + i * 0.28], [y0, y1], color=MID, lw=0.4)
    ax.annotate("", xy=(x1, (y0 + y1) / 2), xytext=(x0 + 0.3, (y0 + y1) / 2), arrowprops=dict(arrowstyle="->", lw=0.8))
    label(ax, (x0 + x1) / 2, y0 - 0.6, "steel stair down to the hall", fontsize=7)
    x0, x1, y0, y1 = LIFT
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=GLASS, ec=INK, lw=1))
    mid = (y0 + y1) / 2
    ax.add_patch(Rectangle((x0 + .23, mid - .55), 1.40, 1.10, fc="white", ec=INK, lw=.7))
    ax.plot([x0, x0], [mid - .45, mid + .45], color="white", lw=2)
    label(ax, x1 + .35, mid - .44, "630 kg lift\n900 mm entrance", fontsize=7, ha="left")
    ax.add_patch(Polygon([(-9, 6.9), (0, 5.5), (0, 8.5), (-9, 9.9)], fc=GLASS, ec=INK, lw=1))
    label(ax, -4.5, 10.6, "bridge from\nBuilding A (L1)", fontsize=7)
    ax.add_patch(Rectangle((-0.5, 5.9), 0.5, 2.2, fc="white", ec=INK, lw=.65))
    for x, y in STALLS:
        ax.add_patch(Rectangle((x - 1.5, y - 1.0), 3.0, 2.0, fc="#e2c99a", ec=INK, lw=0.6))
    label(ax, 22.5, 6.0, "DOUBLE-HEIGHT MARKET HALL\nopen to the roof (+11.40 at the ridge)", fontsize=8.5, weight="bold")
    # Matching glazed entrances at site x = 83 m, measured from the west gable.
    for wall in (-.5, WH_W):
        ax.add_patch(Rectangle((24.2, wall), 3.6, .5, fc=GLASS, ec=INK, lw=.65))
        for post in (25., 26., 27.):
            ax.plot([post, post], [wall, wall + .5], color=INK, lw=.65)
    label(ax, 26, -1.4, "street entrance", fontsize=7)
    label(ax, 26, WH_W + 1.8, "quay entrance", fontsize=7)
    for i in range(9):
        ax.plot([i * 4, i * 4], [WH_W + 0.6, WH_W + 1.2], color=MID, lw=0.6)
    label(ax, 12, WH_W + 1.8, "Eight 4 m bays with the original brick piers", fontsize=7, color=MID)
    label(ax, -2.0, -1.4, "west gable", fontsize=7)
    label(ax, WH_L + 1.2, 7.0, "east\ngable", fontsize=7)
    ax.add_patch(FancyArrow(WH_L + 3.5, 10.5, 0, 2.5, width=0.15, head_width=0.7, head_length=0.8, color=INK))
    label(ax, WH_L + 3.5, 14.2, "N", fontsize=8)
    ax.set_xlim(-10, 38)
    ax.set_ylim(-2.5, 17)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · warehouse ground floor plan, gallery above (sketch, 32 × 14 m)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-warehouse-interior-plan")


def warehouse_long_section():
    """Section along the hall, looking north: west gable on the left."""
    fig, ax = plt.subplots(figsize=(11, 5.0))
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-1, -0.6), WH_L + 2, 0.6, fc="#ccc", ec="none"))
    # north wall seen beyond, with its arched windows
    ax.add_patch(Rectangle((0, 0), WH_L, EAVES, fc="#e9cbbd", ec=INK, lw=0.8))
    round_heads(ax, "#a9c7d6")
    # cut gables and roof
    ax.add_patch(Rectangle((-0.5, 0), 0.5, RIDGE, fc=BRICK, ec=INK, lw=1))     # cut on the ridge line
    ax.add_patch(Rectangle((WH_L, 0), 0.5, RIDGE, fc=BRICK, ec=INK, lw=1))
    ax.add_patch(Rectangle((-0.6, RIDGE - 0.35), WH_L + 1.2, 0.35, fc="#555", ec=INK, lw=0.8))
    label(ax, 16, RIDGE + 0.5, "ridge beam (steel), +11.40; HEA rafters every 4 m down to the eaves, timber deck above", fontsize=7)
    for i in range(9):
        ax.plot([i * 4, i * 4], [EAVES, RIDGE - 0.35], color="#444", lw=1.4)
    ax.plot([0, WH_L], [EAVES, EAVES], color=INK, lw=0.6, ls=(0, (4, 2)))
    # gallery: kept 1928 floor, timber joists on steel beams
    ax.add_patch(Rectangle((0, GALLERY - 0.35), GALLERY_DEPTH, 0.35, fc="#b48a5a", ec=INK, lw=1))
    for i in range(4):
        ax.add_patch(Rectangle((i * 4 - 0.1 if i else 0, GALLERY - 0.65), 0.2, 0.3, fc="#555", ec=INK, lw=0.5))
    ax.plot([GALLERY_DEPTH, GALLERY_DEPTH], [GALLERY, GALLERY + 1.1], color=INK, lw=1.4)
    ax.plot([0, GALLERY_DEPTH], [GALLERY + 1.1, GALLERY + 1.1], color=INK, lw=1.0)
    label(ax, 6, GALLERY + 2.0, "GALLERY +4.20: café and events\nkept 1928 floor: timber joists on steel beams", fontsize=7.5)
    label(ax, 6, 2.0, "under the gallery: lower space,\nclear height about 3.6 m", fontsize=7)
    # stair and lift
    xs = np.linspace(STAIR[0], STAIR[1], 25)
    zs = np.linspace(GALLERY, 0, 25)
    for i in range(24):
        ax.plot([xs[i], xs[i + 1], xs[i + 1]], [zs[i], zs[i], zs[i + 1]], color=INK, lw=0.8)
    ax.plot(xs, zs + 1.1, color=INK, lw=1)
    ax.vlines(xs, zs, zs + 1.1, color=INK, linewidths=.4)
    label(ax, 17.1, 3.6, "steel stair and rail", fontsize=7)
    label(ax, 13.0, GALLERY + 3.1, "(glazed lift on the south side,\nbehind the viewer)", fontsize=6.5, color=MID)
    # bridge arriving through the west gable
    bridge_section(ax, -9, 4.5, GALLERY)
    ax.add_patch(Rectangle((-0.5, GALLERY), 0.5, 2.6, fc="white", ec=INK, lw=0.6))
    label(ax, -3.5, GALLERY + 4.4, "bridge: floor falls 0.30 m\nfrom +4.50 (Building A) to +4.20", fontsize=7)
    label(ax, 22, 5.5, "DOUBLE-HEIGHT MARKET HALL", fontsize=9, weight="bold")
    for z, n in ((0, "±0.00"), (GALLERY, "+4.20 gallery"), (EAVES, "+8.40 eaves"), (RIDGE, "+11.40 ridge")):
        ax.plot([WH_L + 0.8, WH_L + 2.0], [z, z], color=INK, lw=0.6)
        ax.text(WH_L + 2.2, z, n, va="center", fontsize=7.5)
    label(ax, -0.25, -1.2, "west gable", fontsize=7)
    label(ax, WH_L + 0.25, -1.2, "east gable", fontsize=7)
    ax.set_xlim(-10, 40)
    ax.set_ylim(-1.8, 13.2)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · warehouse long section, looking north (sketch)", loc="left", fontsize=12, weight="bold")
    save(fig, "harbour-warehouse-section")


def warehouse_interior_view():
    """Cross-section through the hall at x = 20 m, looking west at the gallery end.
    Looking west, north is on the right."""
    fig, ax = plt.subplots(figsize=(10, 7.4))
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((-1.5, -0.5), WH_W + 3, 0.5, fc="#ccc", ec="none"))
    # The west gable bridge pair replaces the single upper arch.
    ax.add_patch(Polygon([[0, 0], [WH_W, 0], [WH_W, EAVES], [WH_W / 2, RIDGE], [0, EAVES]], fc="#d9a184", ec=INK, lw=1))
    for y in (5.9, 7.0):
        ax.add_patch(Rectangle((y, GALLERY), 1.10, 2.6, fc="#cfe4ee", ec=INK, lw=1.2))
    label(ax, 7.0, GALLERY + 3.95, "glazed bridge from Building A,\narriving onto the gallery floor", fontsize=7.5)
    # roof structure: rafters on the cut line, ridge beam, timber deck
    ax.plot([0, WH_W / 2, WH_W], [EAVES, RIDGE, EAVES], color="#333", lw=3)
    ax.plot([-0.6, WH_W / 2, WH_W + 0.6], [EAVES + 0.2, RIDGE + 0.25, EAVES + 0.2], color="#b48a5a", lw=3)
    ax.add_patch(Rectangle((WH_W / 2 - 0.2, RIDGE - 0.45), 0.4, 0.45, fc="#333", ec="none"))
    label(ax, 7.0, RIDGE + 1.1, "steel rafters on a steel ridge beam, timber deck", fontsize=7.5)
    # the long walls, cut, with arched windows seen in their reveals
    for x0 in (-0.5, WH_W):
        ax.add_patch(Rectangle((x0, 0), 0.5, EAVES, fc=BRICK, ec=INK, lw=1))
    # the gallery front, 12 m in front of the gable: its edge beam, the floor and the guard rail
    ax.add_patch(Rectangle((0, GALLERY - 0.35), WH_W, 0.35, fc="#8a6a45", ec=INK, lw=1))
    ax.plot([LIFT[3] + .025, STAIR[2]], [GALLERY + 1.1, GALLERY + 1.1], color=INK, lw=1.4)
    for y in np.linspace(LIFT[3] + .025, STAIR[2], 88):
        ax.plot([y, y], [GALLERY, GALLERY + 1.1], color=INK, lw=0.35)
    ax.add_patch(Rectangle((6.88, 0), 0.24, GALLERY - 0.35, fc="#444", ec="none"))
    label(ax, 7.0, GALLERY + 2.95, "GALLERY +4.20 · café and events", fontsize=7.5, weight="bold")
    label(ax, 7.0, 2.2, "lower space under the gallery\n(old timber joists on steel beams overhead)", fontsize=7)
    # stair on the north (right), lift on the south (left)
    ax.vlines(STAIR[2:], GALLERY, GALLERY + 1.1, color=INK, linewidths=1.)
    for k in range(25):
        z = GALLERY * k / 24
        ax.plot([STAIR[2], STAIR[3]], [z, z], color="#666", lw=0.5)
    ax.add_patch(Rectangle((STAIR[2], 0), STAIR[3] - STAIR[2], GALLERY, fc="none", ec=INK, lw=1, hatch="---"))
    label(ax, (STAIR[2] + STAIR[3]) / 2, GALLERY + 1.65, "steel stair", fontsize=7)
    ax.add_patch(Rectangle((LIFT[2], 0), LIFT[3] - LIFT[2], 8.18, fc=GLASS, ec=INK, lw=1.2, alpha=0.9))
    ax.add_patch(Rectangle((1.06, 0), 1.10, 2.20, fc="none", ec=INK, lw=.7))
    ax.plot(LIFT[2:], [GALLERY, GALLERY], color=INK, lw=.8)
    label(ax, (LIFT[2] + LIFT[3]) / 2, 7.70, "630 kg lift", fontsize=7)
    # stalls in the double-height hall, in front of the gallery
    for y in (5.0, 9.0):
        ax.add_patch(Rectangle((y - 1.4, 0), 2.8, 1.0, fc="#e2c99a", ec=INK, lw=0.8))
        ax.add_patch(Polygon([[y - 1.6, 2.2], [y + 1.6, 2.2], [y + 1.4, 1.9], [y - 1.4, 1.9]], fc="#e2c99a", ec=INK, lw=0.6))
        ax.plot([y - 1.3, y - 1.3], [1.0, 1.9], color=INK, lw=0.6)
        ax.plot([y + 1.3, y + 1.3], [1.0, 1.9], color=INK, lw=0.6)
    label(ax, 7.0, -1.3, "market stalls in the double-height hall, in front of the gallery", fontsize=7)
    for z, n in ((0, "±0.00"), (GALLERY, "+4.20 gallery"), (EAVES, "+8.40 eaves"), (RIDGE, "+11.40 ridge")):
        ax.plot([WH_W + 0.8, WH_W + 1.8], [z, z], color=INK, lw=0.6)
        ax.text(WH_W + 2.0, z, n, va="center", fontsize=7.5)
    label(ax, -0.3, -1.3, "south", fontsize=7, color=MID)
    label(ax, WH_W + 0.3, -1.3, "north", fontsize=7, color=MID)
    ax.set_xlim(-2.5, 20.5)
    ax.set_ylim(-2.0, 13.2)
    ax.axis("off")
    ax.set_title("Rheinhafen Quarter · warehouse cross-section looking west at the gallery end (sketch, 14 m wide)", loc="left", fontsize=11, weight="bold")
    save(fig, "harbour-warehouse-interior-view")


if __name__ == "__main__":
    harbour_site()
    building_a_south()
    building_a_north()
    warehouse_south()
    warehouse_interior_plan()
    warehouse_long_section()
    warehouse_interior_view()
    harbour_massing()
    kmu_south()
    print("written:", sorted(p.name for p in HERE.glob("*.png")))
