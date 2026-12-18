"""A BCF topic from a plan: the west offices without air or light, with the plan as its snapshot (Chapter 69).

Counts the air terminals and light fittings in each west office, draws Level 1's ventilation and
lighting over the architecture as the topic's snapshot, and writes one topic, with a viewpoint on
the three offices.

    python plan_topic.py      # from project/harbour/bcf

Licence: GPL-3.0-or-later.
"""
import pathlib
import subprocess
import sys

import numpy as np
import shapely
import shapely.geometry
import shapely.ops

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.element as U
import ifcopenshell.util.placement as P
from bcf.v2.bcfxml import BcfXml
from bcf.v2.visinfo import VisualizationInfoHandler

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
AUTHOR = "coordination@kmu-architekten.example"
WEST = 17.0                                    # metres: west of this, the services models have nothing

architecture = ifcopenshell.open(PROJECT / "harbour" / "ARC-28-sustainability.ifc")
mechanical = ifcopenshell.open(PROJECT / "harbour-mec" / "MEC-03-handover.ifc")
electrical = ifcopenshell.open(PROJECT / "harbour-ele" / "ELE-02-circuits.ifc")
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)

offices = [s for s in architecture.by_type("IfcSpace") if s.LongName == "Office west"]
lines, centres = [], []
for office in sorted(offices, key=lambda s: s.Name):
    geometry = ifcopenshell.geom.create_shape(settings, office).geometry
    verts = np.array(geometry.verts).reshape(-1, 3)
    footprint = shapely.ops.unary_union([shapely.geometry.Polygon(verts[f][:, :2])
                                         for f in np.array(geometry.faces).reshape(-1, 3)]).buffer(0)
    lo, hi = verts.min(axis=0), verts.max(axis=0)
    centres.append((lo + hi) / 2)

    def inside(element, west_only=False):
        x, y, z = P.get_local_placement(element.ObjectPlacement)[:3, 3]
        return (footprint.contains(shapely.geometry.Point(x, y)) and (x <= WEST or not west_only)
                and lo[2] - 0.5 <= z <= hi[2] + 0.5)

    air = [t for t in mechanical.by_type("IfcAirTerminal") if inside(t)]
    light = [f for f in electrical.by_type("IfcLightFixture") if inside(f)]
    west = [e for e in air + light if inside(e, west_only=True)]
    lines.append(f"{office.Name}: {len(air)} air terminals, {len(light)} light fittings; {len(west)} of them west of x {WEST:g}")

snapshot = HERE / "west-office-level-1.png"
subprocess.run([sys.executable, str(PROJECT / "tools" / "scripts" / "plan_figure.py"), str(snapshot), "Level 1",
                "--underlay", str(PROJECT / "harbour" / "ARC-28-sustainability.ifc"),
                f"{PROJECT / 'harbour-mec' / 'MEC-03-handover.ifc'}:IfcDuctSegment+IfcAirTerminal:#257de0:Ventilation",
                f"{PROJECT / 'harbour-ele' / 'ELE-02-circuits.ifc'}:IfcLightFixture:#e3a21a:Lights"],
               check=True, capture_output=True)

bcf = BcfXml.create_new("Rheinhafen Quarter, services coverage")
topic = bcf.add_topic(
    title="West offices: no air terminals or light fittings west of x 17",
    description="\n".join(lines) + "\nBoth layouts start at x 18; the offices run from x 0.2. "
                "Please extend the supply branches and the lighting to the whole of each west office.",
    author=AUTHOR, topic_type="Issue", topic_status="Open")
viewpoint = VisualizationInfoHandler.create_from_point_and_guids(np.mean(centres, axis=0), *(o.GlobalId for o in offices))
viewpoint.snapshot = snapshot.read_bytes()
topic.add_visinfo_handler(viewpoint, snapshot_filename="snapshot.png")
bcf.save(HERE / "RHQ-west-offices.bcf")
print(topic.topic.title)
print("\n".join(lines))
