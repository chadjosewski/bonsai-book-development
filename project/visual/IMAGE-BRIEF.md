# Image brief: the two reference projects

**Status:** draft 1, 2026-12-04, for review before any images are generated.
**Use:** prompts for an image model (GPT Images or similar), with the reference sketches in this folder attached as layout guides.
**Sketches:** `sketches.py` regenerates all of them (`python project/visual/sketches.py`).

| Sketch | Shows |
|---|---|
| `kmu-south.png` | KMU office, south elevation |
| `harbour-site-plan.png` | Harbour site plan with grid, plot, basement, trees |
| `harbour-building-a-south.png` | Building A, south elevation to Hafenstraße (corner glazing and corner balconies, as adopted) |
| `harbour-building-a-north.png` | Building A, north elevation to the quay (punched-window layout, as decided) |
| `harbour-warehouse-south.png` | Building B (1928 warehouse), south elevation |
| `harbour-warehouse-interior-plan.png` | Warehouse ground floor plan: 12 m gallery above at the west end, stair, lift, bridge landing, entrance, stalls |
| `harbour-warehouse-section.png` | Warehouse long section looking north: levels, the kept 1928 floor, roof steel, the bridge arriving through the gable |
| `harbour-warehouse-interior-view.png` | Warehouse cross-section looking west at the gallery end, composed like the H4 view |
| `harbour-massing.png` | Harbour massing from the south-west |

## What the images are for

These are **concept illustrations**, not model output. They give readers a picture of the finished building before a chapter builds it, and they work as part openers, the cover and the web hero. Any image that might pass for a Bonsai render or a screenshot gets the caption *Illustration — not produced from the model*. The book's real renders come from Cycles in Chapter 46 (v1) and the harbour visualisation chapter (v2).

So the images must agree with the model: same storey count, same window rhythm, same materials. An image that shows a seventh storey or arched windows on Building A teaches the wrong building. Accuracy matters more than drama.

## Style rules (apply to every prompt)

- **Look:** realistic architectural visualisation, the kind a mid-sized German practice shows a client. Clean, calm, believable. No fantasy lighting, no lens flare, no dramatic sky.
- **Light:** soft late-morning daylight or bright overcast, sun from the south-east. Building A's south façade is in light.
- **Season:** early autumn. Plane trees still green with a little yellow.
- **People:** a few, small, ordinary, going about their day: cyclists, a delivery bike, a parent with a pushchair, café customers. No faces in close-up and no posed models. People give scale, not story.
- **Cars:** few and parked. It's a pedestrian-friendly harbour street.
- **Text and signage:** none legible. Shop signs read as blank panels or abstract shapes. Image models garble lettering, and real brand names must not appear.
- **Camera:** eye level (1.6 m) or a believable drone height (40–80 m). No fisheye, no extreme wide angle, verticals kept vertical (two-point perspective).
- **Aspect ratios:** 3:2 landscape for part openers and the web; 2:3 portrait for the cover (crop room for the title at the top).
- **Setting:** south-west Germany on the Rhine. Neighbouring buildings are plain post-war and 19th-century harbour buildings, 3–5 storeys, rendered or brick, kept muted and slightly out of focus.

### Negative guidance (append to every prompt)

> No legible text, logos or brand names. No extra storeys or towers. No curved or organic façades. No arched windows on the new building. No palm trees, no snow, no sunset, no night scene. No people looking at the camera. No drone or aircraft in the sky. Not a cartoon, not a watercolour, not a 3D-game look.

## Project 1: KMU office (Core tier, Chapters 7–46)

### Description

A small, plain office building for a small business (KMU = *kleines und mittleres Unternehmen*). It's deliberately simple, because the reader models every element of it by hand.

