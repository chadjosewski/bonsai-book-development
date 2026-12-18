"""Run the office's issue checks on every architecture checkpoint, as a table (Chapter 57).

Each checkpoint is checked under the name it would be issued as, so the name check passes and the
table shows the model, not its working file name.

    python issue_history.py      # from project/harbour/checks

Licence: GPL-3.0-or-later.
"""
import json
import pathlib
import sys
import time

import ifcopenshell

HERE = pathlib.Path(__file__).resolve().parent
HARBOUR = HERE.parent
sys.path.insert(0, str(HARBOUR / "standard"))
import check_issue as C                                     # the checks themselves, unchanged

config = json.load(open(HARBOUR / "issue-checks.json", encoding="utf-8"))
config["_root"] = HARBOUR                                 # where its IDS paths are relative to
short = ["schema", "IDS", "marks", "types", "spatial", "georef", "areas"]
print(f"{'':30}" + "".join(f"{s:>8}" for s in short))
start = time.perf_counter()
for path in sorted(HARBOUR.glob("ARC-*.ifc")):
    model = ifcopenshell.open(path)
    cells = []
    for check in C.CHECKS[:-1]:                             # every check but the file name's
        problems = check(model, config)
        cells.append("." if not problems else str(len(problems)))
    print(f"{path.name:30}" + "".join(f"{c:>8}" for c in cells))
print(f"{time.perf_counter() - start:.0f} s")
