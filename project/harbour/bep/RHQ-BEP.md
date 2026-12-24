# Rheinhafen Quarter: BIM execution plan

**Version:** 1.0, design stage (HOAI 3), 2027-01-11. Prepared by KMU Architekten as lead appointed party, for the developer as appointing party. Fictional, like the project, as the reference for Chapter 98 of *Bonsai for Blender: In Practice*.

This plan says how the project's information is produced, exchanged, checked and handed over. Everything it requires is written in an open standard, so any party can meet it with the software of its choice, and most of it is checked by script.

## 1. Parties and responsibilities

| Code | Party | Produces | Information manager |
| --- | --- | --- | --- |
| KMU | KMU Architekten | Architecture, federation, coordination, this plan | KMU's BIM coordinator |
| SRG | Statik Rhein GmbH | Structure: physical and analysis models | SRG |
| HTS | Haustechnik Süd | Mechanical and plumbing | HTS |
| EPK | Elektroplan KA | Electrical | EPK |
| VMW | Vermessung Weber | Survey: terrain, existing buildings, scans | VMW |
| BGK | Baugrund Karlsruhe | Site investigation | BGK |
| IVK | Ingenieurbüro Verkehr Karlsruhe | Roads and the basin bridge | IVK |

## 2. Standards

| What | Standard |
| --- | --- |
| Models | IFC4, Design Transfer View; IFC4X3 for roads, bridges and geotechnics |
| Information requirements | IDS 1.0, one file per stage: `ids/RHQ-EIR-design.ids`, `ids/RHQ-EIR-tender.ids`; at handover `ids/RHQ-handover.ids` |
| Classification | Uniclass 2015 for elements and spaces; DIN 276 for costs; DIN 277 for areas |
| Issues | BCF 3.0, through the project's BCF server |
| Coordinates | EPSG:25832 and DHHN2016; project origin A/1 at 451 560 E, 5 429 027.5 N, 107.50 m; map conversion scale 1.0 |
| Handover | COBie 2.4 from the handover model; Brick for the ventilation's control points |
| Naming | `RHQ-<originator>-<volume>-<level>-M3-<discipline>-<number>.ifc`, as in the KMU office standard § 1 |

## 3. Models

One model per discipline and originator, federated by reference, never merged ([`RHQ-deliverables.csv`](RHQ-deliverables.csv) lists them). Each party models only its own elements. Coordinates are shared; no model is moved to fit another.

## 4. Level of information need

Per stage, as the IDS files: what's in them is required, and what isn't is not. The design stage asks for classification, fire ratings and numbered spaces from architecture and structure; the tender stage adds thermal and acoustic values. Geometry is as the office standard's modelling rules. The requirements apply to what will stand after the works: elements with the status `DEMOLISH` are left out of the checks (added 2026-12-16, after the tender check asked for U-values on the warehouse's outgoing windows. The current check omits 36 windows and two timber loading pairs).

## 5. Coordination

- Every Monday: each party shares its model; KMU federates and runs the clash rules of `RHQ-clash-sets.json`.
- Issues as BCF topics, assigned to a party, with a due date; closed by the party that raised them.
- Every model passes the office's issue checks before it's shared (`standard/check_issue.py`).

## 6. The register

[`RHQ-deliverables.csv`](RHQ-deliverables.csv) lists every container, its originator, the stage it's due at, and the requirements it must meet. [`check_register.py`](check_register.py) checks the register's names and the current models against it, and runs weekly.

## 7. Changes to this plan

By KMU's BIM coordinator, agreed with the parties, recorded in the repository's history.