- **Footprint:** 18 m wide (east–west) × 12 m deep, a simple rectangular block.
- **Height:** three storeys and a flat roof. Ground floor 4.0 m high (a shop), two office floors of 3.2 m. Parapet top at about +10.66 m.
- **Walls:** off-white mineral render on external insulation (ETICS), smooth and matte, with a thin grey metal coping at the parapet.
- **Roof:** flat, with gravel ballast over the membrane; not visible from the street.
- **South façade (the street front)**, from the sketch:
  - Ground floor: two large square shop windows (2.4 × 2.4 m, sill 0.5 m) near each end, and a timber-and-glass double door (1.8 × 2.3 m) in the centre.
  - First and second floors: three square windows each (1.5 × 1.5 m), aligned in columns at the left, centre and right.
  - Window frames are slim aluminium in dark grey; clear glass.
- **Other façades:** plain render with no windows. In the model this is a teaching simplification; in images, keep them out of view or in shadow so they don't look odd.
- **Inside (if seen through the windows):** shop counter and shelving on the ground floor; a stair along the north wall.
- **Surroundings:** a small-town commercial street, pavement, one street tree, a bike stand.

### Prompt: KMU from the street (3:2)

Attach `kmu-south.png`.

> Realistic architectural visualisation of a small three-storey office and shop building on a quiet small-town street in south-west Germany, seen from across the street at eye level, slightly to the left of centre. The building is a plain rectangular block 18 m wide and about 10.5 m tall with a flat roof and a thin grey metal parapet coping. Smooth off-white render walls. Follow the attached elevation exactly for the openings: on the ground floor, two large square shop windows near each end and a central double door in timber and glass; on each of the two upper floors, three evenly spaced square windows aligned above each other. Slim dark-grey aluminium window frames. A shop interior with a counter and shelves is visible through the ground-floor windows. Pavement in grey concrete paving, one young street tree, a bike stand with two bicycles, a pedestrian passing. Soft late-morning daylight, early autumn. Calm, believable, client-presentation quality.

Then append the negative guidance.

## Project 2: The harbour (Intermediate and Advanced tiers)

The full brief is in `../harbour/BRIEF.md`. This section covers what's visible.

### The site

A fictional plot of 92 × 46 m on a Rhine harbour basin in south-west Germany. Hafenstraße runs along the south side, and the kept stone quay wall runs along the north side, about 0.8 m lower than the street. Two big old plane trees stand near the quay at the west end, and a grassed strip runs along the quay edge. Across the basin there are working harbour buildings, cranes in the far distance and a few moored barges. Keep these muted.

### Building A: new mixed-use block

- **Size:** 48 m along the street × 16.8 m deep, 21.5 m to the roof: six storeys above ground, one basement.
- **Storeys:** ground floor shops (4.5 m high); three office floors (3.4 m each); two apartment floors (3.4 m each).
- **South façade, ground floor to level 3:** a flush unitised curtain wall of clear glass on a 1.35 m vertical module. At each floor slab there is a horizontal band of dark grey-blue opaque spandrel glass. On the ground floor, the glazing contains three shop entrances, a recessed office lobby door near the west end and an apartment lobby door near the east end. A slim signage band or canopy line runs just above the ground floor.
- **South façade, levels 4–5:** a lighter, residential top. Warm off-white render with full-height windows in pairs and six precast concrete balconies per floor, each with a vertical-bar steel balustrade. The change from glass base to rendered top should read clearly.
- **Roof:** green roof (sedum), PV panels tilted toward the south on the west half, and a metal-louvred plant enclosure about 2.8 m tall set back on the east half.
- **Corners (adopted from GPT round 1):** the glass base turns both south corners and returns 6 m along the east and west ends, with an all-glass corner. On levels 4–5 the end apartments have corner balconies that wrap the south-west and south-east corners.
- **Other façades:** beyond those returns, render with regular punched windows. The north (rear) façade has six full storeys, flush, with no setback and no balconies, and two 1.35 m wide windows per 8 m bay on every floor: office windows on levels 1–3, full-height French windows on levels 4–5.
- **Construction mood:** precise, rectilinear, contemporary German, nothing showy.

### Building B: 1928 brick warehouse (kept and converted)

