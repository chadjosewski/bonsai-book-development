# The Moorbrück gas plant: brief

**Status:** confirmed 2026-12-16 (draft 2), with the open questions decided by Chad (§ 11). Values marked *(illustrative)* are plausible, not engineered: no process or piping engineer has checked them. The reference project for Part 16 (Process piping, Chapters 102–105) of *Bonsai for Blender: In Practice*. It's fictional: the field, the operator, the site and the numbers are invented to exercise Bonsai. The plant is a teaching model, sized and arranged to be plausible, not designed: it isn't a basis for any real plant.

This brief is the specification the plant is modelled from, as the Rheinhafen Quarter's is. The build scripts in `project/gasplant/build/` must produce what it describes; the equipment's positions and nozzles are in `build/definitions.py`, the lines in `lines.csv`, the pipe classes in `pipe-classes.csv`. Change the brief first, then the scripts.

## 1. The plant in one paragraph

Moorbrück is a small onshore gas field in the moorland of Lower Saxony, with four wells. Their gas arrives at the plant by one gathering line, wet and warm, with some condensate and water. The plant separates the liquids, compresses the gas, dries it with triethylene glycol (TEG), meters it and sends it into the regional transmission grid. Anything the plant has to relieve goes to a flare through a knock-out drum. The gas is sweet: no hydrogen sulphide to remove, so no amine unit.

## 2. Site

| Item | Value |
| --- | --- |
| Location | Moorbrück, a fictional field near Meppen, Lower Saxony, Germany |
| Plot | 110 × 70 m inside the fence, a gravel pad on compacted fill, flat; access road to the south |
| Level | Finished pad level ±0.00 = 18.20 m NHN *(illustrative)* |
| Plant north | Square to true north; the plot's long side runs east–west |
| Coordinates | `EPSG:25832` (ETRS89 / UTM zone 32N); plant origin at the south-west fence corner, 370 000 E, 5 840 000 N *(illustrative)* |
| Neighbours | Farmland. The flare stands in the north-east corner and the control room by the gate in the south-west, at least 90 m apart (§ 5) *(illustrative)* |

## 3. Process

| Item | Value |
| --- | --- |
| Design flow | 1.2 million Sm³/d of gas (about 42 MMSCFD) *(illustrative)* |
| Inlet conditions | 35 bar(g), 40 °C, saturated with water; 15 m³/d condensate, 10 m³/d produced water *(illustrative)* |
| Export conditions | 70 bar(g), 35 °C, water dew point −8 °C at 70 bar *(illustrative)*. The gas is lean, so TEG dehydration alone meets the export spec: no hydrocarbon dew-point unit |
| Units, in order | Inlet: pig receiver, slug catcher, inlet separator → Compression: two compressor trains (2 × 50 %), each with suction scrubber, compressor, aftercooler → Dehydration: glycol contactor, TEG regeneration package → Metering: ultrasonic fiscal meter run, 2 × 100 % → Export: pig launcher, export line to the fence |
| Liquids | Condensate to two storage tanks and truck loading; produced water to a water tank and truck loading |
| Relief | Relief valves and blowdown into a flare header, a flare knock-out drum, and an elevated flare |
| Utilities | Instrument air (compressor and receiver), nitrogen bottles for purging, fuel gas (letdown from the export gas), a closed drain drum |

## 4. Equipment

About 30 items, each an IFC element of the right class, with a tag, a type and its nozzles as ports. Sizes are for the model, not from a design *(illustrative)*. Classes are checked against IFC4X3 ADD2's enumerations; where none fits, the type is `USERDEFINED` with the name given.

