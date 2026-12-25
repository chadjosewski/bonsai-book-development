"""The MCP server and the bridge, end to end, without Blender (Chapter 88).

The bridge runs here with stand-in commands; the MCP server runs as its own process, as an MCP
client would start it, and the test talks to it over stdio like a client.
"""
import json
import os
import pathlib
import subprocess
import sys
import threading
import time

import pytest

from corner_curtain_wall import bridge as bridge_module

SERVER = pathlib.Path(__file__).resolve().parents[1] / "mcp_server.py"
made = []

READ = {"model_summary": lambda: {"schema": "IFC4", "elements": 3},
        "find_elements": lambda query, limit=50: {"count": 1, "elements": [{"name": query}]}}
EDIT = {"add_corner_curtain_wall": lambda **args: made.append(args) or {"ok": True, "parts": 40}}


@pytest.fixture
def session(tmp_path, monkeypatch):
    def start(allow_edits):
        bridge_file = tmp_path / "bridge.json"
        monkeypatch.setattr(bridge_module, "BRIDGE_FILE", bridge_file)
        bridge = bridge_module.Bridge(READ, EDIT, allow_edits=allow_edits)
        running = threading.Event()
        running.set()

        def pump():                                  # stands in for Blender's timer
            while running.is_set():
                bridge.process()
                time.sleep(0.01)
        threading.Thread(target=pump, daemon=True).start()
        server = subprocess.Popen([sys.executable, str(SERVER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, env={"CCW_BRIDGE_FILE": str(bridge_file), "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                                                  "PATH": ""})
        counter = iter(range(1, 1000))

        def send(method, params=None, notify=False):
            message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
            if not notify:
                message["id"] = next(counter)
            server.stdin.write(json.dumps(message) + "\n")
            server.stdin.flush()
            return None if notify else json.loads(server.stdout.readline())

        send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "test", "version": "1"}})
        send("notifications/initialized", notify=True)
        cleanup.append(lambda: (running.clear(), server.stdin.close(), server.wait(5), bridge.stop()))
        return send, bridge_file
    cleanup = []
    yield start
    for step in cleanup:
        step()


def test_handshake_and_tools(session):
    send, _ = session(allow_edits=False)
    tools = send("tools/list")["result"]["tools"]
    assert [t["name"] for t in tools] == ["model_summary", "list_types", "find_elements", "get_element",
                                         "add_corner_curtain_wall"]
    assert all(t["annotations"]["readOnlyHint"] for t in tools[:4])
    assert send("ping")["result"] == {}


def test_read_only_call(session):
    send, _ = session(allow_edits=False)
    reply = send("tools/call", {"name": "find_elements", "arguments": {"query": "IfcCurtainWall"}})["result"]
    assert reply["isError"] is False
    assert reply["structuredContent"]["elements"] == [{"name": "IfcCurtainWall"}]


EDIT_ARGS = {"storey": "S", "points": [[0, 0], [12, 0]], "height": 3.4, "mullion_type": "M", "glass_type": "G"}


def test_edits_refused_unless_allowed(session):
    send, _ = session(allow_edits=False)
    reply = send("tools/call", {"name": "add_corner_curtain_wall", "arguments": EDIT_ARGS})["result"]
    assert reply["isError"] and "edits are turned off" in reply["content"][0]["text"]
    assert made == []


def test_edits_when_allowed(session):
    send, _ = session(allow_edits=True)
    reply = send("tools/call", {"name": "add_corner_curtain_wall", "arguments": EDIT_ARGS})["result"]
    assert reply["isError"] is False and reply["structuredContent"]["parts"] == 40
    assert made[-1]["points"] == [[0, 0], [12, 0]]


@pytest.mark.parametrize("arguments, problem", [
    ({**EDIT_ARGS, "points": [[0, 0]]}, "has 1 items"),
    ({**EDIT_ARGS, "height": 300}, "out of range"),
    ({**EDIT_ARGS, "colour": "red"}, "unknown property"),
    ({k: v for k, v in EDIT_ARGS.items() if k != "storey"}, "missing 'storey'"),
])
def test_bad_arguments_never_reach_blender(session, arguments, problem):
    send, _ = session(allow_edits=True)
    before = len(made)
    reply = send("tools/call", {"name": "add_corner_curtain_wall", "arguments": arguments})["result"]
    assert reply["isError"] and problem in reply["content"][0]["text"]
    assert len(made) == before


def test_wrong_token(session):
    send, bridge_file = session(allow_edits=True)
    info = json.loads(bridge_file.read_text())
    bridge_file.write_text(json.dumps({**info, "token": "guess"}))
    reply = send("tools/call", {"name": "model_summary", "arguments": {}})["result"]
    assert reply["isError"] and "wrong token" in reply["content"][0]["text"]


def test_unknown_method(session):
    send, _ = session(allow_edits=False)
    assert send("resources/list")["error"]["code"] == -32601
