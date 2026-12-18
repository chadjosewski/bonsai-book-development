"""E-40: test IfcPatch's SplitByBuildingStorey with the fix in E-40.diff, on any platform.

    python check_e40.py ARC-02-basement.ifc <empty output folder> [--unfixed]
    blender -b --python check_e40.py -- ARC-02-basement.ifc <empty output folder> [--unfixed]

In Blender it enables Bonsai first, to use the IfcOpenShell and IfcPatch that Bonsai ships.

Applies the diff to a copy of the installed recipe in memory (or, with --unfixed, runs the recipe as
installed), splits the model, and checks what E-40 is about: it runs, it leaves no temporary IFC
file behind, and it writes one file per storey with that storey's directly contained elements.
It also reports, without failing, what the recipe drops: parts of aggregates, openings, and the
relationships left pointing at nothing (E-41, a separate issue).

Licence: GPL-3.0-or-later. This file was written with the assistance of an AI coding tool.
"""
import glob
import os
import pathlib
import sys
import tempfile
import types

if "--" in sys.argv:                                   # run by Blender: use Bonsai's IfcOpenShell
    import addon_utils
    for module in addon_utils.modules():
        if module.__name__.endswith("bonsai"):
            addon_utils.enable(module.__name__, default_set=True)
    sys.argv = [sys.argv[0]] + sys.argv[sys.argv.index("--") + 1:]

import ifcopenshell  # noqa: E402
import ifcopenshell.util.element as element  # noqa: E402
import ifcpatch  # noqa: E402
import ifcpatch.recipes.SplitByBuildingStorey as recipe  # noqa: E402

model_path, out = sys.argv[1], pathlib.Path(sys.argv[2])
unfixed = "--unfixed" in sys.argv
out.mkdir(parents=True, exist_ok=True)
assert not any(out.iterdir()), "the output folder must be empty"


def patched_module():
    """The installed recipe with E-40.diff applied, as a module, without touching the installation."""
    source = pathlib.Path(recipe.__file__).read_text(encoding="utf-8").splitlines(keepends=True)
    diff = pathlib.Path(__file__).with_name("E-40.diff").read_text(encoding="utf-8").splitlines(keepends=True)
    result, at, i = [], 0, 0
    while i < len(diff):
        line = diff[i]
        if line.startswith("@@"):
            start = int(line.split()[1].split(",")[0][1:]) - 1
            result.extend(source[at:start])
            at = start
            i += 1
            while i < len(diff) and not diff[i].startswith("@@"):
                d = diff[i]
                if d.startswith(" "):
                    assert source[at].rstrip("\r\n") == d[1:].rstrip("\r\n"), f"context differs at {at + 1}"
                    result.append(source[at])
                    at += 1
                elif d.startswith("-"):
                    assert source[at].rstrip("\r\n") == d[1:].rstrip("\r\n"), f"removed line differs at {at + 1}"
                    at += 1
                elif d.startswith("+"):
                    result.append(d[1:])
                i += 1
        else:
            i += 1
    result.extend(source[at:])
    module = types.ModuleType("SplitByBuildingStorey_fixed")
    exec(compile("".join(result), "SplitByBuildingStorey (E-40 fixed)", "exec"), module.__dict__)
    return module


model = ifcopenshell.open(model_path)
before = set(glob.glob(os.path.join(tempfile.gettempdir(), "*.ifc")))
Patcher = recipe.Patcher if unfixed else patched_module().Patcher
problems = []
try:
    Patcher(model, ifcpatch.logging.getLogger("E-40"), str(out)).patch()
except Exception as error:   # the unfixed recipe on Windows
    problems.append(f"raised {type(error).__name__}: {error}")
left = set(glob.glob(os.path.join(tempfile.gettempdir(), "*.ifc"))) - before
if left:
    problems.append(f"left {len(left)} temporary file(s) behind")
    for path in left:
        os.unlink(path)              # tidy up after the unfixed recipe
storeys = model.by_type("IfcBuildingStorey")
written = sorted(out.glob("*.ifc"))
dropped = {"aggregate parts": 0, "openings": 0, "dangling relationships": 0}
if not problems:
    if len(written) != len(storeys):
        problems.append(f"{len(written)} files for {len(storeys)} storeys")
    for i, storey in enumerate(storeys):
        part = ifcopenshell.open(out / f"{i}-{storey.Name}.ifc")
        direct = {e.GlobalId for rel in storey.ContainsElements for e in rel.RelatedElements if e.is_a("IfcElement")}
        got = {e.GlobalId for e in part.by_type("IfcElement")}
        if got != direct:
            problems.append(f"{storey.Name}: {len(got)} elements, {len(direct)} contained")
        for e in model.by_type("IfcElement"):
            if e.GlobalId in got or (element.get_container(e) or storey).GlobalId != storey.GlobalId:
                continue
            if e.is_a("IfcOpeningElement"):
                dropped["openings"] += 1
            elif element.get_aggregate(e):
                dropped["aggregate parts"] += 1
        for rel in part.by_type("IfcRelVoidsElement") + part.by_type("IfcRelFillsElement"):
            if None in (rel[4], rel[5]):
                dropped["dangling relationships"] += 1
        print(f"  {i}-{storey.Name}.ifc  {len(got)} elements")
print(f"{sys.platform}, IfcOpenShell {ifcopenshell.version}, {'unfixed' if unfixed else 'fixed'}: "
      + ("PASS" if not problems else "FAIL: " + "; ".join(problems)))
print("  not in the split files (E-41): " + ", ".join(f"{n} {k}" for k, n in dropped.items()))
