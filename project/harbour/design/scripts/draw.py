import sys, math
import os; sys.path.insert(0, "/home/claude/tools/fig"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg import *
import layout as L

GREEN = "#1a7f37"
# ---------- plan: B1, the ramps, the driveway and the alley ----------
sc = 11.5; W, H = 1300, 560
ox, oy = 60, 450
X = lambda x: ox + x * sc; Y = lambda y: oy - y * sc
s = SVG(W, H)
def R(a, b, c, d, **kw): s.rect(X(a), Y(d), (c - a) * sc, (d - b) * sc, **kw)
# ground east of the basement: warehouse, path, surface bays, alley
R(L.WH0, 0, L.WH1, L.D.FOOTPRINT_B[1], fill="#f1e3c8", stroke="#9a6b2f", width=1.2)
s.text(X(52.5), Y(7) + 4, "forecourt", anchor="middle", size=10, fill="#555555")
s.text(X((L.WH0 + L.WH1) / 2), Y(7) + 4, "warehouse (market hall)", anchor="middle", size=11, fill="#7a5320")
R(L.ALLEY[0], -3, L.ALLEY[1], 34, fill="#e4e4e4", stroke="none")
s.text(X(sum(L.ALLEY) / 2), Y(16.5) + 4, "alley", anchor="middle", size=11, fill="#555555")
s.line(X(L.EAST), Y(-3), X(L.EAST), Y(34), color=INK, width=1.2, dash="10 5")
s.text(X(L.EAST) - 4, Y(33.2), "east boundary", anchor="end", size=10)
for a, b, c, d in L.surface:
    R(a, b, c, d, stroke=GREY, width=0.8, fill="#e7f0e3" if d - b > 3 else "none")
s.text(X(L.EAST - 2.5), Y(14.0) - 6, "5 bays", anchor="middle", size=10)
R(L.WH1, 0, L.EAST - L.STALL_D, L.D.FOOTPRINT_B[1], fill="#f4f4f4", stroke="none")
R(*L.drive[:2], L.drive[2], L.drive[3], fill="#eeeeee", stroke=GREY, width=0.8)
s.text(X((L.x_top + L.EAST) / 2), Y(L.lane_in[1]) - 6, f"driveway {L.EAST - L.x_top:.1f} m, level", anchor="middle", size=10)
# basement
R(0, 0, 48, 32, fill="#b8b8b8", stroke=INK)
R(L.X0, L.Y0, L.X1, L.Y1, fill="#ffffff", stroke=INK, width=0.8)
for t, x in L.D.GRID_X.items():
    s.line(X(x), Y(-1.2), X(x), Y(33.2), color="#bbbbbb", width=0.6, dash="6 3 2 3")
    s.text(X(x), Y(-2.2), t, anchor="middle", size=11, fill=GREY)
for t, y in L.D.GRID_Y.items():
    s.line(X(-1.2), Y(y), X(49.2), Y(y), color="#bbbbbb", width=0.6, dash="6 3 2 3")
    s.text(X(-2.6), Y(y) + 4, t, anchor="middle", size=11, fill=GREY)
s.text(X(-2.6), Y(L.ROW) + 4, f"{L.ROW:g}", anchor="middle", size=9, fill=GREY)
# aisles and links
for a, b, c, d in [(L.X0, L.aisle_n[0], L.x_bot, L.aisle_n[1]), (L.TURN[0], L.lane_in[0], L.x_bot, L.Y1),
                   (L.link_w[0], L.aisle_s[0], L.link_e[1], L.aisle_s[1]),
                   (L.link_w[0], L.aisle_s[1], L.link_w[1], L.aisle_n[0]),
                   (L.link_e[0], L.aisle_s[1], L.link_e[1], L.link_top[1]), (L.DIV_X0, L.link_top[0], L.link_e[1], L.link_top[1])]:
    R(a, b, c, d, fill="#eef2f8", stroke="none")
for name, (a, b, c, d) in L.rooms.items():
    R(a, b, c, d, fill="#f3efe6", stroke=GREY, width=0.8)
    s.text(X((a + c) / 2), Y((b + d) / 2) + 4, "plant", anchor="middle", size=10, fill="#6b5a2e")
# ramps: under the slab (inside) and open (outside)
for (y0, y1) in (L.lane_in, L.lane_out):
    R(L.x_bot, y0, 48, y1, fill="#dde6f7", stroke=BLUE, width=1.0)
    R(48, y0, L.x_top, y1, fill="#c9d8f2", stroke=BLUE, width=1.2)
    for xx in (L.x_s, L.x_c):
        s.line(X(xx), Y(y0), X(xx), Y(y1), color=BLUE, width=0.7, dash="3 2")
R(L.DIV_X0, L.Y_DIV[0], L.x_top, L.Y_DIV[1], fill="#b8b8b8", stroke=INK, width=0.8)          # wall between the ramps
R(48, L.Y1, L.x_top, L.Y1 + 0.3, fill="#b8b8b8", stroke=INK, width=0.8)                      # retaining walls of the cut
R(48, L.lane_out[0] - 0.3, L.x_top, L.lane_out[0], fill="#b8b8b8", stroke=INK, width=0.8)
ym_in, ym_out = sum(L.lane_in) / 2, sum(L.lane_out) / 2
s.line(X(L.x_top - 0.5), Y(ym_in), X(L.x_bot + 0.5), Y(ym_in), color=INK, width=1.4, arrow="k")
s.line(X(L.x_bot + 0.5), Y(ym_out), X(L.x_top - 0.5), Y(ym_out), color=INK, width=1.4, arrow="k")
s.text(X((L.x_s + L.x_c) / 2 + 3), Y(ym_in) - 6, "IN, DOWN 15 %", anchor="middle", size=11, weight="bold")
s.text(X((L.x_s + L.x_c) / 2 + 3), Y(ym_out) - 6, "OUT, UP 15 %", anchor="middle", size=11, weight="bold")
s.line(X(48), Y(L.lane_out[0] - 1.6), X(48), Y(L.Y1 + 1.6), color=RED, width=1.6, dash="7 4")
s.text(X(48) + 4, Y(L.lane_out[0] - 1.6) + 12, "podium edge: 2.50 m clear", size=10, fill=RED)
s.text(X(L.x_top) + 4, Y(L.Y1 + 0.3) - 6, "top ±0.00", size=10, fill=BLUE)
s.text(X(L.x_bot) - 4, Y(L.Y1) - 6, "foot −3.40", anchor="end", size=10, fill=BLUE)
# cores and columns
for a, b, c, d in L.cores:
    R(a, b, c, d, fill="#b8b8b8", stroke=INK)
    s.text(X((a + c) / 2), Y((b + d) / 2) + 4, "core", anchor="middle", size=11)
for cx, cy in L.cols:
    R(cx - .2, cy - .2, cx + .2, cy + .2, fill=INK, stroke=INK, width=0.5)
# stalls
n = 0
for kind, (a, b, c, d) in L.stalls:
    n += 1
    if kind.startswith("90"):
        R(a, b, c, d, stroke=GREY, width=0.8, fill="#e7f0e3" if kind == "90A" else "none")
    else:
        dx = 5 * math.cos(math.radians(45)); p = 2.5 / math.sin(math.radians(45)); top = b + 5 * math.sin(math.radians(45))
        s.poly([(X(a + dx), Y(b)), (X(a + dx + p), Y(b)), (X(a + p), Y(top)), (X(a), Y(top))], stroke=GREY, width=0.8)
    s.text(X((a + c) / 2), Y((b + d) / 2) + 4, str(n), anchor="middle", size=9, fill=GREY)
# traffic
s.line(X(4.0), Y(L.aisle_n[0] - 0.4), X(4.0), Y(L.aisle_s[1] + 0.6), color=BLUE, width=1.4, arrow="b")
s.line(X(10), Y(8.4), X(36), Y(8.4), color=BLUE, width=1.4, arrow="b")
s.line(X(43.9), Y(L.aisle_s[1] + 0.6), X(43.9), Y(18.0), color=BLUE, width=1.4, arrow="b")
s.line(X(43.0), Y(18.7), X(33.5), Y(18.7), color=BLUE, width=1.4, arrow="b")
s.text(X(23), Y(8.4) - 6, "one-way, 4.4 m, 45° bays", anchor="middle", size=11, fill=BLUE)
s.text(X(15.5), Y(sum(L.aisle_n) / 2) + 4, "two-way aisle 5.5 m, 90° bays", anchor="middle", size=11, fill=BLUE)
s.text(X(sum(L.TURN) / 2), Y(29.2) + 4, "turning", anchor="middle", size=10, fill=BLUE)
s.text(X(sum(L.TURN) / 2), Y(29.2) + 17, "area", anchor="middle", size=10, fill=BLUE)
# route from the alley
s.line(X(L.ALLEY[1] - 1.5), Y(-2.5), X(L.ALLEY[1] - 1.5), Y(ym_in), color=GREEN, width=2.0, dash="8 4")
s.line(X(L.ALLEY[1] - 1.5), Y(ym_in), X(L.x_top + 0.5), Y(ym_in), color=GREEN, width=2.0, dash="8 4", arrow="g")
s.line(X(L.x_top + 0.5), Y(ym_out), X(L.ALLEY[0] + 1.5), Y(ym_out), color=GREEN, width=2.0, dash="8 4")
s.line(X(L.ALLEY[0] + 1.5), Y(ym_out), X(L.ALLEY[0] + 1.5), Y(-2.5), color=GREEN, width=2.0, dash="8 4", arrow="g")
s.text(W / 2, 24, f"B1 car park, ramps and access from the alley: {len(L.stalls)} spaces in B1 (one accessible, green), 5 at the surface",
       anchor="middle", weight="bold")
s.save("/tmp/b1-plan.svg")

# ---------- long section along the inbound ramp ----------
sx_, sz_ = 24.0, 60.0
W2, H2 = 1100, 420
x_a, x_b = L.x_bot - 5, L.x_top + 8
X2 = lambda x: 60 + (x - x_a) * sx_
Z2 = lambda z: 130 - z * sz_
t = SVG(W2, H2)
t.rect(X2(x_a), Z2(0), (48 + L.W - x_a) * sx_, 0.25 * sz_, fill="#b8b8b8", stroke=INK, width=0.8)     # podium
t.text(X2(x_a) + 4, Z2(0) - 6, "podium ±0.00, soffit −0.25", size=10)
t.rect(X2(x_a), Z2(L.B1), (48 - x_a) * sx_, 0.4 * sz_, fill="#b8b8b8", stroke=INK, width=0.8)       # raft
t.text(X2(x_a) + 4, Z2(L.B1) + 40, "B1 −3.40 (3.15 m clear to the soffit)", size=10)
pts = []; xx = x_a
while xx <= x_b + 1e-9:
    pts.append((X2(xx), Z2(L.z(xx)))); xx += 0.05
t.poly(pts, stroke=BLUE, width=2.2, closed=False)
t.line(X2(L.x_top), Z2(0), X2(x_b), Z2(0), color=INK, width=1.6)
t.text(X2(x_b) - 4, Z2(0) - 8, "driveway ±0.00, on to the alley", size=10, anchor="end")
t.line(X2(48), Z2(-0.25), X2(48), Z2(L.z_wall), color=RED, width=1.0, arrow="r", start_arrow=True)
t.text(X2(48) + 8, Z2(-1.5), "2.50 m clear at the podium's edge", size=10, fill=RED)
t.text(X2(48) + 8, Z2(-1.5) + 13, f"ramp at {L.z_wall:.2f}", size=10, fill=RED)
for a, b, lab in [(L.x_bot, L.x_s, "2.50 m at 7.5 %"), (L.x_s, L.x_c, f"{L.L_main:.2f} m at 15 %"), (L.x_c, L.x_top, "1.50 m at 7.5 %")]:
    m = (a + b) / 2
    t.text(X2(m) - (0 if a > L.x_bot else 30), Z2(L.z(m)) + (22 if a > L.x_bot else -12), lab, anchor="middle", size=11, weight="bold")
    t.line(X2(a), Z2(L.z(a)) - 6, X2(a), Z2(L.z(a)) - 22, color=GREY, width=0.6)
t.line(X2(L.x_top), Z2(0) - 6, X2(L.x_top), Z2(0) - 22, color=GREY, width=0.6)
y_dim = Z2(L.B1) + 70
for a, b, lab in [(L.x_bot, 48, f"{48 - L.x_bot:.1f} m under the podium"), (48, L.x_top, f"{L.x_top - 48:.1f} m open, between retaining walls with 1.10 m guards")]:
    t.line(X2(a), y_dim, X2(b), y_dim, color=INK, width=0.8, arrow="k", start_arrow=True)
    t.text(X2((a + b) / 2), y_dim - 6, lab, anchor="middle", size=10)
t.text(W2 / 2, 22, "Long section along the inbound ramp, looking north (west on the left); vertical scale 2.5×", anchor="middle", weight="bold")
t.save("/tmp/b1-ramp-section.svg")
print("ok")
