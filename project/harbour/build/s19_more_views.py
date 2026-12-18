"""ARC, step 19: views at other scales (BRIEF.md § 9).

Two interior elevations of the market hall at 1:50, from inside, looking at its north and south
walls; two details at 1:20, sections through the balcony edge on Level 4 and the curtain wall's
base, kept off the other drawings (GlobalReferencing false); and the site plan at 1:500, looking
down on the whole plot from above the roofs. Chapter 59 sets them up.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "build"))
import drawings  # noqa: E402

CHECKPOINT = "ARC-19-more-views"

INTERIOR = {"Scale": "1/50", "HumanScale": "1:50", "CurrentShadingStyle": "Technical"}
DETAIL = {"Scale": "1/20", "HumanScale": "1:20", "CurrentShadingStyle": "Technical", "GlobalReferencing": False}
SITE = {"Scale": "1/500", "HumanScale": "1:500", "CurrentShadingStyle": "Technical", "Exclude": "IfcSpace"}


def build(model):
    cameras = [
        # Inside the market hall (x 57-89, y 0-14), looking at the far wall.
        drawings.add_drawing(model, "MARKET HALL NORTH WALL", "ELEVATION_VIEW",
                             drawings._looking((73.0, 1.0, 5.0), (0, 1, 0)), 34.0, 12.0, 13.5, INTERIOR),
        drawings.add_drawing(model, "MARKET HALL SOUTH WALL", "ELEVATION_VIEW",
                             drawings._looking((73.0, 13.0, 5.0), (0, -1, 0)), 34.0, 12.0, 13.5, INTERIOR),
        drawings.add_drawing(model, "DETAIL 1 BALCONY EDGE", "SECTION_VIEW",
                             drawings.section_matrix((20.0, -0.4, 14.7), "EAST"), 3.6, 2.0, 0.3, DETAIL),
        drawings.add_drawing(model, "DETAIL 2 CURTAIN WALL BASE", "SECTION_VIEW",
                             drawings.section_matrix((12.0, 0.0, 0.2), "EAST"), 3.0, 2.0, 0.3, DETAIL),
        drawings.add_drawing(model, "SITE PLAN", "PLAN_VIEW", drawings.camera_matrix((47.5, 20.0, 30.0), (1, 0, 0), (0, 1, 0)),
                             110.0, 58.0, 40.0, SITE),
    ]
    for camera in cameras:
        drawings.sync_references(model, camera)
    return model
