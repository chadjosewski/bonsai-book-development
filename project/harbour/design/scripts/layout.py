"""B1 car park, twin ramps and access from the alley: layout, checks and numbers for the design note.

Scheme approved by the author on 2026-12-14: two ramps side by side along the north wall (in on the
north, out on the south), entered from a driveway off a public alley east of the plot; B1 stays at
-3.40; 2.50 m clear where the ramps pass under the podium's edge; five surface bays east of the
warehouse, off the alley. Building A's structure (grid, cores) is as modelled; only the podium's
column row under the yard moves, into the line between the ramps.
"""
import math, json, sys
sys.path.insert(0, "/home/claude/bonsai-book-v2/project/harbour/build")
import definitions as D

W = D.thickness("BW-300")                 # 0.3
X0, X1, Y0, Y1 = W, 48 - W, W, 32 - W     # inside faces of the basement walls
B1, YARD, POD = -3.40, 0.00, D.thickness("SL-250")
soffit = YARD - POD                        # -0.25
COL = 0.4

# ---------------------------------------------------------------- ramps
G, TC, TS = 0.15, 1.5, 2.5                # gradient; crest and sag transitions at half the gradient (GaVO BW § 3(4))
CLEAR = 2.50                               # headroom where the ramps pass under the podium's edge (x = 48)
STALL_D = 5.0
Y_DIV = D.RAMP_DIVIDER                     # 26.4-26.7: the wall between the ramps (BW-300)
ROW = D.BASEMENT_COLUMN_ROW                # 26.5: the podium's column row, moved from 24.4
lane_in = D.RAMP_IN                        # 26.7-31.7, 5.0 m, westbound, down
lane_out = D.RAMP_OUT                      # 20.9-26.4, 5.5 m, eastbound, up; lines up with the aisle
rise = YARD - B1
drop_t = (TC + TS) * G / 2
L_main = (rise - drop_t) / G
z_wall = soffit - CLEAR                    # -2.75 at the east wall
x_c = 48 + (YARD - TC * G / 2 - z_wall) / G
x_top = x_c + TC
x_s = x_c - L_main
x_bot = x_s - TS

def z(x):
    if x >= x_top: return YARD
    if x >= x_c: return YARD - (x_top - x) * G / 2
    if x >= x_s: return YARD - TC * G / 2 - (x_c - x) * G
    if x >= x_bot: return YARD - TC * G / 2 - L_main * G - (x_s - x) * G / 2
    return B1

assert abs(z(48) - z_wall) < 1e-9
assert all(abs(a - b) < 1e-9 for a, b in zip((x_bot, x_s, x_c, x_top), [p[0] for p in D.ramp_profile()]))

# ---------------------------------------------------------------- site east of the basement
WH0, WH1 = D.ORIGIN_B[0], D.ORIGIN_B[0] + D.FOOTPRINT_B[0]       # warehouse 57-89
EAST = -D.WEST_MARGIN + D.PLOT[0]                                # east boundary, 96.5
ALLEY = (EAST, EAST + 6.0)                                       # public alley, outside the plot
drive = (x_top, lane_out[0], EAST, lane_in[1])                   # driveway, both lanes
surface = []                                                     # nose-in bays off the alley
yy = 0.3
for w in (3.5, 2.5, 2.5, 2.5, 2.5):                              # accessible bay at the street end
    surface.append((EAST - STALL_D, yy, EAST, yy + w)); yy += w
assert yy <= D.FOOTPRINT_B[1] + 1e-9
path_e = EAST - STALL_D - WH1                                    # footpath beside the warehouse's east wall

# ---------------------------------------------------------------- B1 structure, as modelled except the moved row
cols = []
for xt, x in D.GRID_X.items():
    for yt, y in list(D.GRID_Y.items()) + [("", ROW)]:
        tag = f"{xt}/{yt}"
        if yt and tag in D.core_intersections():
            continue
        inset = W + COL / 2
        cx = x + inset if xt == "1" else x - inset if xt == "7" else x
        cy = y + inset if yt == "A" else y
        cols.append((cx, cy))
