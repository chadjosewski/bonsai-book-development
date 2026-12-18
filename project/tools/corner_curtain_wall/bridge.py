"""The bridge: lets a program outside Blender ask Bonsai for things, one request at a time.

A thread listens on 127.0.0.1 for one JSON request per line. Requests are queued and handled on
Blender's main thread by a timer, because Blender's data may only be touched from there. Each
request must carry the token written to the bridge file when the bridge started; nothing else on
the machine can drive Blender without it. Edits are refused unless the bridge was started with
them turned on.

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
                    else:
                        done = threading.Event()
                        item = {"command": request.get("command"), "args": request.get("args") or {}, "done": done}
                        self.requests.put(item)
                        done.wait()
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
        while handled < limit:
            try:
                item = self.requests.get_nowait()
            except queue.Empty:
                break
            try:
                item["reply"] = {"ok": True, "result": self.handle(item["command"], item["args"])}
            except Exception as error:                     # the client gets the message, Blender carries on
                item["reply"] = {"ok": False, "error": f"{type(error).__name__}: {error}"}
            item["done"].set()
            handled += 1
        return handled

    def stop(self):
        self.running = False
        self.server.close()
        if BRIDGE_FILE.exists():
            BRIDGE_FILE.unlink()
