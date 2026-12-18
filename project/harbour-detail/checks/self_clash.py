"""Clash a detail model against itself, and list every pair (Chapter 108).

    python self_clash.py ../DET-01-curtain-wall.ifc

At 1:5 many contacts are by design: an anchor through its bracket and into the slab, a gasket
pressed on its mullion. Run this once, read every pair, and record the intended ones, so a later
run shows only what's new. Intersections only, with no tolerance: touching faces don't count.

Licence: GPL-3.0-or-later.
"""
import logging
import sys
import tempfile

from ifcclash.ifcclash import Clasher, ClashSettings

settings = ClashSettings()
settings.output = tempfile.mktemp(suffix=".json")
settings.logger = logging.getLogger("self_clash")
clasher = Clasher(settings)
clasher.clash_sets = [{"name": "self", "mode": "intersection", "tolerance": 0.0, "check_all": True,
                       "allow_touching": False, "a": [{"file": sys.argv[1]}]}]
clasher.clash()
pairs = sorted(tuple(sorted((c["a_name"], c["b_name"]))) for c in clasher.clash_sets[0]["clashes"].values())
print(f"{len(pairs)} pairs")
for a, b in pairs:
    print(f"  {a}  /  {b}")
