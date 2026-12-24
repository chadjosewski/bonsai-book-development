import sys, math
import os; sys.path.insert(0, "/home/claude/tools/fig"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg import *
import layout as L
D = L.D
sc = 9.0; W, H = 1200, 720
ox, oy = 150, 560
X = lambda x: ox + x * sc
Y = lambda y: oy - y * sc
s = SVG(W, H)
def R(a, b, c, d, **kw): s.rect(X(a), Y(d), (c - a) * sc, (d - b) * sc, **kw)
p = D.plot_boundary(); xa, ya = p[0]; xb, yb = p[2]
# surroundings
R(xa - 14, ya - 14, xb + 14, ya, fill="#e4e4e4", stroke="none")                   # street
s.text(X((xa + xb) / 2), Y(ya - 8) + 4, "Hafenstraße (street), ±0.00 = 107.50 m NHN", anchor="middle", fill="#555555")
R(xa - 14, yb, xb + 14, yb + 14, fill="#cfe0f1", stroke="none")                   # quay
s.text(X((xa + xb) / 2), Y(yb + 7) + 4, "Quay and harbour basin, ground −0.80 at the quay edge", anchor="middle", fill="#3d6b99")
for a, b, lab in [(xa - 14, xa, "neighbour")]:
    R(a, ya, b, yb, fill="#f4f4f4", stroke="none")
    s.add(f'<text x="{X((a+b)/2):.1f}" y="{Y((ya+yb)/2):.1f}" text-anchor="middle" fill="#888" font-size="12" transform="rotate(-90 {X((a+b)/2):.1f} {Y((ya+yb)/2):.1f})">{lab} (not in the brief)</text>')
s.poly([(X(x), Y(y)) for x, y in p], stroke=INK, width=1.6, dash="10 5")
s.text(X(xa) + 6, Y(yb) + 16, f"plot {D.PLOT[0]:g} × {D.PLOT[1]:g} m", size=11, fill="#555555")
# yard surfaces
R(0, D.FOOTPRINT_A[1], 48, yb, fill="#f2efe8", stroke="none")
R(48, 0, 57, yb, fill="#ece7dc", stroke="none")
R(57, D.FOOTPRINT_B[1], xb, yb, fill="#f2efe8", stroke="none")
R(xa, yb - 3.0, xb, yb, fill="#dfeccf", stroke="none")
s.text(X(47), Y(yb - 1.5) + 4, "planted strip on the quay edge", anchor="middle", size=10, fill="#4f6b33")
# basement outline
R(0, 0, 48, 32, stroke=GREY, dash="6 4", width=1.0)
s.text(X(1), Y(32) - 5, "basement B1 below (48 × 32 m)", size=10, fill="#666666")
# buildings
R(0, 0, 48, D.FOOTPRINT_A[1], fill=LIGHT, stroke=BLUE, width=1.8)
s.text(X(24), Y(8.4) + 4, "Building A, 6 storeys over B1", anchor="middle", weight="bold", fill=BLUE)
bx, by = D.ORIGIN_B; fb = D.FOOTPRINT_B
R(bx, by, bx + fb[0], by + fb[1], fill="#f1e3c8", stroke="#9a6b2f", width=1.8)
s.text(X(bx + fb[0] / 2), Y(7) + 4, "Building B, warehouse (market hall)", anchor="middle", weight="bold", fill="#7a5320")
ends = [(x, y + side * D.BRIDGE_WIDTH / 2) for x, y, side in
        [(48, D.BRIDGE_START[1], 1), (57, D.BRIDGE_END[1], 1),
         (57, D.BRIDGE_END[1], -1), (48, D.BRIDGE_START[1], -1)]]
points = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in ends)
s.add(f'<polygon points="{points}" fill="{ORANGE}" stroke="{ORANGE}" fill-opacity="0.45"/>')
s.text(X(52.5), Y(D.BRIDGE_Y + 1.5) - 4, "bridge at L1", anchor="middle", size=10, fill="#a85a10")
s.text(X(52.5), Y(3), "forecourt", anchor="middle", size=11)
s.text(X(52.5), Y(3) + 13, "9.0 m", anchor="middle", size=10, fill="#666666")
# alley east of the plot
R(xb, ya - 14, xb + 6, yb + 14, fill="#e4e4e4", stroke="none")
s.add(f'<text x="{X(xb+3):.1f}" y="{Y((ya+yb)/2):.1f}" text-anchor="middle" fill="#555" font-size="12" transform="rotate(-90 {X(xb+3):.1f} {Y((ya+yb)/2):.1f})">public alley, 6 m</text>')
# path beside the warehouse and the surface bays off the alley
for a_, b_, c_, d_ in L.surface:
    R(a_, b_, c_, d_, stroke=GREY, width=0.8, fill="#e7f0e3" if d_ - b_ > 3 else "none")
