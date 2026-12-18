"""What the bridge lets a client do: a few read-only queries, and one edit.

Every command takes plain JSON values and returns plain JSON values, so an MCP server, a test or
any other program can call it without knowing anything about Blender.

Licence: GPL-3.0-or-later.
"""
import collections
import json

import bpy
import bonsai.tool as tool
import ifcopenshell.util.element as U
import ifcopenshell.util.selector

from . import operators, prop

LIMIT = 200


def _model():
    model = tool.Ifc.get()
    if model is None:
        raise RuntimeError("no IFC project is open in Bonsai")
    return model


def _brief(element):
    container = U.get_container(element)
    if container is None and U.get_aggregate(element) is not None:
        container = U.get_container(U.get_aggregate(element))
    return {"global_id": element.GlobalId, "class": element.is_a(), "name": element.Name,
            "storey": container.Name if container else None}


def model_summary():
    model = _model()
    counts = collections.Counter(e.is_a() for e in model.by_type("IfcElement"))
    return {"schema": model.schema, "elements": sum(counts.values()),
            "most_common": dict(counts.most_common(10)),
            "storeys": [{"name": s.Name, "elevation": s.Elevation, "global_id": s.GlobalId}
                        for s in sorted(model.by_type("IfcBuildingStorey"), key=lambda s: s.Elevation or 0)]}


def list_types():
    model = _model()
    def entries(items):
        return [{"name": name, "global_id": model.by_id(int(step)).GlobalId, "description": text}
                for step, name, text in items]
    return {"mullion_types": entries(prop._types("IfcMemberType", "IfcMaterialProfileSet", prop._rectangle)),
            "glass_types": entries(prop._types("IfcPlateType", "IfcMaterialLayerSet"))}


def find_elements(query, limit=50):
    elements = ifcopenshell.util.selector.filter_elements(_model(), query)
    limit = max(1, min(int(limit), LIMIT))
    found = sorted(elements, key=lambda e: e.id())
    return {"count": len(found), "elements": [_brief(e) for e in found[:limit]], "truncated": len(found) > limit}


def get_element(global_id):
    model = _model()
    element = model.by_guid(global_id)
    element_type = U.get_type(element)
    return {**_brief(element), "type": element_type.Name if element_type else None,
            "property_sets": {name: {k: v for k, v in values.items() if k != "id"}
                              for name, values in U.get_psets(element).items()},
            "parts": len(U.get_decomposition(element)) if element.IsDecomposedBy else 0}


def add_corner_curtain_wall(storey, points, height, mullion_type, glass_type, module=1.35, name="Curtain wall"):
    arguments = json.dumps({"storey": storey, "points": points, "height": height, "mullion_type": mullion_type,
                            "glass_type": glass_type, "module": module, "name": name})
    operators.last_result.clear()
    try:
        bpy.ops.corner_curtain_wall.add_points(arguments=arguments)
    except RuntimeError as error:                 # the operator reported an error
        if not operators.last_result:
            raise
    result = dict(operators.last_result)
    if not result.get("ok"):
        raise RuntimeError(result.get("error", "the curtain wall wasn't made") +
                           (f": {result['failures']}" if result.get("failures") else ""))
    return result


READ = {"model_summary": model_summary, "list_types": list_types, "find_elements": find_elements,
        "get_element": get_element}
EDIT = {"add_corner_curtain_wall": add_corner_curtain_wall}

