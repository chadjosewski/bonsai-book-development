# Concept to design in practice: the harbour image loop

*The sketches and prompts here predate the move of the site to the real Südbecken quay on 2026-12-16: they show the grid 12° off north, where it's now 2.3°. They're kept as made, as the record of the loop.*

Working notes and prompt guide for **chapter 101, "From concept images to matched renders: an AI-assisted design loop"**. This is the full record of how the Rheinhafen Quarter's concept images were made, reviewed and fed back into the design on 4–5 December 2026: the prompts as first written and as revised, what came back, how each round was checked, and the design decisions the images forced. The chapter is written from it.

| File | What it is |
|---|---|
| `project/harbour/BRIEF.md` | The design brief: the source of truth for every number |
| `project/visual/sketches.py` and `*.png` | Reference sketches drawn to dimension from the brief |
| `project/visual/IMAGE-BRIEF.md` | The live image brief: style rules, descriptions, current prompts |
| `project/visual/gpt-round1/`, `gpt-round2/`, `gpt-round3/` | The images each round produced |
| `project/visual/concept_render.py` | A quick Blender massing render, tried and set aside (see step 2) |
| This file | The process, the prompts and the lessons |

## The loop

1. **Brief.** Write the design down first: dimensions, storeys, materials, uses. The brief, not the images, is the source of truth.
2. **Reference sketches.** Draw plans, elevations and a massing view to dimension from the brief, labelled. Image models follow a layout far better from a picture than from words.
3. **Image brief.** Purpose, shared style rules, negative guidance, a plain-language description of each project, and one prompt per view naming the sketches to attach.
4. **Generate.** Run the prompts in an image model (here ChatGPT's image generation), sketches attached in the same message.
5. **Review against the brief.** For each image: what matches, what deviates, and whether the deviation is an error to correct or an idea worth adopting.
6. **Decide and record.** Errors get a corrected prompt. Ideas worth keeping go into the brief, with the date, so the model follows them. Contradictions the images expose in the brief get resolved there.
7. **Update the sketches** to match what was decided, so the next round and the model agree.
8. **Repeat** until the images and the brief agree.
9. **Model from the brief, render from the model,** and match the renders to the concepts (chapter 101's second half: an agent working through the chapter 88 MCP server adjusts materials, lighting and camera, never geometry).

## Step 1: the brief

The harbour brief (`project/harbour/BRIEF.md`) was written before any image existed: site, grid, storey table, both buildings, the bridge, structure, envelope, services, disciplines, phases and planted problems. Every later decision was recorded back into it, marked *decided 2026-12-05*.

## Step 2: reference sketches

`sketches.py` draws six PNGs with matplotlib, every dimension taken from the brief: the harbour site plan, Building A's south and north elevations, the warehouse's south elevation, a massing view from the south-west, and the KMU office's south elevation. They are deliberately plain: labelled line drawings with real dimensions, levels and grid lines, so an image model has an unambiguous layout to follow and a reviewer has something to check images against.

The first versions had problems an image model would copy: a north arrow pointing the wrong way (the sheet is in project coordinates; true north is 12° west of up on it), overlapping labels, the warehouse entrance cutting through windows, trees drawn in front of the building they stand behind. They were fixed before any prompt was run. **Check the sketches as carefully as the images: errors in them propagate.**

**An aside worth keeping in the chapter: a quick render first.** Before the images came back, a massing model was built in Blender from the brief by script (`concept_render.py`) and rendered in Cycles in under a minute. It was dimensionally exact and recognisably the building, but lifeless: no people, no life, plain surroundings. The image model's results, a few minutes later, were far better as mood pieces and far worse as records of the design. That contrast is the chapter's division of labour: **image models for mood, renders from the model for truth.**

## Step 3: the image brief

### What the images are for

The rule written at the top of the image brief, and the reason the review in step 5 is strict:

> These are concept illustrations, not model output. They give readers a picture of the finished building before a chapter builds it, and they work as part openers, the cover and the web hero. Any image that might pass for a Bonsai render or a screenshot gets the caption *Illustration — not produced from the model*. […] So the images must agree with the model: same storey count, same window rhythm, same materials. An image that shows a seventh storey or arched windows on Building A teaches the wrong building. Accuracy matters more than drama.

### Style rules (apply to every prompt)

- **Look:** realistic architectural visualisation, the kind a mid-sized German practice shows a client. Clean, calm, believable. No fantasy lighting, no lens flare, no dramatic sky.
- **Light:** soft late-morning daylight or bright overcast, sun from the south-east. Building A's south façade is in light.
- **Season:** early autumn. Plane trees still green with a little yellow.
- **People:** a few, small, ordinary, going about their day: cyclists, a delivery bike, a parent with a pushchair, café customers. No faces in close-up and no posed models. People give scale, not story.
- **Cars:** few and parked. It's a pedestrian-friendly harbour street.
- **Text and signage:** none legible. Shop signs read as blank panels or abstract shapes. Image models garble lettering, and real brand names must not appear.
- **Camera:** eye level (1.6 m) or a believable drone height (40–80 m). No fisheye, no extreme wide angle, verticals kept vertical (two-point perspective).
- **Aspect ratios:** 3:2 landscape for part openers and the web; 2:3 portrait for the cover (crop room for the title at the top).
- **Setting:** south-west Germany on the Rhine. Neighbouring buildings are plain post-war and 19th-century harbour buildings, 3–5 storeys, rendered or brick, kept muted and slightly out of focus.

#### Negative guidance (append to every prompt)

> No legible text, logos or brand names. No extra storeys or towers. No curved or organic façades. No arched windows on the new building. No palm trees, no snow, no sunset, no night scene. No people looking at the camera. No drone or aircraft in the sky. Not a cartoon, not a watercolour, not a 3D-game look.

### Descriptions (current)

#### The site

A fictional plot of 92 × 46 m on a Rhine harbour basin in south-west Germany. Hafenstraße runs along the south side, and the kept stone quay wall runs along the north side, about 0.8 m lower than the street. Two big old plane trees stand near the quay at the west end, and a grassed strip runs along the quay edge. Across the basin there are working harbour buildings, cranes in the far distance and a few moored barges. Keep these muted.

#### Building A: new mixed-use block

- **Size:** 48 m along the street × 16.8 m deep, 21.5 m to the roof: six storeys above ground, one basement.
- **Storeys:** ground floor shops (4.5 m high); three office floors (3.4 m each); two apartment floors (3.4 m each).
- **South façade, ground floor to level 3:** a flush unitised curtain wall of clear glass on a 1.35 m vertical module. At each floor slab there is a horizontal band of dark grey-blue opaque spandrel glass. On the ground floor, the glazing contains three shop entrances, a recessed office lobby door near the west end and an apartment lobby door near the east end. A slim signage band or canopy line runs just above the ground floor.
- **South façade, levels 4–5:** a lighter, residential top. Warm off-white render with full-height windows in pairs and six precast concrete balconies per floor, each with a vertical-bar steel balustrade. The change from glass base to rendered top should read clearly.
- **Roof:** green roof (sedum), PV panels tilted toward the south on the west half, and a metal-louvred plant enclosure about 2.8 m tall set back on the east half.
- **Corners (adopted from GPT round 1):** the glass base turns both south corners and returns 6 m along the east and west ends, with an all-glass corner. On levels 4–5 the end apartments have corner balconies that wrap the south-west and south-east corners.
- **Other façades:** beyond those returns, render with regular punched windows. The north (rear) façade has six full storeys, flush, with no setback and no balconies, and two 1.35 m wide windows per 8 m bay on every floor: office windows on levels 1–3, full-height French windows on levels 4–5.
- **Construction mood:** precise, rectilinear, contemporary German, nothing showy.

#### Building B: 1928 brick warehouse (kept and converted)

- **Size:** 32 m along the street × 14 m deep, two storeys, standing 9 m east of Building A.
- **Height:** eaves +8.40 m, ridge +11.40 m. The ridge runs east–west, so the street sees the long side and the roof slope, with gables at the east and west ends. *(Confirmed in `BRIEF.md`, 2026-12-05.)*
- **Walls:** red-brown clinker brick, cleaned and repointed, with a darker brick string course at first-floor level (+4.20 m).
- **Windows.** Eight bays on each long side. Round brick heads with a full 0.80 m rise above straight jambs. Slim dark steel divides the 1.60 m width into four lights. Three rows below the spring and vertical bars continuing into the arch. Lower openings 2.80 m tall, upper ones 3.00 m. Leave the deep brick reveals exposed inside and out.
- **South wall.** Keep all eight arched bays at ground level. The early sketch of an entrance through two bays predates the window survey. The converted opening is upstairs in the west gable, at the bridge.
- **Roof:** new standing-seam metal roof in mid-grey.
- **Inside.** Double-height market with exposed brick and timber stalls. Keep the original timber gallery in the western three bays. Face west towards the glazed bridge doors. The open steel stair, wall handrail and steel balustrade are on your right, the glazed lift on your left. A slim steel guard follows the gallery edge between them.

#### The bridge

A fully glazed steel bridge crosses the 9 m gap. In plan it skews 1.40 m south from the office corridor to the centre of the west gable. Keep two slender Warren trusses inside the glazing. The deck is 3 m wide at the walls and falls from +4.50 to +4.20 m. Each glazed door pair sits inside the trusses, 400 mm from both deck edges.

#### Forecourt and yard

- **Forecourt:** pale granite paving between the two buildings, with a row of steel cycle stands.
- **Yard:** north of Building A, over the basement car park: planting beds, a small play area and benches.
- **Parking:** a ramp down to the basement at the east end of the yard; eight surface parking bays north of the warehouse, where a demolished lean-to shed once stood.

## Step 4: the prompts

### Round 1 prompts, as first run

Each prompt names the sketches to attach, and the negative guidance is appended to every one.

#### Prompt: KMU from the street (3:2)

Attach `kmu-south.png`.

> Realistic architectural visualisation of a small three-storey office and shop building on a quiet small-town street in south-west Germany, seen from across the street at eye level, slightly to the left of centre. The building is a plain rectangular block 18 m wide and about 10.5 m tall with a flat roof and a thin grey metal parapet coping. Smooth off-white render walls. Follow the attached elevation exactly for the openings: on the ground floor, two large square shop windows near each end and a central double door in timber and glass; on each of the two upper floors, three evenly spaced square windows aligned above each other. Slim dark-grey aluminium window frames. A shop interior with a counter and shelves is visible through the ground-floor windows. Pavement in grey concrete paving, one young street tree, a bike stand with two bicycles, a pedestrian passing. Soft late-morning daylight, early autumn. Calm, believable, client-presentation quality.

Then append the negative guidance.

#### Prompt H1: Hafenstraße street view (3:2), the main image

Attach `harbour-building-a-south.png`, `harbour-warehouse-south.png` and `harbour-massing.png`.

> Realistic architectural visualisation of a new mixed-use harbour development on a street in a Rhine port town in south-west Germany, seen at eye level from the far pavement, looking north-east along the street. On the left is a new six-storey block, 48 m long and 21.5 m tall. Its lower four storeys are a flush glass curtain wall with narrow vertical mullions and dark grey-blue opaque bands at each floor slab, with shops on the ground floor. Its top two storeys are warm off-white render with pairs of full-height windows and precast concrete balconies with vertical steel balustrades. Follow the attached elevations exactly. On the right, set back 9 m, is a two-storey 1928 red-brown brick warehouse with tall round-arched steel windows, a darker brick string course and a grey standing-seam metal pitched roof. A slim, fully glazed steel bridge links the two buildings at first-floor level over a paved forecourt with cycle stands. A few pedestrians and cyclists, a café table outside the warehouse. Soft late-morning daylight, early autumn, calm and believable.

Then append the negative guidance.

#### Prompt H2: aerial from the south-west (3:2), part opener for the Intermediate tier

Attach `harbour-site-plan.png` and `harbour-massing.png`.

> Realistic aerial architectural visualisation, drone view from about 60 m high to the south-west, of a harbour development on a Rhine port basin. Follow the attached site plan and massing exactly. A long six-storey block with a glass lower half, a rendered top with balconies and a green roof with solar panels and a louvred plant enclosure. Beside it, a two-storey brick warehouse with a grey pitched metal roof, joined to the block by a short glazed bridge at first-floor level. A street along the front. A planted yard behind the block, eight parking bays behind the warehouse. A stone quay with a strip of grass and two large old plane trees along the water at the back, and the harbour basin with a few moored barges beyond. Neighbouring plots in muted, plain 3–5 storey buildings. Soft daylight, early autumn.

Then append the negative guidance.

#### Prompt H3: from the quay at the water (3:2), part opener for the Advanced tier

Attach `harbour-site-plan.png`.

> Realistic architectural visualisation from the edge of a stone harbour quay, eye level, looking south across a planted courtyard toward the rear (north) side of a new six-storey mixed-use block, with two large old plane trees framing the left of the image. The rear façade is plain off-white render with regular punched windows on every floor; the top two floors are apartments. To the right, the gable end of a 1928 brick warehouse with a grey pitched metal roof and a glazed bridge at first-floor level joining the two buildings. Courtyard with planting beds, a small play area and benches. Calm water and a moored barge in the near foreground at the bottom edge. Soft late-morning light.

Then append the negative guidance.

#### Prompt H4: inside the market hall (3:2)

Attach `harbour-warehouse-south.png`.

> Realistic interior architectural visualisation of a converted 1928 brick warehouse used as a market hall. Exposed red-brown brick walls with tall round-arched steel windows letting in daylight. A new steel roof structure, slim steel rafters and a ridge beam, under a pitched roof with a timber deck. Timber market stalls with produce and baked goods, no legible signs. A café on a steel mezzanine along one end wall with people at tables. Polished concrete floor. Warm but natural light. A handful of shoppers.

Then append the negative guidance.

#### Prompt H5: the bridge from below (2:3 portrait), cover candidate

Attach `harbour-massing.png`.

> Realistic architectural visualisation, portrait format, looking up from a paved forecourt at a slim fully glazed steel link bridge spanning 9 m between the glass curtain wall of a new six-storey building on the left and the red-brown brick gable of a 1928 warehouse with round-arched windows on the right. Diagonal steel truss members are visible through the bridge glazing. Clear blue sky with soft light. Keep the top third of the frame fairly clear (sky and the upper rendered storeys of the new building) for a book title.

Then append the negative guidance.

### Current prompts, after two rounds

What changed and why:

- **H1 street view and H2 aerial:** Building A's glass base now turns the corner and runs about 6 m along the end façade, and the corner balconies wrap the corner, because round 1's images did this and it was adopted (decision 1 below).
- **H3 quay view:** "exactly six full storeys, flush façade, no set-back top floor, no balconies on this side" was added, because round 1 drew five storeys with a set-back top floor. `harbour-building-a-north.png` is now attached, with the decided window layout.
- **H4 market hall:** the hall is double-height, with the café gallery at the bridge end and the bridge arriving through the gable, because round 2 showed a double-height hall that the brief as written didn't allow, and resolving it moved the gallery (decisions 4 and 5).

#### Prompt H1: Hafenstraße street view (3:2), the main image

Attach `harbour-building-a-south.png`, `harbour-warehouse-south.png` and `harbour-massing.png`.

> Realistic architectural visualisation of a new mixed-use harbour development on a street in a Rhine port town in south-west Germany, seen at eye level from the far pavement, looking north-east along the street. On the left is a new six-storey block, 48 m long and 21.5 m tall. Its lower four storeys are a flush glass curtain wall with narrow vertical mullions and dark grey-blue opaque bands at each floor slab, with shops on the ground floor; the glass turns the corner with an all-glass corner and returns about 6 m along the end façade. Its top two storeys are warm off-white render with pairs of full-height windows and precast concrete balconies with vertical steel balustrades; the corner balconies wrap around the building corner. Follow the attached elevations exactly. On the right, set back 9 m, is a two-storey 1928 red-brown brick warehouse with tall round-arched steel windows, a darker brick string course and a grey standing-seam metal pitched roof. A slim, fully glazed steel bridge links the two buildings at first-floor level over a paved forecourt with cycle stands. A few pedestrians and cyclists, a café table outside the warehouse. Soft late-morning daylight, early autumn, calm and believable.

Then append the negative guidance.

#### Prompt H2: aerial from the south-west (3:2), part opener for the Intermediate tier

Attach `harbour-site-plan.png` and `harbour-massing.png`.

> Realistic aerial architectural visualisation, drone view from about 60 m high to the south-west, of a harbour development on a Rhine port basin. Follow the attached site plan and massing exactly. A long six-storey block with a glass lower half, a rendered top with balconies and a green roof with solar panels and a louvred plant enclosure. Beside it, a two-storey brick warehouse with a grey pitched metal roof, joined to the block by a short glazed bridge at first-floor level. A street along the front. A planted yard behind the block, eight parking bays behind the warehouse. A stone quay with a strip of grass and two large old plane trees along the water at the back, and the harbour basin with a few moored barges beyond. Neighbouring plots in muted, plain 3–5 storey buildings. Soft daylight, early autumn.

Then append the negative guidance.

#### Prompt H3: from the quay at the water (3:2), part opener for the Advanced tier

Attach `harbour-site-plan.png` and `harbour-building-a-north.png`.

> Realistic architectural visualisation from the edge of a stone harbour quay, eye level, looking south across a planted courtyard toward the rear (north) side of a new six-storey mixed-use block (exactly six full storeys, flush façade, no set-back top floor, no balconies on this side), with two large old plane trees at the right of the image (the west end of the site). The rear façade is plain off-white render with two windows per structural bay on every floor: office windows on the middle floors, full-height French windows with guard rails on the top two (apartment) floors. To the left (the east, since we look south), the gable end of a 1928 brick warehouse with a grey pitched metal roof, and a glazed steel bridge at first-floor level joining the two buildings. Courtyard with planting beds, a small play area and benches. Calm water and a moored barge in the near foreground at the bottom edge. Soft late-morning light.

Then append the negative guidance.

#### Prompt H4: inside the market hall (3:2)

Attach `harbour-warehouse-south.png`.

> Realistic interior architectural visualisation of a converted 1928 brick warehouse used as a market hall. Exposed red-brown brick walls with tall round-arched steel windows letting in daylight. A new steel roof structure, slim steel rafters and a ridge beam, under a pitched roof with a timber deck. Timber market stalls with produce and baked goods, no legible signs. Double-height hall. At the far end, a café gallery at first-floor level on old timber and steel floor structure, with a steel guard rail, people at tables, a stair and a glazed lift down to the hall, and the end of a glazed steel bridge arriving through the brick gable wall straight onto the gallery floor. Polished concrete floor. Warm but natural light. A handful of shoppers.

Then append the negative guidance.

#### Prompt H5: the bridge from below (2:3 portrait), cover candidate

Attach `harbour-massing.png`.

> Realistic architectural visualisation, portrait format, looking up from a paved forecourt at a slim fully glazed steel link bridge spanning 9 m between the glass curtain wall of a new six-storey building on the left and the red-brown brick gable of a 1928 warehouse with round-arched windows on the right. Diagonal steel truss members are visible through the bridge glazing. Clear blue sky with soft light. Keep the top third of the frame fairly clear (sky and the upper rendered storeys of the new building) for a book title.

Then append the negative guidance.

## Step 5: reviewing the images

### Round 1 (4 December): KMU, aerial, street view, quay, bridge

| Image | Matches | Deviates |
|---|---|---|
| KMU street view | Almost exact: three storeys, two shop windows and a centre double door, three windows per upper floor, plain render, coping | Windows wider than square; a door transom. Minor. **Kept.** |
| Harbour aerial | Six storeys (four-storey glass base, two rendered floors), green roof, PV and plant box, two-storey arched warehouse with all eight street bays intact, bridge at level 1, play yard, parking behind the warehouse, plane trees on the quay | Glass wraps Building A's east end; more, smaller balconies than the brief. **Kept.** |
| Street view | The glass-to-render split, the Warren-truss bridge, the warehouse's long side to the street, plant enclosure, people and bikes | Glass wraps the west corner; the bridge reads longer than 9 m. **Probably kept.** |
| Quay view | Plane trees, play area, benches, quay wall, barge, warehouse | Five storeys with a set-back top floor and balconies: **a different building. Regenerate.** |
| Bridge from below | The best one: truss, gable with arched windows, clear sky for a title | Building A's east end glazed and balconied, which the brief made plain render. **Cover short-list.** |

The pattern: the image model **kept wrapping the glass round Building A's corners** and adding balconies at the ends. Two ways out: tighten the prompts, or adopt the idea into the brief.

### Round 2 (5 December): quay view and market hall

| Image | Matches | Deviates |
|---|---|---|
| Quay view | Six full storeys, flat rear façade, paired punched windows aligned floor to floor, the warehouse correctly on the left (east, looking south), its gable to Building A, the bridge at level 1; caption added | French windows on level 4 only, short windows on level 5. Minor. **Kept; replaces round 1's.** |
| Market hall | Arched windows, steel roof, timber stalls, polished floor, café mezzanine | **A double-height hall.** The brief kept the 1928 first floor across the whole building, which makes the hall a single storey about 4 m high. The image can't exist under the brief as written. |

### Round 3 (5 December): market hall with the gallery at the bridge end

The corrected H4 produced a hall that gets the hard parts right: double-height, the café gallery across the bridge gable, the bridge arriving through the gable straight onto the gallery floor, the stair and a glazed lift. One real deviation: the gallery is a 3–4 m strip, where the brief keeps 12 m of the 1928 floor (three bays). That's the kind of error the review has to catch even when an image looks finished: **check proportions, not just presence.** A correction prompt (template below) was drafted to deepen it. Image: `gpt-round3/harbour-market-hall.png`.

### The image model reviews the brief (5 December)

Before regenerating, the author gave ChatGPT the revised image brief, the sketches and the round 1 images (`process/gpt-session-1-request-and-kmu.png`) and asked it to proceed. It reviewed the brief first (`process/gpt-session-2-model-reviews-brief.png`): it listed the decisions now in the brief, gave a verdict per image (retain, regenerate, generate), and listed the corrections H3 needed. It also caught **two orientation errors in the prompt itself**, which the human review had missed:

- H3 put the warehouse **to the right**. Looking south from the quay, east is on the left, and the warehouse is east of Building A.
- H3 had the plane trees **framing the left**. They stand at the west end of the site, so looking south they are on the right.

Its round 2 quay view (`process/gpt-session-3-regenerated-quay.png`) already put both where they belong, despite the prompt. It also pointed out that the brief's open questions were stale. All three were fixed in `IMAGE-BRIEF.md`.

**The lesson: review in both directions.** The human checks the images against the brief; the model checks the brief and the prompts for consistency. Each caught errors the other missed. A prompt written in words is easy to get wrong about left and right; the sketches were right, and the model trusted them over the words.

### The review checklist that came out of it

For every image, against the brief and the sketches:

1. **Storey count and heights.** The most common error. Count the floors.
2. **What's on which façade.** Glass, render, balconies, windows: does the image put them where the brief does, including round corners?
3. **Orientation.** Is each building where it should be relative to the viewpoint? (Looking south, east is on the left.)
4. **Structure that has to exist.** Floors, stairs, the bridge's landing. Can the building in the image be built as the brief describes?
5. **Rhythm.** Window pairs per bay, alignment floor to floor.
6. **Materials and colours.**
7. **Text.** None legible; no brands.
8. **Verdict per deviation:** an error (correct the prompt), an idea (adopt into the brief, dated), or a contradiction in the brief itself (resolve in the brief).

## Step 6: decisions the images forced

| # | Date | Trigger | Decision | Recorded in |
|---|---|---|---|---|
| 1 | 4 Dec | Round 1 kept glazing Building A's corners | **Adopt it.** The glass base turns both south corners and returns 6 m to grid B, with an all-glass corner; corner balconies on levels 4–5. The author noted that glazing turning a corner is undocumented even for Revit, which made it an advanced chapter, and then the running example of Part 12: chapter 84 (the missing tool), 82 (geometry from code), 83 (operator), 84 (extension), 85 (MCP server) | `BRIEF.md`, `V2-PLAN.md` |
| 2 | 5 Dec | Sketches showed the warehouse without heights | Eaves +8.40, ridge +11.40, ridge east–west | `BRIEF.md` |
| 3 | 5 Dec | Round 1's quay view showed a rear façade the brief never defined | Two 1.35 m windows per 8 m bay, aligned on every floor; office windows on levels 1–3, French windows on 4–5, service doors and windows on the ground floor | `BRIEF.md` |
| 4 | 5 Dec | Round 2's double-height market hall contradicted the kept first floor | **Adopt the double-height hall** | `BRIEF.md` |
| 5 | 5 Dec | The author: a double-height hall leaves the bridge nowhere to land, and a stair and lift just for the bridge would be silly | **Move the gallery to the bridge end.** Keep the 1928 first floor in the three west bays as the café and events gallery; demolish the rest. The bridge lands on the gallery, its floor falling 0.30 m over 9 m (1:30, level access). The gallery's stair and lift serve the public anyway. It also gives Part 7 a better phasing exercise: existing structure partly kept, partly demolished | `BRIEF.md`, prompt H4 |
| 6 | 5 Dec | ChatGPT's review of the brief | Prompt H3 corrected: warehouse on the left, trees on the right, looking south. Stale open questions replaced with the decisions | `IMAGE-BRIEF.md` |
| 7 | 5 Dec | Running the loop | **Write it up as chapter 101**, with this project's rounds as the worked example | `V2-PLAN.md` |

Decision 5 is the chapter's best example. **The image was wrong about the brief, and the brief was wrong about itself.** It had kept the first floor and also added a "mezzanine café", without saying how they fitted together. The image made the contradiction visible, and the fix was neither the image's version nor the brief's.

## Step 7: feeding back into the sketches

After decisions 1 and 3, the sketches were redrawn to match: the south elevation shows the glass turning both corners with no post and the corner balconies; the massing view shows the 6 m glass return on the west end; a new north elevation shows the decided window layout and the bridge. Prompt H3 now attaches the north elevation. The sketches always show the brief as decided, never an image's version that hasn't been adopted.

### Interior sketches (after round 3)

Round 3 got every element of the market hall but not its proportions, and a correction in words risked another near miss. The author's call: **"GPT is starting to get confused; we need a reference sketch of the interior."** Three were drawn to dimension from the brief: a ground-floor plan with the gallery above, a long section looking north, and a cross-section looking west at the gallery end, composed like the H4 view so the image model can follow it directly. They also fixed two things the brief had left open, the stair (along the north wall) and the lift (glazed, south side), which were then recorded in the brief as proposed. Prompt H4 now attaches all three and names the gallery's depth and which side the stair and lift are on.

The first attempt at the third sketch was a perspective, and it failed twice: the near walls swamped the gallery, and it had north and south swapped (looking west, north is on the right). An orthographic cross-section did the job better. **For a reference sketch, clarity beats realism.**

### Knowing when to stop

With the sketches attached, the image model returned the same image again. The author's verdict: **"This is the closest we're going to get."** The image was accepted as a mood image, with its known deviations (a shallow gallery; stair and lift positions that differ from the sketch) recorded, and the brief left as decided. Image models plateau: past a point, more prompting costs more than it gains. That's where the loop hands over to the model, whose renders carry the true proportions.

## Lessons for the chapter

- **The brief is the source of truth.** Images propose; the brief decides. Record every adopted idea there, dated.
- **Image models invent storeys and drop structure.** Count floors in every image. Check that what's drawn could be built.
- **Attach sketches, and keep them right.** A labelled, dimensioned sketch in the same message does more than a paragraph of words, and a wrong sketch is copied faithfully.
- **Repeated deviations are design ideas.** When the model keeps doing the same "wrong" thing, consider whether it's right.
- **Images expose gaps and contradictions in the brief.** The rear façade had no window layout, the warehouse had no heights, and the first floor and mezzanine contradicted each other. All three were found by looking at images.
- **Label every illustration.** *Illustration — not produced from the model* on anything that could pass for a render or a screenshot.
- **Keep every round** in the repository, with review notes, so the chapter, and anyone checking it, can see how the design moved.
- **Know when to stop.** When the image model plateaus, accept the mood image, record its deviations, and let the model's renders carry the truth. Never change the brief just to match an image you've settled for.
- **When words stop working, draw.** After two near misses on the market hall, interior sections fixed what more prompt text couldn't.
- **Check proportions, not just presence.** Round 3 had every element the prompt asked for, but the gallery was a quarter of its specified depth.
- **Let the image model review the brief too.** Ask it to check the prompts against the sketches before generating. It caught a left–right error in a prompt that a human review missed.
- **Image models for mood, the model for truth.** Concept images, and renders from the model matched to them, do different jobs. The second half of the chapter (an agent matching Cycles renders to the concepts through the chapter 88 MCP server, allowed to change materials, lighting and camera but never geometry) closes the loop.
- **To research before writing:** the licensing and attribution terms of generated images for a printed book and a CC-licensed text, and the publisher's position (decision 7 in the plan).

## Props: importing them or building them

The concept images are full of things the BIM model never has: trees, people, market stalls, crates of fruit, café tables, bicycles. A matched render needs them too, or it looks like an empty model beside a lived-in image. This section of chapter 101 covers where props come from and how they're kept apart from the IFC.

**What goes in the IFC and what doesn't.** The rule for the book:

| Prop | In the IFC? | Why |
|---|---|---|
| Market stalls, café gallery tables and chairs, shop counters | Yes, as `IfcFurniture` with a type | They're part of the design: they're scheduled, counted and placed by the architect |
| Street trees on the quay | Yes, as `IfcGeographicElement` (landscaping), simple geometry | Their positions are design decisions; the render can swap in a detailed tree at the same point |
| People, produce, crates, bicycles, boats, clutter | No | Render dressing only: kept in a separate Blender collection, never exported |

The pattern: the IFC holds a simple stand-in where a prop is a design decision. The render swaps it for a detailed mesh, using the IFC element's placement, so moving the stall in Bonsai moves the rendered stall.

**Importing props.** Sources to cover, each with its licence checked when the chapter is written (licences and terms change):

- Blender's own asset libraries and the Asset Browser: drag in, append or link.
- Free CC0 libraries such as Poly Haven (models, HDRIs, textures) and other CC0 model packs.
- Marketplaces and add-ons such as BlenderKit and Sketchfab: per-asset licences, and attribution rules where they apply.
- People: 3D scanned or generated humans versus 2D cut-out people on cards. Check the licence on both, and whether a commercial book allows it.
- Formats: `.blend` (append or link), glTF/GLB (best for imports), FBX and OBJ. Expect scale, units, axes and material fixes on import.

The checklist the chapter gives readers is: licence allows a commercial book; credit recorded in the book's asset register (`project/visual/ASSETS.md`); polygon count sensible for the scene; materials converted to Principled BSDF; scale checked against a 1.8 m person.

**Building props in Blender.** Some props are faster to build than to find, and building them teaches reusable skills:

- The fruit stall from primitives: a timber table, crates from scaled cubes with a bevel, and produce as instanced spheres with random colour by object info.
- Geometry Nodes for scattering: fruit in crates, people across the quay, leaves on a tree. One node group, many variations, controlled by a seed.
- Trees: Blender's Sapling Tree Gen add-on or Geometry Nodes trees, kept low-poly for distance and swapped for a detailed asset in close-ups.
- Library overrides and linked collections, so one stall built once is reused across every bay.

**Matching the concept.** The concept images set the props' density and mood: the number of shoppers, how full the stalls are, the umbrella on the quay. The chapter's agent workflow (through the chapter 88 MCP server) can place and scatter props to match. It never moves IFC elements to suit a picture: the model stays true, and only the dressing changes.

## The argument for the model

The author's conclusion after the market hall plateaued: this **proves the case for building the model in 3D and rendering it in Blender.** Every failure in the loop is one a render from the model can't have:

| Failure in the image loop | Why a render from the model can't have it |
|---|---|
| Five storeys and a set-back top floor (round 1, quay) | The model has six flush storeys; the render shows what's modelled |
| Warehouse and trees on the wrong sides (prompt H3) | The camera sees the site as it is; east can't become west |
| A 3–4 m gallery instead of 12 m (rounds 3 and 4, market hall) | The gallery is 12 m in the model, so it's 12 m in every render |
| A design change means re-prompting and hoping | Change the model, re-render: every view updates |

What the image model did better: mood, people and life, in minutes, before any model existed. So the chapter's division of labour: **concept images to explore and communicate early; the model, rendered in Blender, for anything that has to be true.** The chapter's second half closes the loop on this very image: a Cycles render of the market hall from the model, matched to the concept's materials, light and camera by an agent through the chapter 88 MCP server, set side by side with the concept, its shallow gallery next to the real 12 m one.

## Prompt templates for readers

**Image prompt.** Fill from the brief; attach the named sketches in the same message; append the negative guidance.

> Realistic architectural visualisation of [project, one line], seen [viewpoint: eye level / drone height, from where, looking which way]. [The main building: size, storeys, what each part of each visible façade is made of, in the order the eye meets it.] Follow the attached [sketch names] exactly for [what the sketch fixes: openings, storeys, layout]. [Second building, links, landscape.] [People and activity: few, small, ordinary.] [Light, season.] Calm, believable, client-presentation quality.

**Correction prompt** (after a review):

> Same view as before, with these corrections, everything else unchanged: [numbered list, each tied to the brief, e.g. "exactly six full storeys, flush façade, no set-back top floor"]. Follow the attached [sketch] for [what it fixes].

**Review prompt** (for a language model checking an image against the brief; attach the image, the brief and the sketches):

> Review this concept image against the attached brief and sketches. For each of these, say whether the image matches, and quote the brief where it doesn't: storey count and heights; what each façade is made of, including at the corners; orientation and position of each building; structure that has to exist for the image to be buildable; window rhythm and alignment; materials and colours; any legible text. Then classify each deviation as an error to correct in the prompt, an idea worth adopting into the brief, or a contradiction within the brief itself, and say why.