| Tag | Item | IFC class (IFC4X3) | Size, for the model |
| --- | --- | --- | --- |
| `V-101` | Pig receiver | `IfcPipeFitting` (USERDEFINED: `PIGTRAP`) | DN 400 barrel, 6 m |
| `V-102` | Slug catcher | `IfcTank` (PRESSUREVESSEL) | Horizontal, Ø 2.4 × 12 m |
| `V-103` | Inlet separator, three-phase | `IfcTank` (PRESSUREVESSEL) | Horizontal, Ø 1.8 × 7 m |
| `V-201A/B` | Compressor suction scrubbers | `IfcTank` (PRESSUREVESSEL) | Vertical, Ø 1.2 × 4 m |
| `K-201A/B` | Gas compressors, reciprocating, gas-engine driven | `IfcCompressor` (RECIPROCATING) | Package 12 × 5 × 4 m on a skid |
| `E-201A/B` | Compressor aftercoolers, air-cooled | `IfcHeatExchanger` (USERDEFINED: `AIRCOOLED`) | 8 × 4 m bay on legs, 4 m high |
| `C-301` | Glycol contactor | `IfcTank` (PRESSUREVESSEL) | Vertical, Ø 1.4 × 10 m |
| `X-302` | TEG regeneration package (reboiler, still column, surge drum, pumps, filters) | `IfcElementAssembly`, its parts typed | Skid 10 × 4 m |
| `E-301` | Gas/glycol exchanger | `IfcHeatExchanger` (SHELLANDTUBE) | Ø 0.6 × 4 m |
| `FT-401A/B` | Fiscal ultrasonic meter runs | `IfcFlowMeter` (GASMETER) | DN 300 runs, 10 m straight |
| `V-501` | Pig launcher | `IfcPipeFitting` (USERDEFINED: `PIGTRAP`) | DN 300 barrel, 5 m |
| `T-601/602` | Condensate tanks | `IfcTank` (STORAGE) | Ø 4 × 6 m |
| `T-603` | Produced water tank | `IfcTank` (STORAGE) | Ø 3.5 × 5 m |
| `P-601A/B`, `P-603` | Truck loading pumps | `IfcPump` (ENDSUCTION) | Skids 2 × 1 m |
| `V-701` | Flare knock-out drum | `IfcTank` (PRESSUREVESSEL) | Horizontal, Ø 2.0 × 6 m |
| `FL-701` | Elevated flare | `IfcBurner` (USERDEFINED: `FLARETIP`) on a guyed stack, `IfcColumn` (COLUMN) | 30 m stack *(illustrative)* |
| `V-801` | Closed drain drum | `IfcTank` (PRESSUREVESSEL) | Horizontal, buried, Ø 1.5 × 4 m |
| `X-901` | Instrument air package, with receiver `V-901` | `IfcCompressor`, `IfcTank` | Skid 4 × 2 m |
| `V-902` | Fuel gas scrubber | `IfcTank` (PRESSUREVESSEL) | Vertical, Ø 0.6 × 2.5 m |

## 5. Layout

| Item | Value |
| --- | --- |
| Arrangement | Units west to east in process order: inlet, compression, dehydration, metering and export, either side of one central pipe rack |
| Pipe rack | Steel, east–west, 66 m long in eleven 6 m bays (x 31 to 97), two tiers at +5.0 and +7.0 (top of steel), 6 m wide (y 36 to 42) *(illustrative; 70 m in draft 2, changed to whole bays when modelling, 2026-12-16)* |
| Platforms | Grating platforms with ladders or stairs at valves and nozzles above 2.0 m: contactor, scrubbers, separators |
| Roads | A 6 m ring road for maintenance and fire access; truck loading at the south-east |
| Buildings | Control room and electrical building (one block, 18 × 9 m) by the gate, a compressor shelter roof over `K-201A/B` at +6.5 |
| Spacing | No company standard exists, so the plant follows published loss-prevention guidance, as minimums *(illustrative)*: flare to control room at least 90 m (GAP.2.5.2 gives 300 ft between a service building and a flare); control room at least 15 m from the nearest process equipment; storage tanks one diameter apart. Chapter 103 checks the layout against these |

## 6. Piping