- **Size:** 32 m along the street × 14 m deep, two storeys, standing 9 m east of Building A.
- **Height:** eaves +8.40 m, ridge +11.40 m. The ridge runs east–west, so the street sees the long side and the roof slope, with gables at the east and west ends. *(Confirmed in `BRIEF.md`, 2026-12-05.)*
- **Walls:** red-brown clinker brick, cleaned and repointed, with a darker brick string course at first-floor level (+4.20 m).
- **Windows.** Eight bays on each long side. Round brick heads with a full 0.80 m rise above straight jambs. Slim dark steel divides the 1.60 m width into four lights. Three rows below the spring and vertical bars continuing into the arch. Lower openings 2.80 m tall, upper ones 3.00 m. Leave the deep brick reveals exposed inside and out.
- **South wall.** Keep all eight arched bays at ground level. The early sketch of an entrance through two bays predates the window survey. The converted opening is upstairs in the west gable, at the bridge.
- **Roof:** new standing-seam metal roof in mid-grey.
- **Inside.** Double-height market with exposed brick and timber stalls. Keep the original timber gallery in the western three bays. Face west towards the glazed bridge doors. The open steel stair, wall handrail and steel balustrade are on your right, the glazed lift on your left. A slim steel guard follows the gallery edge between them.

### The bridge

A fully glazed steel bridge crosses the 9 m gap. In plan it skews 1.40 m south from the office corridor to the centre of the west gable. Keep two slender Warren trusses inside the glazing. The deck is 3 m wide at the walls and falls from +4.50 to +4.20 m. Each glazed door pair sits inside the trusses, 400 mm from both deck edges.

### Forecourt and yard

- **Forecourt:** pale granite paving between the two buildings, with a row of steel cycle stands.
- **Yard:** north of Building A, over the basement car park: planting beds, a small play area and benches.
- **Parking:** a ramp down to the basement at the east end of the yard; eight surface parking bays north of the warehouse, where a demolished lean-to shed once stood.

### Prompt H1: Hafenstraße street view (3:2), the main image

Attach `harbour-building-a-south.png`, `harbour-warehouse-south.png` and `harbour-massing.png`.

> Realistic architectural visualisation of a new mixed-use harbour development on a street in a Rhine port town in south-west Germany, seen at eye level from the far pavement, looking north-east along the street. On the left is a new six-storey block, 48 m long and 21.5 m tall. Its lower four storeys are a flush glass curtain wall with narrow vertical mullions and dark grey-blue opaque bands at each floor slab, with shops on the ground floor; the glass turns the corner with an all-glass corner and returns about 6 m along the end façade. Its top two storeys are warm off-white render with pairs of full-height windows and precast concrete balconies with vertical steel balustrades; the corner balconies wrap around the building corner. Follow the attached elevations exactly. On the right, set back 9 m, is a two-storey 1928 red-brown brick warehouse with tall round-arched steel windows, a darker brick string course and a grey standing-seam metal pitched roof. A slim, fully glazed steel bridge links the two buildings at first-floor level over a paved forecourt with cycle stands. A few pedestrians and cyclists, a café table outside the warehouse. Soft late-morning daylight, early autumn, calm and believable.

Then append the negative guidance.

### Prompt H2: aerial from the south-west (3:2), part opener for the Intermediate tier

Attach `harbour-site-plan.png` and `harbour-massing.png`.

> Realistic aerial architectural visualisation, drone view from about 60 m high to the south-west, of a harbour development on a Rhine port basin. Follow the attached site plan and massing exactly. A long six-storey block with a glass lower half, a rendered top with balconies and a green roof with solar panels and a louvred plant enclosure. Beside it, a two-storey brick warehouse with a grey pitched metal roof, joined to the block by a short glazed bridge at first-floor level. A street along the front. A planted yard behind the block, eight parking bays behind the warehouse. A stone quay with a strip of grass and two large old plane trees along the water at the back, and the harbour basin with a few moored barges beyond. Neighbouring plots in muted, plain 3–5 storey buildings. Soft daylight, early autumn.

Then append the negative guidance.