s.text(X(L.EAST - 2.5), Y(14) - 5, "5 bays", anchor="middle", size=10)
# ramps: under the podium and open, and the driveway
for y0, y1 in (L.lane_in, L.lane_out):
    R(L.x_bot, y0, 48, y1, fill="#dde6f7", stroke=BLUE, dash="4 3", width=1.0)
    R(48, y0, L.x_top, y1, fill="#c9d8f2", stroke=BLUE, width=1.2)
R(L.x_top, L.lane_out[0], L.EAST, L.lane_in[1], fill="#e6e6e6", stroke=GREY, width=0.8)
ym_in, ym_out = sum(L.lane_in) / 2, sum(L.lane_out) / 2
s.text(X((48 + L.x_top) / 2), Y(ym_in) + 4, "ramp in, down", anchor="middle", size=10, fill=BLUE)
s.text(X((48 + L.x_top) / 2), Y(ym_out) + 4, "ramp out, up", anchor="middle", size=10, fill=BLUE)
s.text(X((L.x_top + L.EAST) / 2), Y(L.lane_in[1]) - 5, "driveway", anchor="middle", size=10)
# vehicle route: street, alley, driveway
g = "#1a7f37"
s.poly([(X(xb + 4.5), Y(ya - 6)), (X(xb + 4.5), Y(ym_in)), (X(L.x_top + 0.5), Y(ym_in))], stroke=g, width=2.4, closed=False, dash="9 5")
s.line(X(L.x_top + 4), Y(ym_in), X(L.x_top + 0.5), Y(ym_in), color=g, width=2.4, arrow="g")
s.line(X(xb + 1.5), Y(ya - 3), X(xb + 1.5), Y(ya - 6), color=g, width=2.4, arrow="g")
s.poly([(X(L.x_top + 0.5), Y(ym_out)), (X(xb + 1.5), Y(ym_out)), (X(xb + 1.5), Y(ya - 6))], stroke=g, width=2.4, closed=False, dash="9 5")
s.text(X(xb + 7), Y(ya - 6) + 4, "cars in and out", size=10, fill=g)
s.text(X(52.5), Y(-1.2), "fire access, deliveries", anchor="middle", size=10, fill="#555555")
# trees, indicative
for tx, ty, kept in [(10, 38.5, True), (30, 38.5, True), (64, 38.5, True), (82, 38.5, True)]:
    s.circle(X(tx), Y(ty), 3.0 * sc, fill="#cfe3bd" if kept else "none", stroke="#4f6b33", width=1.0)
s.text(X(20), Y(38.5) + 4, "plane trees (kept)", anchor="middle", size=10, fill="#4f6b33")
# yard labels
s.text(X(24), Y(23) + 4, "yard over the basement", anchor="middle", size=11, fill="#555555")
# north arrow (project north up; true north 1.80° west)
cx, cy = X(108), Y(34)
s.line(cx, cy + 30, cx, cy - 30, color=GREY, width=1.2, arrow="g"); s.text(cx + 6, cy - 24, "project N", size=10, fill=GREY)
a = math.radians(-D.TRUE_NORTH)
s.line(cx, cy + 30, cx + 60 * math.sin(a), cy + 30 - 60 * math.cos(a), color=INK, width=1.6, arrow="k")
s.text(cx + 60 * math.sin(a) - 6, cy + 30 - 60 * math.cos(a) + 12, "true N", anchor="end", size=10, weight="bold")
# scale bar
sx = X(xa); sy = H - 18
for i in range(4):
    s.rect(sx + i * 5 * sc, sy - 6, 5 * sc, 6, fill=INK if i % 2 == 0 else "#ffffff", stroke=INK, width=0.8)
s.text(sx, sy - 10, "0", size=10); s.text(sx + 20 * sc, sy - 10, "20 m", size=10, anchor="middle")
s.text(W / 2, 22, "Site plan: the Rheinhafen Quarter and how cars reach the car park", anchor="middle", weight="bold")
s.save("/tmp/site.svg"); print("ok")
