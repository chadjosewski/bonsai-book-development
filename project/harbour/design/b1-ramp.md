# B1 car park ramps: design note

**Status:** layout approved by Chad on 2026-12-14, from his sketch of two ramps side by side (`D:\Bonsai_Book\v2\project_files\parking_garage_fixed_design_01.dxf`) and the review that followed. Replaces the single-lane proposal of the same morning. The brief carries the site changes; the model doesn't have the ramps yet (Chapter 48 builds them).

**In short:** two ramps side by side along the basement's north wall, one in and one out, both at 15 %. Cars reach them from a public alley east of the plot, along a level driveway north of the warehouse. The ramps leave the basement through its east wall with 2.50 m of headroom under the podium's edge, so most of their length is an open cut in the yard, and B1 stays at −3.40. Separate in and out lanes meet the rule for a *Großgarage* (over 1000 m²) without traffic lights. B1 holds **21 spaces**, and five more stand at the surface beside the warehouse, off the alley.

## 1. The site

![Site plan: the plot, both buildings, the alley, the driveway and the ramps](site-plan.svg)

West to east along Hafenstraße:

- **A 1.5 m strip** to the west boundary, then the neighbouring plot.
- **Building A**, 48 m long, with the basement under it and under the yard behind it.
- **The forecourt**, 9.0 m wide, between the two buildings, now for the fire brigade and deliveries to the market hall only. The bridge crosses it at level 1, with about 3.7 m clear underneath *(check against the bridge's depth)*.
- **Building B**, the warehouse, 32 m long.
- **A 7.5 m strip** to the east boundary *(widened from 1.5 m)*: five nose-in bays, 5.0 m deep, opening onto the alley, and a 2.5 m path along the warehouse's east wall.
- **A public alley**, 6 m wide, outside the plot, running north from Hafenstraße. It isn't part of the model.

North of the buildings the yard runs to a planted strip on the quay edge. Over the basement it's the podium. North of the warehouse it carries the driveway, 29.4 m long and 10.8 m wide, from the alley to the top of the ramps. Cars come up the alley, turn west onto the driveway and drive straight down the inbound ramp; leaving, they drive up the outbound ramp, straight on to the alley and back to the street. Traffic keeps to the right and the two directions never cross. The four plane trees on the quay strip all stay.

**Open point: the yard's level.** The brief has the ground falling 0.80 m from the street to the quay, but the model's podium is flat at ±0.00. This note keeps the top of the ramps at ±0.00. If the driveway falls with the ground, the ramps get shorter.

## 2. Basis

| Item | Value | Source |
| --- | --- | --- |
| Yard | Top of the podium at ±0.00; soffit −0.25 (SL-250) | Model, `s02_basement.py` |
| B1 | Top of the raft at −3.40; 3.15 m clear to the soffit | Brief § 3 |
| Rise | 3.40 m | |
| Headroom at the podium's edge | 2.50 m, a standard door height | Chad, 2026-12-14 |
| Basement | 48.0 × 32.0 m outside, 300 mm walls; Building A's grid and cores as modelled | Brief § 4 |
| Podium columns | Move from y = 24.4 to **y = 26.5**, into the wall between the ramps and the fronts of the north bays *(proposed)* | Section 4 |
| Access | From the public alley east of the plot | Chad, 2026-12-14 |
| Rules | Garagenverordnung Baden-Württemberg (GaVO), §§ 2–5 | Section 5 |

## 3. The ramps

![Plan of B1 with the ramps, the driveway and the parking layout](b1-plan.svg)

| Item | Value |
| --- | --- |
| Position | Side by side along the north wall, from x = 67.08 (top, in the yard) to x = 42.42 (foot, in B1) |
| Inbound | North lane, 5.0 m wide (y 26.7 to 31.7); cars drive west, down |
| Outbound | South lane, 5.5 m wide (y 20.9 to 26.4), in line with the two-way aisle; cars drive east, up |
| Between them | A 300 mm wall (BW-300) carrying the podium east of x = 31.5 |
| Profile | 1.50 m at 7.5 % (crest), 20.67 m at 15 %, 2.50 m at 7.5 % (sag): **24.67 m** in plan |
| Where | **19.08 m open** in the yard, between retaining walls; **5.58 m** under the podium |
| Clear height | 2.50 m at the podium's edge (x = 48.0), where the ramps are at −2.75; 3.15 m in B1 |
| At the foot | Both lanes run on level, either side of their wall, to x = 31.5. West of the wall, a 7.6 m turning area (x 24.2 to 31.5) takes inbound cars south into the two-way aisle; the out lane is the aisle's own continuation |
| Pedestrians | Not allowed on the ramps, with a sign; people use the core stairs |

![Long section along the inbound ramp](b1-ramp-section.svg)

## 4. Construction

- An opening in the basement's east wall, from y = 20.9 to 31.7 and from the ramps' underside to the podium, lets them through to let the ramps through. The podium's edge over the gap spans about 5.5 m either side of the wall between the ramps. Its beam has to stand **above** the slab, in the yard's build-up, or the 2.50 m headroom is lost.
- **No column stands in a lane, an aisle or the turning area.** The wall between the ramps runs on to x = 31.5 and takes the place of the moved row's columns at x = 32, 40 and 48; the next one, at x = 24, stands at the turning area's west edge, between bays.
- The open part of each ramp is a slab on the ground between retaining walls, which rise to 1.10 m guards above the yard. The wall between the ramps is BW-300 too, with a 1.10 m guard above the yard as well.
- Moving the podium's column row from 24.4 to 26.5 keeps columns out of the two-way aisle and the out lane. It lengthens the podium's southern span to 9.7 m (from grid D), against 7.6 m before: a 250 mm flat slab under the yard's soil won't carry that, so the slab thickens or gets beams on the grid lines *(to size in the structure model)*. The row stays clear of Building A, which stops at grid D.
- The open ramps take rain and snow: a slot drain across both lanes at the crest, keeping the driveway's water out, and a channel at the foot, draining to a pump sump.

## 5. Checks against the GaVO

| Rule | Requirement | Proposal | |
| --- | --- | --- | --- |
| § 3 (1) gradient | ≤ 15 % | 15 % | ✓ |
| § 3 (1) lane width | ≥ 2.75 m | 5.0 m in, 5.5 m out | ✓ |
| § 3 (4) transitions | Over 8 % change: 1.5 m crest and 2.5 m sag, at half the change | 1.5 m and 2.5 m at 7.5 % | ✓ |
| § 3 (2) flat area before a public road | ≥ 3 m at ≤ 10 % before a ramp steeper than 10 % | 29.4 m of level driveway to the alley | ✓ |
| § 2 (2) access | ≥ 2.75 m; inner radius ≥ 5 m | Alley 6 m; the turns off it have room for a 5 m inner radius on the driveway | ✓, check with a swept path |
| § 2 (3) Großgarage | Separate in and out lanes | Two ramps | ✓ |
| § 3 (3) pedestrians | A 0.8 m walkway, or a ban with a sign | Ban and sign | ✓ |
| § 4 stalls | ≥ 5.0 × 2.3 m; accessible ≥ 3.5 m wide | 5.0 × 2.5 m; one accessible at 3.5 m in B1 and one at the surface | ✓ |
| § 4 aisles | 90° with 2.5 m stalls: 5.5 m; 45°: 3.0 m | 5.5 m two-way; 4.4 m one-way | ✓ |
| § 5 clear height | ≥ 2.0 m | 2.50 m at the podium's edge, 3.15 m in B1 | ✓ |

Not checked: smoke and heat exhaust, sprinklers, ventilation, structure. The plan is for a teaching model, not for building.

## 6. Parking

21 spaces in B1 (the plan numbers them) and 5 at the surface:

| Where | Layout | Spaces |
| --- | --- | --- |
| B1, north of the two-way aisle, under the yard | 90°, noses to the moved column row, west of the turning area | 8, one of them accessible |
| B1, south of the two-way aisle, between the cores | 90° | 5 |
| B1, along the south wall, under Building A | 45°, off a one-way aisle that loops round the cores | 8 |
| Surface, east of the warehouse | 90°, off the alley | 5, one of them accessible |

The one-way loop runs south past the west core, east along the south wall, north past the east core and west over it, and comes out at the foot of the ramps beside the out lane. Bays 1–2 and 6–7 of the south band hold the plant: district heating and the sprinkler valve set at the west end, the main switchboard at the east end.

The bike store and stores the brief puts in B1 aren't placed yet. The link east of the east core is 7.5 m wide and the one-way traffic needs 3.5 m of it, which leaves about 4 × 10 m for them *(not drawn)*. The brief and the model now say 21 spaces.

## 7. Why not 38

Building A's column rows, 6.0 and 4.8 m apart (grids A–B–C), don't suit parking, which wants 5 m stalls either side of a 5.5 m aisle (about 15.5 m between column rows). Under Building A, row B leaves room only for a one-way aisle with angled stalls on one side, and north of grid D the 14.9 m to the north wall holds one band of bays and an aisle, not two bands. The ramps' level run-outs and the turning area at their foot take the rest.

Chad's sketch also moved the cores 2.2 m north and put Building A's columns on new rows (y ≈ 5.9, 12.9, 18.7), which gives about 30 spaces. Chad chose to keep Building A's grid (2026-12-14): it changes the structure on every storey, and Chapter 49 and the model are built on it. His rule for the layout stands: no column where a car drives.
