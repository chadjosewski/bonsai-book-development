# Bonsai for Blender: In Practice · example files

Example files for the book *Bonsai for Blender: In Practice* by Chad Josewski: the reference projects' checkpoint models, drawings, sheets and schedules, one download per chapter.

## Downloading

Each book version has a [release](../../releases). In a release:

| File | What it is |
| --- | --- |
| `kmu-29-drawings-and-views.zip` | One chapter's files: `start/` is the model as the chapter begins, `finished/` the result and the files the chapter uses, in their folders |
| `29-drawings.ifc` | A single checkpoint model, as linked from the chapter (`26-classification.ifc` is Chapter 26's, and so on) |
| `kmu-complete.zip` | Every checkpoint and file for the KMU project |
| `first-index.json`, `kmu-index.json`, `harbour-index.json` | For each project, every package with its size and SHA-256 checksum |

`v2-preview` is a rolling pre-release that follows the book while it's being written. Once the book is published, each edition gets a fixed release (`v2.0.0`, …) whose files never change, so links in a printed copy keep working.

The files are pinned to **Bonsai 0.9.0post1** on **Blender 5.2**. Open IFC files with *File › Open IFC Project* in Bonsai.

## Check a download

`MANIFEST.json` names the book build these files belong to (`book_build`, printed on the title page of each PDF volume) and gives every file's SHA-256. A release asset with the same name as a file here is the same file, byte for byte. To check one:

- Windows (PowerShell): `Get-FileHash .\project\harbour\ARC-33-construction-issue.ifc -Algorithm SHA256`
- macOS and Linux: `shasum -a 256 project/harbour/ARC-33-construction-issue.ifc`

Compare the result with the file's entry in `MANIFEST.json`, and the release's `*-index.json` for a package. A matching name with a different checksum is a different file: say which build you have when you report a problem.

## Projects

- **KMU office, Karlsruhe:** the small office and shop building of the Core tier.
- **Rheinhafen Quarter, Karlsruhe:** the mixed-use block and market hall of the Intermediate and Advanced tiers, with the consultants' models.
- **Moorbrück gas plant:** the process plant of Part 16 and the digital twin of Part 18.

## The projects' source files

The repository itself (not the release) holds the files the chapters link to, in the folders they name:

- [`project/`](project/): every reference project, its checkpoints, the build step that makes each checkpoint (`project/<project>/build/`), and the standards, libraries, layouts, schedules, IDS files and scripts the chapters use. The services sets of Chapter 77.3 are in [`project/harbour-mec/`](project/harbour-mec/), [`project/harbour-plu/`](project/harbour-plu/) and [`project/harbour-ele/`](project/harbour-ele/), with the shared code in [`project/build/annotate_sets.py`](project/build/annotate_sets.py) and [`project/build/drawing_sets.py`](project/build/drawing_sets.py); the gas plant of Part 16 is in [`project/gasplant/`](project/gasplant/), its drawings step in [`project/gasplant/build/s09_drawings_c01.py`](project/gasplant/build/s09_drawings_c01.py), the isometrics in [`project/gasplant/deliverables/`](project/gasplant/deliverables/).
- [`scripts/`](scripts/): the scripts the chapters run outside a project folder: `drawings/` (making a set's drawings and sheets in Blender, printing sheets to PDF), `render/` and `twin/` (Part 18's USD export and captures), and `build_project.py`, which rebuilds a project's checkpoints from an empty file: `python scripts/build_project.py kmu --compare` from the repository's root checks each against the committed one.

- [`drawings/C01/`](drawings/C01/): the construction issue's drawing sets as PDFs, full size: the Rheinhafen Quarter's six (`RHQ-A-…` to `RHQ-S-…`) and the gas plant's two (`MBR-PL-…`, `MBR-ISO-…`). They're teaching drawings of fictional projects, not for construction.
- [`MANIFEST.json`](MANIFEST.json): every file here with its size and SHA-256, and the book build they belong to (`book_build`, as printed on the PDFs' title pages). Check a download against it; when the book is updated, this repository and its manifest are updated together.
- [`ci/tools.yml`](ci/tools.yml): the continuous-integration workflow of Chapter 90. It's kept out of `.github/` here so it doesn't run in this repository; in yours, it goes in `.github/workflows/`.

The render scenes and the USD stage of Chapters 109 to 112 (`*-renders.blend`, `RHQ-C01.usdc`) are ordinary files here: a plain clone or a download of the repository's zip has them, with no Git LFS.

This is a copy of the book's working files, updated with each release of the book. The book's text and its build tooling are kept separately.

## How the files are made

Every checkpoint is rebuilt by script from an empty project and checked against the book's chapters before release. Please report a problem with a file in this repository's [issues](../../issues).

## Licence

The example files are licensed under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License](https://creativecommons.org/licenses/by-nc-sa/4.0/) (CC BY-NC-SA 4.0), the same as the book's text. See [`LICENSE.md`](LICENSE.md). The code (`.py`, `.ps1` and other scripts) is licensed under the GNU General Public License, version 3 or later: see [`LICENSE-CODE`](LICENSE-CODE).
