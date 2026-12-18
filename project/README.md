# Reference project checkpoints

The book follows one building from an empty file to coordinated documentation. Each chapter that changes the model saves a checkpoint here, so a reader can start any chapter without doing the ones before it.

## The building

| | |
| --- | --- |
| Use | Shops on the ground floor, offices above |
| Footprint | 18 m × 12 m |
| Grid | 01–04 at 6 m centres along X; A–C at 6 m centres along Y |
| Storeys | Ground Floor ±0.000 · Level 1 +4.000 · Level 2 +7.200 · Roof +10.400 |
| Schema and units | IFC4, metres, square metres, cubic metres |
| Location (illustrative) | Karlsruhe, Germany · ETRS89 / UTM zone 32N (EPSG:25832) |

The coordinates are made up for teaching. They are not survey data.

## Files

Naming: `NN-short-description.ifc`, where `NN` is the chapter number. Every checkpoint is saved with the Bonsai version named in `docs/about/edition.md`.

| File | State after |
| --- | --- |
| `09-project-setup.ifc` | Chapter 9: schema, units, header and project name |
| `10-spatial-structure.ifc` | Chapter 10: site, building and four storeys |
| `11-grids.ifc` | Chapter 11: structural grid |
| `12-georeferenced.ifc` | Chapter 12: projected CRS and map conversion |
| `13-libraries.ifc` | Chapter 13: first wall, slab, column and door types |
| `14-walls.ifc` | Chapter 14: EW-340 wall type and exterior walls on three storeys |
| `15-slabs.ifc` | Chapter 15: SL-220 slab type, the base slab and two floor slabs, walls trimmed to the slabs |
| `16-roofs.ifc` | Chapter 16: the roof slab, Level 2 walls trimmed to it |
| `17-structure.ifc` | Chapter 17: column and beam types, two columns and a beam on grid B |
| `18-openings.ifc` | Chapter 18: parametric door and window types, south facade door and windows |
| `19-stair.ifc` | Chapter 19: stair flight, stairwell opening and railing |
| `20-coverings.ifc` | Chapter 20: floor finishes on three storeys and the roof build-up |
| `21-spaces.ifc` | Chapter 21: spaces with names, numbers and quantities; tenancy zones |
| `22-custom-elements.ifc` | Chapter 22: the shop counter as IfcFurniture |
| `23-types.ifc` | Chapter 23: occurrences named by type, unused types purged |
| `24-materials.ifc` | Chapter 24: surface styles and physical properties on every material |
| `25-psets.ifc` | Chapter 25: standard property sets on the wall, slab, column, beam, door and window types (the stair and railing types keep the sets their tools made; FL-80, RF-260 and SP01 have none), an occurrence override, the KMU_Handover custom set |
| `templates/kmu-psets.ifc` | Chapter 25: property set template for KMU_Handover |
| `26-classification.ifc` | Chapter 26: Uniclass on the eleven element types (not SP01) and the three spaces; DIN 277-2 room-use codes (bSDD version 2024.0.1) on the spaces |
| `27-bulk.ifc` | Chapter 27: KMU_Handover cost group and supplier on all external walls |
| `28-validated.ifc` | Chapter 28: Warranty added; passes every specification in `ids/kmu-requirements.ids` |
| `ids/kmu-requirements.ids` | Chapter 28: the reference project's IDS; `ids/make_ids.py` regenerates it with IfcTester |
| `29-drawings.ifc` | Chapter 29: ground floor and Level 1 plans, Level 1 RCP, south elevation, east section |
| `30-annotation.ifc` | Chapter 30: room label, door and window tags, stair arrow, dimensions; tidied grid and level marks |
| `31-styles.ifc` | Chapter 31: all drawings use `drawings/assets/kmu.css` |
| `drawings/assets/kmu.css` | Chapter 31: the office drawing standard, Bonsai's `default.css` plus line weights and material hatches |
| `32-sheets.ifc` | Chapter 32: sheets A-101, A-102 (A3) and A-201 (A2) at revision P01 |
| `layouts/*.svg` | Chapter 32: sheet layouts with the drawing positions used in the book |
| `33-schedules.ifc` | Chapter 33: door and window schedule, room schedule, sheet A-601 |
| `schedules/*.ods`, `schedules/*.json` | Chapter 33: the schedule spreadsheets with column widths, and their export settings |
| `34-quantities.ifc` | Chapter 34: base quantities on every element (with fallback) |
| `35-costs.ifc` | Chapter 35: EUR currency, the manual "Design-stage estimate" and the CSV-imported "design-estimate" cost schedules |
| `costs/design-estimate.csv`, `costs/design-stage-estimate.xlsx` | Chapter 35: the cost CSV for import, and the XLSX export |
| `36-work-schedule.ifc` | Chapter 36: "Construction programme" work schedule with tasks, dependencies, outputs and a 5-day calendar |
| `schedules/construction-programme.xml` | Chapter 36: the programme exported as Microsoft Project XML |
| `37-structural.ifc` | Chapter 37: force units and the analytical model of frame B, with supports and a dead load case |
| `scripts/frame_b.py` | Chapter 37: the script that adds frame B's members and connections |
| `38-services.ifc` | Chapter 38: DU-400x200 duct type, a supply air run with a bend on Level 1, system SA-01 with flow directions |
| `39-handover.ifc` | Chapter 39: numbered windows and floor finishes, manufacturer and warranty data, the facilities contact |
| `fm/kmu-cobie.xlsx` | Chapter 39: the COBie 2.4 export |
| `40-federated.ifc` | Chapter 40: the architectural model without ducts, linking `disciplines/kmu-mep.ifc` |
| `disciplines/kmu-mep.ifc` | Part 7: the mechanical consultant's model, systems SA-01 and SA-02 |
| `scripts/make_mep.py` | Part 7: how `kmu-mep.ifc` was made |
| `58-validated.ifc` | Chapter 57: Chapter 40's model cleaned until it validates without errors |
| `clash/kmu-clash-sets.json` | Chapter 40: the two clash sets, services against structure and clearance |
| `bcf/kmu-coordination.bcf` | Chapter 40: two coordination topics for the services consultant, BCF 2.1 |
| `scripts/make_tower.py` | Chapter 95: generates the 20-storey test tower (not committed; about 5 MB) |
| `82-scripted.ifc` | Chapter 83: the KMU_Daylight property set on the three spaces |
| `scripts/window_report.py`, `scripts/wall_volumes.py`, `scripts/daylight.py` | Chapter 83: a CSV report, a geometry check and the daylight script |
| `recipes/DaylightCheck.py` | Chapter 89: the daylight script as an IfcPatch recipe |
| `42-render.ifc` | Chapter 42: glass and aluminium window materials, Render styles, and External styles pointing at `render/kmu-materials.blend` |
| `render/kmu-materials.blend`, `render/render_scene.py` | Chapter 42: the Cycles material library and the script that sets up the render scene |

## Chapter 8's first project

`first/08-first-project.ifc` is the throwaway project of Chapter 8: a new metric project with one `IfcColumn`, *C-01*. It isn't part of KMU; `project/build/first/` builds it.

Licence: CC BY-SA 4.0.