| Item | Value |
| --- | --- |
| Code | ASME B31.3 Process Piping |
| Pipe classes | Four, in a written piping specification: `A1` carbon steel, Class 150: utilities, condensate, produced water, flare, drains and TEG regeneration; `C1` carbon steel, Class 300: the inlet at 35 bar(g), up to the compressor suction; `B1` carbon steel, Class 600: compressor discharge, dehydration (the contactor runs at 70 bar(g)), metering and export; `G1` galvanised: instrument air |
| Sizes | DN 15 to DN 400; the inlet and export headers DN 300–400 |
| Line numbers | `<size>-<service>-<sequence>-<class>-<insulation>`, for example `300-PG-1012-C1-N`. Services: `PG` process gas, `FG` fuel gas, `CO` condensate, `PW` produced water, `TG` TEG, `FL` flare, `DR` drains, `IA` instrument air, `N` nitrogen |
| Lines | 54, in `lines.csv`: every process, liquid, relief, drain, fuel gas and instrument air line between the equipment *(draft 2 had "a few hundred": changed when modelling, 2026-12-16, to what a reader can follow line by line)* |
| Components | Pipe, elbows, tees, reducers, flanges, gaskets, gate, globe, ball and check valves, control valves, relief valves, spectacle blinds; supports on the rack |
| Instrument tags | ISA 5.1 style: `PT-1012`, `FT-4011`, `LT-1031`, `PSV-1021`; instrument connections on the lines, instruments not modelled in detail |
| Insulation | Hot TEG lines and the reboiler only; personnel protection where above 60 °C |

## 7. Steel structures

Pipe rack, equipment platforms, ladders and stairs, pipe supports and shoes. Profiles from a European catalogue (HEA, HEB, IPE, UPN, L), as in Part 3 of the Core tier.

## 8. Models and deliverables

| Model | Holds |
| --- | --- |
| `MBR-EQP` | Equipment, with nozzles as ports |
| `MBR-PIP` | Piping, as systems per service, connected port to port |
| `MBR-STR` | Pipe rack, platforms, stairs, supports |
| `MBR-CIV` | Pad, foundations, roads, buildings (simple) |

Deliverables, for Chapter 105: a line list, an equipment list, isometrics for three lines, a plot plan, and a federated model checked with IDS.

## 9. IFC

IFC4X3 ADD2, because IFC4 lacks several process and distribution classes the plant needs. Each line's elements belong to an `IfcDistributionSystem` for its service (`PG`, `FL`, …), each pipe, fitting and valve has ports, and every port inside the piping model is connected; the ports at equipment are matched to the nozzles in `MBR-EQP` by position (Chapter 104). Pipe classes are property sets on types, with a material profile set for each pipe size. Line numbers are properties on every element of the line (`MBR_Line`).

## 10. Planted problems

Like the Rheinhafen Quarter, the plant carries deliberate faults for Chapters 104 and 105 to find: an unconnected port, a valve with the wrong pressure class for its line, a line routed through a platform, and a missing relief path. Kept as decided 2026-12-16. *The construction issue, C01 (Chapter 105.1, 2026-12-17), fixes all four in `definitions.construction_issue()` and `lines-C01.csv`: the drain joined, a Class 600 gate valve, V-201A's platform at +3.400, and `PSV-1021` on V-102 with relief line `80-FL-7010-A1-N`. It also adds pipe supports off the rack, level transmitters `LT-1002`, `LT-1005`, `LT-1007` and `LT-3004`, and `PT-6001`. The design issue's models keep the faults, for the checks' tests.*

## 11. Decisions, 2026-12-16

Decided by Chad, walking through draft 1; no engineer has checked them.

1. Process conditions (§ 3) kept as drafted.
2. The gas is lean: TEG dehydration only, no hydrocarbon dew-point step.
3. ASME B31.3, with four classes. Draft 1 put dehydration in the Class 300 class, but the contactor runs after compression at 70 bar(g), above Class 300's rating for carbon steel, so dehydration moved to `B1`, Class 600.
4. An elevated flare, 30 m stack, in the north-east corner.
5. Spacing from published guidance, as minimums (§ 5).
6. Two reciprocating, gas-engine-driven compressor trains, 2 × 50 %.
7. IFC classes as in § 4, checked against IFC4X3 ADD2.
8. The four planted problems (§ 10).
