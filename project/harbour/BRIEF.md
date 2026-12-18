# The Rheinhafen Quarter: brief

**Status:** draft 2, confirmed 2026-12-06 (reviewed; the four proposals in [§ 13](#13-review-2026-12-06) are approved); core positions, façade line and basement columns decided 2026-12-07. Draft 1 was 2026-12-04. The reference project for the Intermediate and Advanced tiers of *Bonsai for Blender: In Practice*. It's fictional: the site, the client and the numbers are invented to exercise Bonsai, and the coordinates are illustrative, not survey data.

This brief is the specification the project is modelled from. The build scripts in `project/harbour/build/` must produce what it describes, and `scripts/check_checkpoints.py` tests the result against it. Change the brief first, then the scripts.

## 1. The project in one paragraph

A developer has bought a plot on the south quay of the Südbecken, the southern basin of Karlsruhe's Rheinhafen. The quay, the basin and the city around them are real; the plot's buildings, the scheme and everyone involved are invented. It holds a two-storey brick warehouse from 1928 and a later lean-to shed. The scheme keeps and refurbishes the warehouse as a market hall with a café, demolishes the shed, and builds a six-storey mixed-use block beside it: shops on the ground floor, offices on three floors, apartments on the top two, over a basement car park. A glazed bridge at level 1 joins the two buildings.

## 2. Site

| Item | Value |
| --- | --- |
| Plot | 98 × 46 m, quay to the north, street (Hafenstraße, the quay's service road off Südbeckenstraße; the name is the book's) to the south *(moved to the real Südbecken quay 2026-12-16)* |
| Levels | Street at ±0.00 = 107.50 m NHN; falls 0.80 m to the quay; the basin's water about 103.9 m NHN *(from the LGL's DGM1; was 105.50 before the move, 2026-12-16)* |
| Coordinate system | ETRS89 / UTM zone 32N, `EPSG:25832`, as in the Core tier |
| Project origin | Grid intersection A/1 of the new block, at 451 560 E, 5 429 027.5 N, 107.50 m |
| Plot and building line | Building A's south face (grid A) and the warehouse's south wall stand on one building line, 3.0 m back from the street boundary; Building A's west face (grid 1) is 1.5 m from the west boundary, the warehouse's east wall is 7.5 m from the east boundary, room for the car park's access lane, and the quay boundary is 43.0 m north of grid A (46.0 − 3.0) *(proposed 2026-12-06; east margin widened from 1.5 m for the access lane 2026-12-14)* |
| Project north | Grid lines 1–7 run 2.3° east of the map's north (UTM grid north), square to the quay wall, and 1.80° east of true north: at the site, the map's north is 0.50° west of true north *(changed 2026-12-16 with the move to the Südbecken quay; was 12° and 11.51°)* |
| Existing | Warehouse (kept), lean-to shed (demolished), quay wall (kept, not modelled in detail), four plane trees (all kept: the car park's access moved to the alley, 2026-12-14) |
| External works | A paved forecourt between the buildings (fire access and deliveries), a yard north of Building A over the basement, a driveway north of the warehouse from a public alley east of the plot to the car park's ramps, five surface parking bays east of the warehouse off the alley, cycle stands, a planted strip on the quay edge *(access and bays changed 2026-12-14, see `design/b1-ramp.md`; were eight bays reached through the forecourt)* |

## 3. Buildings

### Building A: the new block

| Item | Value |
| --- | --- |
| Footprint | 48.0 × 16.8 m |
| Grid | 1–7 at 8.0 m along the street, 1 at the west end; A–D at 6.0, 4.8, 6.0 m across, A on the street (south) side (corridor bay B–C) |
| Storeys | Basement B1, ground floor, levels 1–5, roof |
| Basement | Extends 15.2 m north under the yard: 48.0 × 32.0 m in all |

| Storey | Finished floor level | Floor to floor | Use |
| --- | --- | --- | --- |
| B1 | −3.40 | 3.40 | Car park (21 spaces), plant, bike store, stores |
| Ground floor | ±0.00 | 4.50 | Three shops, entrance lobbies for offices and apartments, refuse store |
| Level 1 | +4.50 | 3.40 | Offices; bridge to the warehouse |
| Level 2 | +7.90 | 3.40 | Offices |
| Level 3 | +11.30 | 3.40 | Offices |
| Level 4 | +14.70 | 3.40 | Apartments |
| Level 5 | +18.10 | 3.40 | Apartments |
| Roof | +21.50 | | Green roof, plant enclosure, photovoltaic array |

**Cores.** Two, at grid 2 and grid 6, each with a stair and a lift. The west core (grid 2) serves the offices; the east core (grid 6) serves the apartments and reaches the roof. Both go down to the basement. Each fills one bay on the north side, off the corridor: the west core bay 2–3 and the east core bay 5–6, between grid C and the north façade (8.0 × 6.0 m). The corridor (bay B–C) runs past them *(decided 2026-12-07)*. Inside each core, from west to east: a dog-leg stair 2.5 m wide (two flights of 1.2 m), a lobby, and a lift in a 2.5 × 2.5 m shaft against the north façade. The stair's flights take 280 mm goings at 3.40 m floor to floor (20 risers of 170 mm); the ground floor's 4.50 m takes 26 risers of 173 mm on 247 mm goings to fit the core *(proposed 2026-12-07)*.

**Offices.** Two tenancies per floor, open plan with meeting rooms along the corridor bay, toilets in each core. About 680 m² net per floor. *(Proposed 2026-12-07: the two tenancies meet on grid 4, about 215 and 340 m² of open plan; between them a shared office lobby in the corridor bay from the west core to grid 4, and off it a shared meeting room in bay 3–4 north of the lobby, 44 m². With the lobby that makes about 630 m² net per floor.)*

**Apartments.** Six per floor, twelve in all: four 2-room (about 66 m²), four 3-room (about 88 m²), four 4-room (about 120 m²). These are net floor areas to DIN 277, without balconies *(clarified 2026-12-16, Chapter 56)*. The floor is double-loaded off the corridor (bay B–C, grid 2 to grid 6) *(decided 2026-12-07)*: the two 4-room apartments take the full depth at each end, west of grid 2 and east of grid 6, with the corner balconies of § 5; the two 3-room apartments face south between them, with balconies, split on grid 4; the two 2-room apartments face north between grid 2 and the east core, split 12 m from grid 2, with guard rails at their French windows. *(Proposed 2026-12-07: the sizes, which follow from the grid; draft 2's 55, 78 and 96 m² assumed every apartment faced south, which the floor can't hold. Draft 1 had six 3-room and two 4-room, which left one end of each floor without a 4-room apartment for its corner balcony.)* *(Changed 2026-12-17: the west 2-room apartments, 04.05 and 05.05, give 5.8 m² of their living room to the services shaft for the office risers (Chapter 75.1, ARC-32) and are 58.4 m²; the client accepted the change.)*

**Shops.** Three units on the ground floor, the largest (bays 3–5) a double-width unit with no columns at 4/A and 4/B: the columns above stand on transfer beams at level 1 (§ 4). *(Proposed 2026-12-07: each shop has a back-of-house room behind it in bay C–D, through a door in the partition on grid C, with the service door and window of § 5; the refuse store is in bay 3–4 north, reached only from outside.)*

### Building B: the warehouse

| Item | Value |
| --- | --- |
| Footprint | 32.0 × 14.0 m, 9.0 m east of Building A, parallel to it, its south wall on Building A's grid A line |
| Existing | Solid brick walls 510 mm (ground) and 380 mm (first floor); timber first floor on steel beams; timber roof trusses |
| Kept | External walls; the first-floor structure in the three west bays (12 m from the west gable) *(decided 2026-12-05)* |
| Removed | Roof, two internal walls, the ground floor slab, all windows, and the first floor east of the gallery, so the market hall is double-height up to the new roof |
| New | Steel roof (HEA rafters on a ridge beam), new insulated ground slab, internal insulation on the brick, new windows in the existing openings; a stair and a lift from the hall up to the gallery; a guard rail along the gallery edge. Stair along the north wall, running down eastwards from the gallery edge; glazed lift at the gallery edge on the south side *(proposed in the interior sketches, 2026-12-05)*. The internal insulation is cut at every window and at the bridge's doorway, and the west gable's first-floor window isn't replaced: the doorway takes its place *(found by the market hall render, 2026-12-15)* |
| Storeys | Ground floor ±0.00 (market hall, double-height except under the gallery), west-end gallery +4.20 (café and events, on the kept 1928 floor), roof |
| Heights | Eaves +8.40, ridge +11.40 (pitch about 23°); ridge runs east–west, gables at the east and west ends *(decided 2026-12-05)* |

### The bridge

A glazed steel bridge at level 1, 9.0 m long, 3.0 m wide: two Warren trusses (HEB chords, SHS diagonals), a composite floor, a curtain wall enclosure. It leaves Building A's east face (grid 7) in the corridor bay, centred between grids B and C *(proposed 2026-12-06)*. It sits on a bracket on Building A and a new steel frame inside the warehouse wall, so it loads neither building's existing structure unexpectedly. It lands on the warehouse's west-end gallery: its floor falls 0.30 m over its 9 m, from Building A's level 1 (+4.50) to the kept 1928 floor (+4.20), a 1:30 slope that counts as level access *(decided 2026-12-05)*.

## 4. Structure

| Element | Specification |
| --- | --- |
| Basement | Waterproof concrete box: 300 mm walls, 400 mm raft, 250 mm podium slab under the yard, carried by a row of columns on grids 1–4, 26.5 m north of grid A, with no grid line of its own; east of grid 4 the wall between the ramps carries it *(decided 2026-12-07 at 24.4 m; moved 2026-12-14, see `design/b1-ramp.md`)*. Two ramps side by side along the north wall at 15 %, in and out, leave through an opening in the east wall into an open cut north of the warehouse *(decided 2026-12-14)* |
| Frame | Reinforced concrete flat slabs 250 mm on columns 400 × 400 mm at every grid intersection outside the cores. The façades' outer face is on the outer grid lines (1, 7, A, D); the edge columns stand inside the façade, flush with the external wall's inner face *(decided 2026-12-07)* |
| Cores | 250 mm concrete walls, the stability system |
| Transfer | Two downstand transfer beams at level 1, 600 × 900 mm, along grids A and B from grid 3 to grid 5 (16.0 m), carrying columns 4/A and 4/B above the double-width shop *(proposed 2026-12-06: draft 1 put them "on grid 4", where they would have no supports)* |
| Roof | 280 mm slab with falls in the screed |
| Warehouse | Existing brick and steel; new HEA roof; new steel frame for the bridge |
| Bridge | Steel Warren trusses as above |
| Analysis model | Frames on grids 2 and 4 of Building A, the bridge trusses, with dead, imposed, snow and wind load cases |

## 5. Envelope

| Façade | Specification |
| --- | --- |
| South, Building A, ground to level 3 | Unitised curtain wall, 1.35 m module, aluminium frames, triple glazing; spandrel panels at slab edges. **It turns both corners** and returns along the east and west façades to grid B (6.0 m), with a glazed corner (no corner post on the outside). The module divides neither run, so each starts and ends with an equal make-up panel: 34 modules and two of 1.05 m along the south, 2 and two of 1.65 m on each return; the slabs stop at its inner face, 200 mm inside the grid *(proposed 2026-12-07)* |
| South, levels 4–5 | Rendered external insulation (ETICS) on concrete, full-height windows, precast balconies on thermal-break connectors. The end apartments get **corner balconies** that wrap the south-west and south-east corners. *(Proposed 2026-12-07: one balcony per apartment, 1.8 m deep, meeting end to end on grids 2, 4 and 6; the corner balconies return along the east and west façades to grid B. Top 100 mm below the floor inside; frameless glass balustrade 1.10 m high. French windows that open onto no balcony get a glass guard rail in the opening, 1.10 m above the floor.)* |
| North, and east and west beyond grid B | Rendered ETICS on concrete, punched windows in four standard sizes (below) |
| Roof, Building A | Extensive green roof, parapet with coping, roof outlets, plant enclosure in metal louvres |
| Warehouse | Existing brick, cleaned and repointed; internal insulation; new steel windows; standing-seam metal roof |

**Punched windows, Building A** *(decided 2026-12-05)*: two windows per 8 m structural bay, aligned vertically on every floor, all 1.35 m wide (the curtain-wall module):

| Floors | Window | Size (w × h) | Sill |
| --- | --- | --- | --- |
| Ground floor | Shop back-of-house: service doors and windows | 1.35 × 2.30 door, 1.35 × 1.20 window | 0.00 / 1.20 |
| Levels 1–3 (offices) | Office window | 1.35 × 2.00 | 0.90 |
| Levels 4–5 (apartments) | French window with guard rail | 1.35 × 2.40 | 0.10 |

**Where they go** *(proposed 2026-12-07)*. On the north façade the two windows in each bay are centred 2.0 m from its grid lines, clear of the columns, and a core's bay has none on the storeys the core reaches (the stair and the lift stand against the façade there); above the west core, levels 4 and 5 have windows in bay 2–3 like the other bays. On the ground floor each north bay has one service door (west) and one back-of-house window (east). The east and west façades beyond the curtain wall have one window centred in each bay (B–C and C–D; on levels 4 and 5 also A–B, onto the corner balconies). The south façade of levels 4 and 5 has two French windows per bay, set out like the north. Frames sit 170 mm behind the outer face, in front of the concrete.

**Entrances and core doors** *(proposed 2026-12-07)*. The ground floor runs, west to east: a shop (bay 1–2), the office lobby (bay 2–3, leading back to the west core), the double shop (bays 3–5), the apartment lobby (bay 5–6, to the east core) and a shop (bay 6–7). Each has its entrance in the curtain wall: the module nearest the unit's centre becomes a door, 2.30 m high with a transom and glass above, and the double shop, whose centre falls on a joint, gets the two modules either side. The bottom transom stops at the doors, so the entrances are level. Each core has a door from the corridor into its lobby on every storey it serves, and the east core's on the roof opens onto the roof.

**Types** *(proposed 2026-12-06)*. Named `<code>-<descriptor>` as in the Core tier; thicknesses in mm, outside to inside:

| Type | Class | Build-up or size |
| --- | --- | --- |
| `BW-300` | Wall | Waterproof concrete 300 (basement) |
| `CW-250` | Wall | Concrete 250 (cores) |
| `EW-385` | Wall | Render 10, mineral wool 160, concrete 200, gypsum plaster 15 (ETICS) |
| `IW-100` | Wall | Metal-stud partition with gypsum board, 100 |
| `MW-510` | Wall | Existing brick 510 (warehouse, ground floor) |
| `MW-380` | Wall | Existing brick 380 (warehouse, first floor) |
| `RF-400` | Slab (BASESLAB) | Waterproof concrete raft 400 |
| `RP-250` | Ramp flight (STRAIGHT) | Waterproof concrete 250, the car park's ramps |
| `MW-240` | Wall | Existing brick 240, the warehouse's cross walls and the shed *(survey, 2026-12-15)* |
| `GS-150` | Slab (FLOOR) | Existing concrete ground slab 150 |
| `TF-250` | Slab (FLOOR) | Existing timber floor 250, boards on joists |
| `RT-60` | Slab (ROOF) | Existing roof, clay tiles on battens |
| `CS-20` | Slab (ROOF) | Existing roof of the shed, corrugated steel |
| `SB-150x300` | Beam | Existing steel beam under the first floor |
| `CI-200` | Column | Existing cast-iron column, the ground floor's middle row |
| `TM-100x250` | Member (MEMBER) | Existing timber roof truss member |
| `W-EX-160-240` | Window | Existing window, ground floor, 1600 × 2400 |
| `W-EX-160-200` | Window | Existing window, first floor, 1600 × 2000 |
| `HEA-200` | Member (RAFTER) | New roof rafter, steel HEA 200 *(refurbishment, 2026-12-15)* |
| `HEA-300` | Beam | New ridge beam, steel HEA 300 |
| `SC-200` | Column | New steel column, SHS 200, under the gallery's edge |
| `RM-300` | Slab (ROOF) | New roof, standing-seam steel on 240 insulation and timber deck |
| `GN-350` | Slab (FLOOR) | New ground slab, screed on XPS on concrete |
| `IN-80` | Covering (INSULATION) | Internal insulation, calcium silicate 80, on the existing brick |
| `W-ST-160-240` | Window | New steel window, ground floor, in the existing openings |
| `W-ST-160-200` | Window | New steel window, first floor, in the existing openings |
| `SL-250` | Slab (FLOOR) | Concrete 250 (flat slabs and the podium) |
| `RS-280` | Slab (ROOF) | Concrete 280 |
| `RC-250` | Covering (ROOFING) | Warm roof on `RS-280`: bitumen membrane 10, EPS insulation 240 *(energy review, 2026-12-15)* |
| `CO-400` | Column | Concrete 400 × 400 |
| `TB-600x900` | Beam | Concrete 600 × 900 (transfer) |
| `CWP-1350` | Curtain wall panel module | 1350 wide |
| `MU-60x200` | Member (MULLION) | Curtain wall mullion and transom, aluminium 60 × 200 *(2026-12-15)* |
| `GL-40` | Plate (CURTAIN_PANEL) | Curtain wall glass, triple glazing 40 *(2026-12-15)* |
| `W-135-200` | Window | 1350 × 2000, sill 900 (offices) |
| `W-135-240` | Window | 1350 × 2400, sill 100, with guard rail (apartments) |
| `W-135-120` | Window | 1350 × 1200, sill 1200 (ground floor, back of house) |
| `D-135-230` | Door | 1350 × 2300 (ground floor service doors) |
| `D-129-230` | Door | 1290 × 2300, entrance door in one curtain wall module, between the mullions *(proposed 2026-12-07)* |
| `D-100-210` | Door | 1000 × 2100, core door from the corridor to the lift lobby *(proposed 2026-12-07)* |
| `DP-100-210` | Door | 1000 × 2100, door in a partition *(proposed 2026-12-07)* |
| `BS-200` | Slab (FLOOR) | Precast concrete 200 (balconies) *(proposed 2026-12-07)* |
| `LD-250` | Slab (LANDING) | Concrete 250 (stair landings); added with the cores, not in the project template *(proposed 2026-12-14)* |

## 6. Services

| System | Scope |
| --- | --- |
| Ventilation | Roof-top air handling unit for the offices; supply and extract per floor from the west core riser; MVHR units in each apartment; car park extract fans |
| Heating and cooling | District heating to a basement plant room; underfloor heating in apartments; ceiling heating and cooling panels in the offices |
| Plumbing and drainage | Cold and hot water risers in both cores; soil and vent stacks; rainwater from the green roof to an attenuation tank under the yard |
| Sprinklers | Car park and shops, from a basement valve set |
| Electrical | Main switchboard in the basement; distribution boards per floor and per tenancy; cable trays in the corridor bay; lighting; photovoltaic array on the roof with an inverter room |

## 7. Models and disciplines

Each discipline model is its own IFC file and, in the book, its own Git repository. All share the coordinate system and the grid.

| Code | Model | Author in the story | Contents |
| --- | --- | --- | --- |
| `ARC` | Architecture | KMU Architekten | Both buildings, the bridge's enclosure, spaces, finishes, furniture |
| `STR` | Structure | Statik Rhein GmbH | Load-bearing elements, analysis model, steel connections |
| `MEC` | Mechanical | Haustechnik Süd | Ventilation, heating and cooling |
| `PLU` | Plumbing | Haustechnik Süd | Water, drainage, rainwater, sprinklers |
| `ELE` | Electrical | Elektroplan KA | Power, lighting, containment, photovoltaics |
| `SIT` | Site | Vermessung Weber | Survey, terrain, existing trees, external works |

File names follow an ISO 19650-style pattern: `RHQ-<originator>-<volume>-<level>-M3-<discipline>-<number>.ifc`, for example `RHQ-KMU-A-ZZ-M3-ARC-0001.ifc` for the whole of Building A's architecture. The book explains the pattern in the chapter on office standards. Originator codes *(proposed 2026-12-06)*: `KMU` (KMU Architekten), `SRG` (Statik Rhein GmbH), `HTS` (Haustechnik Süd), `EPK` (Elektroplan KA), `VMW` (Vermessung Weber).

## 8. Phases and stages

| | Values |
| --- | --- |
| Phases | Existing, Demolition, New, recorded as each element's IFC **Status** (`EXISTING`, `DEMOLISH`, `NEW`) in its `Pset_…Common`, as Bonsai's Status panel writes it, and drawn with the office's phase styles *(changed 2026-12-15 from a custom `KMU_Phase` property)* |
| Design stages | **Design** (HOAI stage 3) and **Tender** (HOAI stage 6). The tender model adds detail: curtain wall panels, services fittings, final finishes |
| Revisions | Tags in Git: `design-issue-1`, `design-issue-2`, `tender-issue-1` |

## 9. Standards

| Topic | Choice |
| --- | --- |
| Schema | IFC4 Add2 TC1, Design Transfer View; IFC4X3 only for the infrastructure chapter's sample |
| Units | Millimetres for lengths in drawings; metres in the model, as Bonsai's metric template |
| Classification | Uniclass 2015 for elements and spaces, DIN 276 for costs, DIN 277 for areas |
| Information requirements | An IDS file per stage, `RHQ-EIR-design.ids` and `RHQ-EIR-tender.ids` |
| Drawings | The KMU office stylesheet from the Core tier, extended for phases and scales |
| Naming | Types `<code>-<descriptor>` as in the Core tier (`EW-340`); occurrences numbered by storey and grid |

## 10. Size

The federated model must be large enough to matter for performance and coordination: between 15,000 and 30,000 IFC elements at the tender stage.

| Model | Design stage | Tender stage |
| --- | --- | --- |
| Architecture (incl. furniture, curtain wall panels) | 3,500 | 9,000 |
| Structure | 900 | 1,600 |
| Mechanical | 1,200 | 4,500 |
| Plumbing | 900 | 3,500 |
| Electrical | 1,000 | 3,500 |
| Site | 150 | 300 |
| **Total** | **about 7,700** | **about 22,400** |

## 11. Planted problems

The coordination and quality chapters need things to find. The build scripts introduce these on purpose, and the book's checks expect them until the chapter that fixes each one:

| Problem | Found in chapter about |
| --- | --- |
| A shop supply duct under level 1 through a transfer beam | Clash detection |
| Sprinkler mains 60 mm below the car park's clear height of 2.50 m | Clash detection (clearance) |
| The plumbing consultant's model 0.5 m off in height (wrong datum) | Federation |
| Proxies, duplicated types and shared property sets in the electrical model, as from a careless export | Patching consultants' models |
| Missing fire ratings on most of the doors; the few there are typed on the occurrences | Information requirements (IDS) |
| Two apartments over the area in the brief | Area measurement |

## 12. How it's built

- One script per discipline and stage in `project/harbour/build/`, using the IfcOpenShell API, with shared definitions (grid, levels, types) in one module so the models agree.
- Generated, not hand-modelled, so it can be rebuilt on every Bonsai release; the Intermediate chapters then show how a person would make each part in Bonsai.
- Checked by `scripts/check_checkpoints.py` against this brief: storeys and levels, element counts per model within 10 % of section 10, the planted problems present, the models valid.
- Order: grid and levels, Building A architecture, structure, warehouse, bridge, site, then services. Part 7 of the book can start once the architecture model exists.
- The shared definitions are [`build/definitions.py`](build/definitions.py). It holds sections 2–10 as data, and `python project/harbour/build/definitions.py` checks them against this brief's tables, so the two can't drift apart.

## 13. Review, 2026-12-06

Checked for internal consistency: the grid adds up to the footprint (6 × 8.0 = 48.0 m; 6.0 + 4.8 + 6.0 = 16.8 m), the basement to 32.0 m, the storey levels to their floor-to-floor heights, the warehouse roof to its pitch (3.0 m over 7.0 m, 23°), the bridge to the gap between the buildings and its slope to 1:30, and the size targets to their totals. Changed, and approved by the author on 2026-12-06 (issue #139):

1. **Apartment mix.** Four of each size, so that both ends of each floor have a 4-room apartment with a corner balcony (§ 3). Draft 1's two 4-room apartments couldn't fill four corners.
2. **Transfer beams.** Along grids A and B between grids 3 and 5, carrying the omitted columns 4/A and 4/B (§ 4). The shop is the front two bays.
3. **Positions.** Grid A on the street; one building line for both buildings, 3.0 m back from the street; the warehouse's south wall on grid A; the bridge centred on the corridor bay (§§ 2, 3).
4. **Types and originator codes.** The table in § 5 and the codes in § 7, so the build scripts have thicknesses to use. `EW-385`'s insulation thickness and the partition type are assumptions.

Open from the survey (Chapter 45, 2026-12-15): the basement's north wall and the ramp cut stand 2.0 to 3.0 m inside the root protection areas of trees 1 to 3 (crown spread plus 1.5 m). The dig along there needs root-friendly methods, to agree with an arborist.

Not changed, but worth deciding before the structure model: the steel sizes for the warehouse roof (HEA), the bridge chords (HEB) and diagonals (SHS), and the snow and wind load values for the analysis model.
