"""The bridge's lifecycle: every request gets an answer, a stopped bridge runs nothing, and an
expired request never runs. No Blender: the bridge is plain Python, and process() is called here
the way Blender's timer calls it."""
import json
import os
import socket
import tempfile
import threading
import time

os.environ.setdefault("CCW_BRIDGE_FILE", os.path.join(tempfile.mkdtemp(), "bridge.json"))
from corner_curtain_wall import bridge as B   # noqa: E402


def ask(port, token, command, deadline=None, rid=None):
    with socket.create_connection(("127.0.0.1", port), timeout=10) as s, \
            s.makefile("rw", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps({"token": token, "command": command, "id": rid, "deadline": deadline}) + "\n")
        stream.flush()
        return json.loads(stream.readline())


def in_background(fn, *args, **kwargs):
    result = {}
    thread = threading.Thread(target=lambda: result.setdefault("reply", fn(*args, **kwargs)), daemon=True)
    thread.start()
    return thread, result


def test_shutdown_answers_queued_read_and_edit_and_runs_neither():
    calls = []
    b = B.Bridge(read={"count": lambda: calls.append("read") or 1}, edit={"move": lambda: calls.append("edit")},
                 allow_edits=True)
    t1, r1 = in_background(ask, b.port, b.token, "count", rid=1)
    t2, r2 = in_background(ask, b.port, b.token, "move", rid=2)
    for _ in range(100):
        if b.requests.qsize() == 2:
            break
        time.sleep(0.02)
    started = time.monotonic()
    b.stop()                                    # the extension is turned off before the next tick
    t1.join(5), t2.join(5)
    assert time.monotonic() - started < 5
    assert r1["reply"] == {"ok": False, "id": 1, "applied": False, "error": "shutdown"}
    assert r2["reply"] == {"ok": False, "id": 2, "applied": False, "error": "shutdown"}
    assert b.process() == 0 and calls == []     # a timer tick after stop() runs nothing


def test_expired_request_never_runs():
    calls = []
    b = B.Bridge(read={}, edit={"move": lambda: calls.append("edit")}, allow_edits=True)
    thread, result = in_background(ask, b.port, b.token, "move", deadline=0.2, rid=7)
    thread.join(5)
    assert result["reply"]["error"].startswith("expired") and result["reply"]["applied"] is False
    b.process()                                 # the late tick finds it expired
    assert calls == []
    b.stop()


def test_a_processed_edit_says_it_was_applied():
    b = B.Bridge(read={}, edit={"move": lambda: "moved"}, allow_edits=True)
    thread, result = in_background(ask, b.port, b.token, "move", rid=3)
    for _ in range(100):
        if b.process():
            break
        time.sleep(0.02)
    thread.join(5)
    assert result["reply"] == {"ok": True, "id": 3, "applied": True, "result": "moved"}
    b.stop()
