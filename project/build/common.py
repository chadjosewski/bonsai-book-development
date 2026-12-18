"""Shared helpers for the reference-project build scripts.

Each step module defines:

    CHECKPOINT = "14-walls"         # file name of the checkpoint it produces
    def build(model): ...           # change the model (the previous checkpoint) in place;
                                    # the first step returns a new model instead

Steps use the IfcOpenShell API, the same calls Bonsai's interface makes, so the
result matches what a reader gets by following the chapter. They reproduce the
chapter's result, not its clicks.

Licence: GPL-3.0-or-later.
"""
import contextlib
import pathlib
import uuid

import ifcopenshell
import ifcopenshell.guid

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIBRARIES = pathlib.Path(__file__).resolve().parent / "libraries"

_NAMESPACE = uuid.UUID("8c1d6a43-6a1b-4c7e-9d0e-2b6f5c1a7e10")


_LIBRARY_GUIDS = None


def library_guids():
    """GlobalIds of everything in the libraries the build appends from."""
    global _LIBRARY_GUIDS
    if _LIBRARY_GUIDS is None:
        _LIBRARY_GUIDS = {e.GlobalId for path in sorted(LIBRARIES.glob("*.ifc"))
                          for e in ifcopenshell.open(str(path)).by_type("IfcRoot")}
    return _LIBRARY_GUIDS


def _seed_name(step):
    """The step name GlobalIds are seeded from. On 2026-12-09 the chapters from 3 on moved
    up two (Bonsai Viewer and Bonsai Web became Chapters 3 and 4), and the checkpoints with
    them: 31-drawings was 29-drawings. Seeding from the name before that move keeps every
    GlobalId, and so the sheet layouts, BCF viewpoints and readers' files, unchanged."""
    number, sep, rest = step.partition("-")
    if sep and number.isdigit() and 5 <= int(number) <= 101:
        return f"{int(number) - 2:02d}-{rest}"
    return step


def stable_guids(model, step, known):
    """Give every rooted entity created in this step a GlobalId derived from the
    step, its class, its name and its order, so rebuilding gives the same file
    and Git diffs stay small. `known` is the set of entity ids before the step.
    Entities appended from a library keep the library's GlobalId, as Bonsai's
    Append does: that is how Bonsai recognises an asset as already appended."""
    counts = {}
    keep = library_guids()
    for entity in model.by_type("IfcRoot"):
        if entity.id() in known or entity.GlobalId in keep:
            continue
        key = (entity.is_a(), getattr(entity, "Name", None) or "")
        counts[key] = counts.get(key, 0) + 1
        seed = f"{_seed_name(step)}/{key[0]}/{key[1]}/{counts[key]}"
        entity.GlobalId = ifcopenshell.guid.compress(uuid.uuid5(_NAMESPACE, seed).hex)


def by_name(model, ifc_class, name):
    found = [e for e in model.by_type(ifc_class) if e.Name == name]
    if len(found) != 1:
        raise LookupError(f"{len(found)} {ifc_class} named {name!r}")
    return found[0]


def body_context(model):
    return next(c for c in model.by_type("IfcGeometricRepresentationSubContext")
                if c.ContextIdentifier == "Body" and c.TargetView == "MODEL_VIEW")


def axis_context(model):
    return next(c for c in model.by_type("IfcGeometricRepresentationSubContext")
                if c.ContextIdentifier == "Axis" and c.ContextType == "Model")


def box_representation(model, size, centre=(0.0, 0.0, 0.0), with_box=True):
    """A box as Bonsai stores a shape modelled in Blender: a tessellated body plus a bounding box.
    Returns (body, box) shape representations (box is None without with_box); size and centre in
    metres, in the product's frame."""
    import itertools

    import ifcopenshell.util.representation

    sx, sy, sz = (s / 2 for s in size)
    cx, cy, cz = centre
    points = [(cx + x, cy + y, cz + z) for x, y, z in itertools.product((-sx, sx), (-sy, sy), (-sz, sz))]
    faces = [(1, 2, 4, 3), (5, 7, 8, 6), (1, 5, 6, 2), (3, 4, 8, 7), (1, 3, 7, 5), (2, 6, 8, 4)]
    face_set = model.createIfcPolygonalFaceSet(
        model.createIfcCartesianPointList3D(points), None,
        [model.createIfcIndexedPolygonalFace(f) for f in faces], None)
    body_ctx = ifcopenshell.util.representation.get_context(model, "Model", "Body", "MODEL_VIEW")
    box_ctx = ifcopenshell.util.representation.get_context(model, "Model", "Box", "MODEL_VIEW")
    body = model.createIfcShapeRepresentation(body_ctx, "Body", "Tessellation", [face_set])
    if not with_box:
        return body, None
    bound = model.createIfcBoundingBox(model.createIfcCartesianPoint((cx - sx, cy - sy, cz - sz)), size[0], size[1], size[2])
    return body, model.createIfcShapeRepresentation(box_ctx, "Box", "BoundingBox", [bound])


def place_relative(model, product, host, world_matrix):
    """Place `product` relative to `host`'s placement (as Bonsai does for openings), from a world matrix."""
    import numpy as np

    import ifcopenshell.util.placement

    local = np.linalg.inv(ifcopenshell.util.placement.get_local_placement(host.ObjectPlacement)) @ np.array(world_matrix, float)
    axis = model.createIfcAxis2Placement3D(
        model.createIfcCartesianPoint([float(v) for v in local[:3, 3]]),
        model.createIfcDirection([float(v) for v in local[:3, 2]]),
        model.createIfcDirection([float(v) for v in local[:3, 0]]))
    product.ObjectPlacement = model.createIfcLocalPlacement(host.ObjectPlacement, axis)


@contextlib.contextmanager
def as_owner(model, stamp):
    """Write as the project's owner, as Bonsai does once a person and organisation are set
    (Chapter 39): entities created inside the block get an owner history, timestamped `stamp`
    so rebuilds are identical."""
    import ifcopenshell.api.owner.settings as settings

    user = model.by_type("IfcPersonAndOrganization")[0]
    application = next(a for a in model.by_type("IfcApplication") if a.ApplicationFullName == "Bonsai")
    before = {h.id() for h in model.by_type("IfcOwnerHistory")}
    get_user, get_application = settings.get_user, settings.get_application
    settings.get_user = lambda f: user
    settings.get_application = lambda f: application
    try:
        yield
    finally:
        settings.get_user, settings.get_application = get_user, get_application
        for history in model.by_type("IfcOwnerHistory"):
            if history.id() not in before:
                history.CreationDate = stamp
                if history.LastModifiedDate is not None:
                    history.LastModifiedDate = stamp
