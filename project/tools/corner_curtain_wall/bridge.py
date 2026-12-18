"""The bridge: lets a program outside Blender ask Bonsai for things, one request at a time.

A thread listens on 127.0.0.1 for one JSON request per line. Requests are queued and handled on
Blender's main thread by a timer, because Blender's data may only be touched from there. Each
request must carry the token written to the bridge file when the bridge started; nothing else on
the machine can drive Blender without it. Edits are refused unless the bridge was started with
them turned on.

Every request gets an answer, and says whether it was carried out. A request that waits longer than
its deadline (DEADLINE seconds, or the request's own "deadline") is answered "expired" and, if it
hasn't started, never runs. Stopping the bridge answers every request still waiting "shutdown",
not carried out, and runs none of them. An edit that raised an error is answered "applied": null:
it may have changed part of the model, so check before trying again. A request that was being carried out when the bridge
stopped finishes first. So a client never waits for ever, and "applied": false means the model
wasn't changed by that request. A client that gets no answer at all (the connection dropped) can't
know: it must check the model, not send the edit again.

Licence: GPL-3.0-or-later.
"""
import json
import os
import pathlib
import queue
import secrets
import socket
import tempfile
import threading
import time

DEADLINE = 30.0       # seconds a request may wait before it's answered "expired"
BRIDGE_FILE = pathlib.Path(os.environ.get("CCW_BRIDGE_FILE", pathlib.Path(tempfile.gettempdir()) / "corner_curtain_wall_bridge.json"))


class Bridge:
    def __init__(self, read, edit, allow_edits=False, port=0):
        self.read, self.edit = read, edit       # {name: function(**args) -> JSON value}, run on the main thread
        self.allow_edits = allow_edits
        self.token = secrets.token_urlsafe(24)
        self.requests = queue.Queue()
        self.server = socket.create_server(("127.0.0.1", port))
        self.port = self.server.getsockname()[1]
        self.running = True
        self.lock = threading.Lock()            # taken while a request is being carried out, and by stop()
        if BRIDGE_FILE.exists():
            BRIDGE_FILE.unlink()
        descriptor = os.open(BRIDGE_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # only this user can read it
        with os.fdopen(descriptor, "w") as file:
            file.write(json.dumps({"port": self.port, "token": self.token}))
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        while self.running:
            try:
                connection, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(connection,), daemon=True).start()

    def _serve(self, connection):
        with connection, connection.makefile("rw", encoding="utf-8", newline="\n") as stream:
            for line in stream:
                try:
                    request = json.loads(line)
                except json.JSONDecodeError:
                    reply = {"ok": False, "error": "not JSON"}
                else:
                    if not secrets.compare_digest(str(request.get("token", "")), self.token):
                        reply = {"ok": False, "error": "wrong token"}
                    elif not self.running:
                        reply = {"ok": False, "id": request.get("id"), "applied": False, "error": "shutdown"}
                    else:
                        done = threading.Event()
                        deadline = float(request.get("deadline") or DEADLINE)
                        item = {"id": request.get("id"), "command": request.get("command"),
                                "args": request.get("args") or {}, "done": done, "expires": time.monotonic() + deadline,
                                "state": "queued"}
                        self.requests.put(item)
                        if not done.wait(deadline):
                            with self.lock:              # either it starts, or it's expired: not both
                                if item["state"] == "queued":
                                    item["state"] = "expired"
                                    item["reply"] = {"ok": False, "id": item["id"], "applied": False,
                                                     "error": f"expired after {deadline:g} s, not started"}
                                    done.set()
                            done.wait()                  # if it had started, wait for it to finish
                        reply = item["reply"]
                stream.write(json.dumps(reply) + "\n")
                stream.flush()

    def handle(self, command, args):
        if command in self.read:
            return self.read[command](**args)
        if command in self.edit:
            if not self.allow_edits:
                raise PermissionError("edits are turned off in the bridge; ask the user to allow them")
            return self.edit[command](**args)
        raise LookupError(f"no command {command!r}")

    def process(self, limit=20):
        """Handle waiting requests; call from Blender's main thread. Returns the number handled."""
        handled = 0
        while handled < limit and self.running:
            try:
                item = self.requests.get_nowait()
            except queue.Empty:
                break
            with self.lock:
                if item["state"] != "queued":            # expired while it waited: never run it
                    item["done"].set()
                    continue
                if time.monotonic() > item["expires"]:
                    item["state"] = "expired"
                    item["reply"] = {"ok": False, "id": item["id"], "applied": False, "error": "expired, not started"}
                    item["done"].set()
                    continue
                item["state"] = "running"
                is_edit = item["command"] in self.edit
                try:
                    result = self.handle(item["command"], item["args"])
                    item["reply"] = {"ok": True, "id": item["id"], "applied": is_edit, "result": result}
                except Exception as error:                 # the client gets the message, Blender carries on
                    item["reply"] = {"ok": False, "id": item["id"], "applied": None if is_edit else False,
                                     "error": f"{type(error).__name__}: {error}"}   # a failed edit may be half done
                item["state"] = "done"
                item["done"].set()
            handled += 1
        return handled

    def stop(self):
        """Stop listening, answer every waiting request "shutdown" without running it, and remove the
        bridge file. A request already running finishes first (the lock)."""
        with self.lock:
            self.running = False
            self.server.close()
            while True:
                try:
                    item = self.requests.get_nowait()
                except queue.Empty:
                    break
                if item["state"] == "queued":
                    item["state"] = "shutdown"
                    item["reply"] = {"ok": False, "id": item["id"], "applied": False, "error": "shutdown"}
                item["done"].set()
        if BRIDGE_FILE.exists():
            BRIDGE_FILE.unlink()