### Prompt H3: from the quay at the water (3:2), part opener for the Advanced tier

Attach `harbour-site-plan.png` and `harbour-building-a-north.png`.

> Realistic architectural visualisation from the edge of a stone harbour quay, eye level, looking south across a planted courtyard toward the rear (north) side of a new six-storey mixed-use block (exactly six full storeys, flush façade, no set-back top floor, no balconies on this side), with two large old plane trees at the right of the image (the west end of the site). The rear façade is plain off-white render with two windows per structural bay on every floor: office windows on the middle floors, full-height French windows with guard rails on the top two (apartment) floors. To the left (the east, since we look south), the gable end of a 1928 brick warehouse with a grey pitched metal roof, and a glazed steel bridge at first-floor level joining the two buildings. Courtyard with planting beds, a small play area and benches. Calm water and a moored barge in the near foreground at the bottom edge. Soft late-morning light.

Then append the negative guidance.

### Prompt H4: inside the market hall (3:2)

Attach `harbour-warehouse-interior-view.png`, `harbour-warehouse-section.png` and `harbour-warehouse-interior-plan.png`.

> Realistic interior architectural visualisation of a converted 1928 brick warehouse used as a market hall. Exposed red-brown brick walls with tall round-arched steel windows letting in daylight. A new steel roof structure, slim steel rafters and a ridge beam, under a pitched roof with a timber deck. Timber market stalls with produce and baked goods, no legible signs. Follow the attached sections and plan exactly for the proportions. Double-height hall. At the far end, a café gallery at first-floor level, 12 m deep (about a third of the hall's length) so its front edge is well forward of the end wall, on old timber and steel floor structure, with a steel guard rail, people at tables, a stair along the right-hand (north) wall and a glazed lift on the left (south) side down to the hall, a lower space under the gallery with old timber joists overhead, and the end of a glazed steel bridge arriving through the brick gable wall straight onto the gallery floor. Polished concrete floor. Warm but natural light. A handful of shoppers.

Then append the negative guidance.

### Prompt H5: the bridge from below (2:3 portrait), cover candidate

Attach `harbour-massing.png`.

> Realistic architectural visualisation, portrait format, looking up from a paved forecourt at a slim fully glazed steel link bridge spanning 9 m between the glass curtain wall of a new six-storey building on the left and the red-brown brick gable of a 1928 warehouse with round-arched windows on the right. Diagonal steel truss members are visible through the bridge glazing. Clear blue sky with soft light. Keep the top third of the frame fairly clear (sky and the upper rendered storeys of the new building) for a book title.

Then append the negative guidance.

## Round 1 results

Corner glazing and corner balconies were adopted into the brief; the quay view (H3) is due for regeneration.

## Decisions and open questions

Decided (recorded in `BRIEF.md` and `CONCEPT-LOOP-GUIDE.md`):

- **Images wanted:** KMU street view (Core part opener and web), H1 (main image and web hero), H2 and H3 (tier part openers), H4 (warehouse), H5 (cover candidate).
- **Warehouse heights:** eaves +8.40, ridge +11.40.
- **Building A's other façades:** two 1.35 m windows per 8 m bay; office windows on levels 1–3, French windows on 4–5.
- **Corner glazing and corner balconies** on Building A (adopted from round 1).
- **Market hall:** double-height, with the café gallery at the west (bridge) end on the kept 1928 floor.
- **Attach the sketches in the same message as the prompt.**

Still open:

Nothing. Decided 5 December: **shop signage** stays blank in concept images; Blender renders and the covers carry invented, harmless names as sign props, checked against real Karlsruhe businesses first. **Covers and part openers**: these concept images are placeholders (Core: KMU street cropped to portrait; Intermediate: H5; Advanced: H3); the final ones are Cycles renders from the models, matched to the concepts in chapter 101.

Fixed after the image model's own review (5 December): prompt H3 had the warehouse on the right and the plane trees on the left. Looking south from the quay it's the other way round: the warehouse (east) is on the left, the trees (west) on the right.
