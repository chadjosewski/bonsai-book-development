# KMU Architekten: BIM office standard

Version 1.0, December 2026. Kept in the office's `kmu-standard` Git repository with the template, the type library, the property set templates, the classification files, the IDS files and the drawing styles it refers to. Change it by pull request; the BIM lead approves.

## 1. Files

| Item | Rule | Example |
| --- | --- | --- |
| Model files | `<project>-<originator>-<volume>-<level>-<type>-<discipline>-<number>.ifc`, ISO 19650-2 fields | `RHQ-KMU-A-ZZ-M3-ARC-0001.ifc` |
| Project code | Three letters, agreed at appointment | `RHQ` |
| Originator | The company's code: `KMU`, `SRG`, `HTS`, `EPK`, `VMW` | `KMU` |
| Volume | `A`, `B` per building, `ZZ` for the whole site | `A` |
| Level | `ZZ` for a model of several storeys | `ZZ` |
| Type | `M3` 3D model, `DR` drawing, `SH` schedule, `SU` survey | `M3` |
| Schema | IFC4 Add2 TC1, Design Transfer View | |
| Working checkpoints | Short names, `ARC-<nn>-<step>.ifc`, never issued | `ARC-05-envelope.ifc` |

## 2. Coordinates and levels

One project base point, A/1, at E 451 560.000, N 5 429 027.500 (ETRS89 / UTM 32N, EPSG:25832), ±0.00 = 107.50 m NHN (DHHN2016). Project north is grid north, 2.3° east of the map's north. Every discipline model uses the same map conversion. Don't move a model to make it fit: report it.

## 3. Names

| What | Rule | Example |
| --- | --- | --- |
| Storeys | Plain names, in the language of the drawings | `Ground floor`, `Level 1`, `B1` |
| Elements | `<storey> <what> <where> <n>`: unique within the storey | `Level 1 mullion south 12` |
| Types | `<code>-<size>`: two or three letters for the kind, then its main size in mm or cm | `EW-385`, `D-100-210`, `CO-400` |
| Materials | What it is, not where it's used, in the singular | `Concrete`, `Mineral wool` |
| Layer sets and profile sets | The type's name | `EW-385` |
| Custom property sets | `KMU_` and the subject, never `Pset_` | `KMU_Door` |
| Spaces | **Name** the number, **LongName** the use | `04.03`, `3-room apartment east` |

Type codes: `EW` external wall, `IW` internal wall, `CW` core wall, `BW` basement wall, `MW` existing masonry, `SL` slab, `RS` roof slab, `RF` raft, `CO` column, `TB` transfer beam, `D` door, `DP` door in a partition, `W` window, `MU` curtain wall member, `GL` glass, `RP` ramp flight, `LD` landing, `BS` balcony.

## 4. Numbers

| What | Rule | Example |
| --- | --- | --- |
| Storey codes | `U1` below ground, `00` ground, `01` … upwards, `RF` roof | `04` |
| Spaces | `<storey code>.<nn>` | `04.03` |
| Doors and windows | **Tag**: `<building><storey code>-<D or W><nnn>`, numbered per storey from the south-west corner, south to north, then west to east | `A00-D001` |
| Demolished elements | No mark | |

Marks are written by script before each issue, not by hand, so they're always complete and in order. A mark never moves to another element once it's issued.

## 5. Data

| Topic | Rule |
| --- | --- |
| Properties | IFC's `Pset_…Common` first; `KMU_` sets only for what IFC lacks, from the office's templates |
| Values | On the type, unless they differ per occurrence (fire ratings on doors go on the type) |
| Classification | Uniclass 2015 on types and spaces; DIN 276 cost groups on types; DIN 277 area categories on spaces |
| Phases | IFC **Status**: `EXISTING`, `DEMOLISH`, `NEW`, `TEMPORARY` |
| Requirements | The client's IDS files are in `ids/`; every issue passes them, or lists why not |

## 6. The repository

```
kmu-standard/
  KMU-office-standard.md        this document
  template/KMU-template.ifc     storeys, types, materials, styles, contexts
  library/KMU-Library.ifc       the type library (Chapter 51)
  psets/KMU-psets.ifc           property set templates (Chapter 52)
  classification/               Uniclass 2015 and DIN 276 as IFC classifications (Chapter 53)
  ids/                          the office's own IDS, and each client's (Chapter 55)
  styles/                       drawing stylesheets and annotation presets (Part 9)
  scripts/numbering.py          the numbering of section 4
```

Projects start from a tagged release of the repository, such as `v1.0`, and record which release in the project's **Description**. Updating a running project to a newer release is a decision, not an accident.

## 7. Issuing a model

Before each issue: IFC validation passes; the client's IDS passes; the numbering script has run; no proxy elements; no unused types; georeferencing unchanged; the file name follows section 1. Chapter 57 has the checklist.
