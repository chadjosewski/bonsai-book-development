"""Chapter 90: an IDS check's failures in forms a reviewer can use: a Markdown summary for the CI
job's page, and a BCF file with one topic per specification and type, to open in Bonsai.

    python standard/ids_report.py <model.ifc> <a.ids> [<b.ids> ...] [--summary out.md] [--bcf out.bcf]

IfcTester's own BCF reporter makes one topic per failing element; 288 failures make 288 topics,
which nobody reads. Failures of one specification nearly always share a cause per type, so this
groups them: a topic per specification and element type, its viewpoint selecting every element
that failed. Exits with 1 if anything failed.

Licence: GPL-3.0-or-later.
"""
import argparse
import collections
import pathlib
import sys

import numpy as np

import ifcopenshell
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P
from ifctester import ids

parser = argparse.ArgumentParser()
parser.add_argument("model")
parser.add_argument("ids", nargs="+")
parser.add_argument("--summary")
parser.add_argument("--bcf")
args = parser.parse_args()

model = ifcopenshell.open(args.model)
groups = collections.defaultdict(list)          # (ids file, specification, type name) -> failed elements
rows = []
for path in args.ids:
    spec_file = ids.open(path)
    spec_file.validate(model)
    for spec in spec_file.specifications:
        failed = spec.failed_entities
        rows.append((pathlib.Path(path).name, spec.name, len(spec.applicable_entities), len(failed)))
        for element in failed:
            element_type = U.get_type(element)
            key = (pathlib.Path(path).name, spec.name, element_type.Name if element_type else f"untyped {element.is_a()}")
            groups[key].append(element)

lines = [f"### IDS check: `{pathlib.Path(args.model).name}`", "",
         "| IDS | Specification | Applies to | Failed |", "| --- | --- | ---: | ---: |"]
lines += [f"| {f} | {s} | {n} | {'**' + str(k) + '**' if k else '0'} |" for f, s, n, k in rows]
if groups:
    lines += ["", f"{sum(len(v) for v in groups.values())} failures in {len(groups)} groups, by type:", "",
              "| Specification | Type | Elements |", "| --- | --- | ---: |"]
    lines += [f"| {s} | {t} | {len(v)} |" for (_, s, t), v in sorted(groups.items(), key=lambda kv: -len(kv[1]))]
summary = "\n".join(lines) + "\n"
print(summary)
if args.summary:
    with open(args.summary, "a", encoding="utf-8") as f:          # append: GITHUB_STEP_SUMMARY collects steps
        f.write(summary)

if args.bcf and groups:
    from bcf.v2.bcfxml import BcfXml
    bcf = BcfXml.create_new(f"IDS check: {pathlib.Path(args.model).name}")
    for (ids_name, spec_name, type_name), elements in sorted(groups.items()):
        points = np.array([P.get_local_placement(e.ObjectPlacement)[:3, 3] for e in elements if e.ObjectPlacement])
        centre = points.mean(axis=0) if len(points) else np.zeros(3)
        topic = bcf.add_topic(f"{spec_name}: {type_name} ({len(elements)})",
                              f"{len(elements)} elements of type {type_name} fail '{spec_name}' in {ids_name}. "
                              "The viewpoint selects them all.", "IDS check")
        topic.add_viewpoint_from_point_and_guids(centre + [15.0, -15.0, 12.0], *[e.GlobalId for e in elements])
    bcf.save_project(args.bcf)
    print(f"wrote {args.bcf}: {len(groups)} topics for {sum(len(v) for v in groups.values())} failures")
sys.exit(1 if groups else 0)