core_top = 16.8 - D.thickness("EW-385") + W                     # 16.665
cores = [(8, 10.8, 16, core_top), (32, 10.8, 40, core_top)]

# ---------------------------------------------------------------- circulation
TURN = (24.2, 31.5)                        # turning area west of the ramps' wall (Chad's 7.6 m); no columns in it
DIV_X0 = D.RAMP_WALL_X0                           # the wall between the ramps runs on, level, to here, carrying the columns at x 32 and 40
aisle_n = (lane_out[0], lane_out[1])       # 20.8-26.3, two-way, 90° bays on the north side
aisle_s = (6.2, 10.6)                      # one-way eastbound, 45° bays along the south wall
link_w = (X0, 8.0 - COL / 2)               # one-way southbound, west of the west core
link_e = (40.0 + COL / 2, X1)              # one-way northbound, east of the east core
link_top = (core_top, lane_out[0])         # one-way westbound over the east core, x 31.5-47.7
rooms = {
    "Plant: district heating and the sprinkler valve set": (X0, Y0, 8.0 - COL / 2, 5.6),
    "Plant: main switchboard": (40.0 + COL / 2, Y0, X1, 5.6),
}

def hit(a, b):
    return a[0] < b[2] - 1e-9 and b[0] < a[2] - 1e-9 and a[1] < b[3] - 1e-9 and b[1] < a[3] - 1e-9
obst = [(cx - COL / 2, cy - COL / 2, cx + COL / 2, cy + COL / 2) for cx, cy in cols] + cores + list(rooms.values())

stalls = []
def row90(x_from, x_to, ya, yb, width=2.5, first=None):
    x = x_from
    while x + width <= x_to + 1e-6:
        w = first if first and not stalls_in(ya) else width
        r = (x, ya, x + w, yb)
        if any(hit(r, o) for o in obst):
            x += 0.05; continue
        stalls.append(("90A" if w != width else "90", r)); x += w
def stalls_in(ya):
    return any(k.startswith("90") and r[1] == ya for k, r in stalls)

# north band: nose to the new column row, west of the turning area; a column must stand at a line
# between two bays, never across a bay's mouth, so the columns count as obstacles 0.3 m into the band
obst += [(cx - COL / 2, lane_in[0], cx + COL / 2, lane_in[0] + 0.3) for cx, cy in cols if cy == ROW]
row90(X0, TURN[0], lane_in[0], Y1, first=3.5)
# south of the north aisle, between the cores; the D-row column stands in the line between two bays
row90(16.0, DIV_X0, aisle_n[0] - STALL_D, aisle_n[0])
# 45° bays along the south wall, as before, served by the one-way aisle
pitch = 2.5 / math.sin(math.radians(45)); depth45 = 5 * math.sin(math.radians(45)) + 2.5 * math.cos(math.radians(45))
x = 8.0 - 0.2 + 0.1
while x + pitch + 1.77 <= 40.0 + 0.2:
    stalls.append(("45", (x, Y0, x + pitch + 1.77, Y0 + depth45))); x += pitch

n90 = sum(1 for k, _ in stalls if k.startswith("90"))
n45 = sum(1 for k, _ in stalls if k == "45")
res = dict(x_top=x_top, x_c=x_c, x_s=x_s, x_bot=x_bot, L_main=L_main, plan_length=x_top - x_bot,
           outside=x_top - 48, inside=48 - x_bot, z_wall=z_wall, lane_in=lane_in, lane_out=lane_out, row=ROW,
           drive_length=EAST - x_top, drive_width=lane_in[1] - lane_out[0], east=EAST, path_e=path_e,
           stalls_90=n90, stalls_45=n45, accessible=sum(1 for k, _ in stalls if k == "90A"), total=len(stalls),
           surface=len(surface), slab_span_south=ROW - 16.8, slab_span_north=Y1 - ROW)
if __name__ == "__main__":
    print(json.dumps(res, indent=1, default=float))
