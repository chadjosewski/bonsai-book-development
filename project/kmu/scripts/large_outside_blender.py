"""Time the common jobs on a large model with IfcOpenShell, outside Blender (Chapter 95).

    python large_outside_blender.py kmu-tower-60.ifc kmu-tower-20.ifc out/

Opens the 60-storey tower and times: opening, finding by class, a selector query, reading every
element's container and type, and extracting one storey with IfcPatch. Splits the 20-storey tower into one file per
storey with ExtractElements, then shapes the
20-storey tower with the geometry iterator, on one core and on all of them.

Licence: GPL-3.0-or-later.
"""
import multiprocessing
import os
import pathlib
import sys
import time

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element
import ifcopenshell.util.selector
import ifcpatch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from extract_storey import extract_storey  # noqa: E402

big, small, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)


def timed(label, job):
    start = time.perf_counter()
    result = job()
    print(f"{label:<48} {time.perf_counter() - start:7.2f} s   {result}", flush=True)
    return result


model = timed("open the 60-storey tower", lambda: ifcopenshell.open(big))
timed("by_type('IfcElement')", lambda: len(model.by_type("IfcElement")))
timed("selector: walls on Level 30", lambda: len(ifcopenshell.util.selector.filter_elements(
    model, 'IfcWall, location="Level 30"')))
timed("every element's container and type", lambda: sum(
    1 for e in model.by_type("IfcElement")
    if ifcopenshell.util.element.get_container(e) and ifcopenshell.util.element.get_type(e)))
timed("write it back", lambda: model.write(str(out / "copy.ifc")) or f"{os.path.getsize(out / 'copy.ifc') / 1e6:.1f} MB")


def split():
    # One file per storey with ExtractElements, not SplitByBuildingStorey: on Windows that recipe
    # fails writing its temporary copy (E-40), and it drops aggregates' parts and openings (E-41).
    # extract_storey puts back the fills and wall joins ExtractElements leaves out (E-42).
    tower = ifcopenshell.open(small)
    for storey in tower.by_type("IfcBuildingStorey"):
        part, _ = extract_storey(tower, small, storey.Name)
        part.write(str(out / "storeys" / f"{storey.Name}.ifc"))
    files = sorted((out / "storeys").glob("*.ifc"))
    sizes = [f.stat().st_size / 1e6 for f in files]
    return f"{len(files)} files, {min(sizes):.2f} to {max(sizes):.2f} MB"


(out / "storeys").mkdir(exist_ok=True)
timed("one file per storey, the 20-storey tower", split)
timed("ExtractElements: Level 30 of 60", lambda: len(ifcpatch.execute({"input": big, "file": model,
    "recipe": "ExtractElements", "arguments": ['IfcElement, location="Level 30"']}).by_type("IfcElement")))

tower = ifcopenshell.open(small)
for cores in (1, multiprocessing.cpu_count()):
    def shapes():
        settings = ifcopenshell.geom.settings()
        iterator = ifcopenshell.geom.iterator(settings, tower, cores)
        count, triangles = 0, 0
        if iterator.initialize():
            while True:
                count += 1
                triangles += len(iterator.get().geometry.faces) // 3
                if not iterator.next():
                    break
        return f"{count} shapes, {triangles:,} triangles"
    timed(f"shape the 20-storey tower, {cores} core(s)", shapes)
