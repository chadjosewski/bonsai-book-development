"""An MCP server that gives the corner curtain wall tool, and a few read-only queries, to AI agents.

It speaks MCP over stdio (one JSON-RPC message per line) and passes each tool call to the bridge
inside Blender (bridge.py), which does the work on Bonsai's open model. It needs only the Python
standard library, so it runs with any Python 3.10 or newer, outside Blender.

    python mcp_server.py            # started by the MCP client, not by hand

Licence: GPL-3.0-or-later.
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sys
import tempfile

NAME, VERSION = "corner-curtain-wall", "1.1.2"
PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"]
BRIDGE_FILE = pathlib.Path(os.environ.get("CCW_BRIDGE_FILE", pathlib.Path(tempfile.gettempdir()) / "corner_curtain_wall_bridge.json"))

POINT = {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}
TOOLS = [
    {"name": "model_summary", "title": "Model summary",
     "description": "The open IFC model's schema, element counts by class and its storeys with their GlobalIds.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": {"readOnlyHint": True}},
    {"name": "list_types", "title": "Curtain wall types",
     "description": "Member types usable as mullions (rectangular profile) and plate types usable as glass "
                    "(layer set), with their GlobalIds.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": {"readOnlyHint": True}},
    {"name": "find_elements", "title": "Find elements",
     "description": "Elements matching an IfcOpenShell selector query, such as 'IfcWall, location=\"Level 1\"' "
                    "or 'IfcCurtainWall'. At most `limit` are returned (default 50, at most 200).",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"},
                                                       "limit": {"type": "integer", "minimum": 1, "maximum": 200}},
                     "required": ["query"], "additionalProperties": False},
     "annotations": {"readOnlyHint": True}},
    {"name": "get_element", "title": "Get element",
     "description": "One element by GlobalId: class, name, storey, type, property sets and number of parts.",
     "inputSchema": {"type": "object", "properties": {"global_id": {"type": "string"}},
                     "required": ["global_id"], "additionalProperties": False},
     "annotations": {"readOnlyHint": True}},
    {"name": "add_corner_curtain_wall", "title": "Add corner curtain wall",
     "description": "Build a curtain wall along a glass line (plan points in metres, every corner a right angle), "
                    "glazed at its corners, in a storey, with a mullion type and a glass type, all given by "
                    "GlobalId. The result is checked against the office's IDS and removed if it fails. The user "
                    "can undo it in Bonsai. Refused unless the user started the bridge with edits allowed.",
     "inputSchema": {"type": "object", "properties": {
         "storey": {"type": "string", "description": "GlobalId of the storey"},
         "points": {"type": "array", "items": POINT, "minItems": 2, "maxItems": 50},
         "height": {"type": "number", "minimum": 0.5, "maximum": 20},
         "mullion_type": {"type": "string"}, "glass_type": {"type": "string"},
         "module": {"type": "number", "minimum": 0.3, "maximum": 6, "default": 1.35},
         "name": {"type": "string", "maxLength": 100}},
         "required": ["storey", "points", "height", "mullion_type", "glass_type"], "additionalProperties": False},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False}},
]
BY_NAME = {tool["name"]: tool for tool in TOOLS}
TYPES = {"string": str, "integer": int, "number": (int, float), "array": list, "object": dict, "boolean": bool}


def check(schema, value, path="arguments"):
    """A small subset of JSON Schema: enough for these tools' inputs. Returns a problem or None."""
    expected = TYPES[schema["type"]]
    if not isinstance(value, expected) or (schema["type"] in ("integer", "number") and isinstance(value, bool)):
        return f"{path} should be a {schema['type']}"
    if schema["type"] == "object":
        for key in schema.get("required", []):
            if key not in value:
                return f"{path} is missing {key!r}"
        for key, item in value.items():
            if key not in schema["properties"]:
                if schema.get("additionalProperties") is False:
                    return f"{path} has an unknown property {key!r}"
                continue
            if problem := check(schema["properties"][key], item, f"{path}.{key}"):
                return problem
    if schema["type"] == "array":
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", len(value)):
            return f"{path} has {len(value)} items"
        for i, item in enumerate(value):
            if problem := check(schema["items"], item, f"{path}[{i}]"):
                return problem
    if schema["type"] in ("integer", "number"):
        if value < schema.get("minimum", value) or value > schema.get("maximum", value):
            return f"{path} is out of range"
    if schema["type"] == "string" and len(value) > schema.get("maxLength", len(value)):
        return f"{path} is too long"
    return None


def call_bridge(command, args, timeout=60):
    try:
        info = json.loads(BRIDGE_FILE.read_text())
    except (OSError, ValueError):
        raise ConnectionError("Bonsai's agent bridge isn't running: ask the user to start it in the "
                              "Curtain Wall tab of Blender's sidebar")
    with socket.create_connection(("127.0.0.1", info["port"]), timeout=timeout) as connection:
        with connection.makefile("rw", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps({"token": info["token"], "command": command, "args": args}) + "\n")
            stream.flush()
            reply = json.loads(stream.readline())
    if not reply.get("ok"):
        raise RuntimeError(reply.get("error", "the bridge refused"))
    return reply["result"]


def result(message_id, value):
    return {"jsonrpc": "2.0", "id": message_id, "result": value}


def error(message_id, code, text):
    return {"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": text}}


def respond(message):
    """The reply to one JSON-RPC message, or None for a notification."""
    method, message_id, params = message.get("method"), message.get("id"), message.get("params") or {}
    if message_id is None:
        return None                                              # notifications need no reply
    if method == "initialize":
        asked = params.get("protocolVersion")
        return result(message_id, {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": NAME, "version": VERSION},
            "instructions": "Tools for the IFC model open in Bonsai. Read before you edit: find the storey and "
                            "the types first. Edits need the user's permission in Blender, are checked "
                            "against the office's IDS, and can be undone by the user."})
    if method == "ping":
        return result(message_id, {})
    if method == "tools/list":
        return result(message_id, {"tools": TOOLS})
    if method == "tools/call":
        tool, args = BY_NAME.get(params.get("name")), params.get("arguments") or {}
        if tool is None:
            return error(message_id, -32602, f"unknown tool {params.get('name')!r}")
        if problem := check(tool["inputSchema"], args):
            return result(message_id, {"content": [{"type": "text", "text": problem}], "isError": True})
        try:
            value = call_bridge(tool["name"], args)
        except Exception as failure:                             # reported to the agent, which can try again
            return result(message_id, {"content": [{"type": "text", "text": str(failure)}], "isError": True})
        return result(message_id, {"content": [{"type": "text", "text": json.dumps(value)}],
                                   "structuredContent": value, "isError": False})
    return error(message_id, -32601, f"no method {method!r}")


def main(stdin=sys.stdin, stdout=sys.stdout):
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            reply = error(None, -32700, "parse error")
        else:
            reply = respond(message)
        if reply is not None:
            stdout.write(json.dumps(reply) + "\n")
            stdout.flush()


if __name__ == "__main__":
    main()
