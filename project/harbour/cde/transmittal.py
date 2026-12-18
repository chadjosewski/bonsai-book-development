"""Chapter 99: transmittals. Issue what's published to a recipient with a record they can check, and
check a received issue against its record.

    python transmittal.py <cde folder> issue --to <recipient> <out folder>
    python transmittal.py <received folder> check

`issue` copies every published container into the out folder with a transmittal: T-0001.json for
machines and T-0001.md to read, numbered on from the CDE's earlier transmittals, each line saying
what changed since the last one sent to the same recipient. The transmittal is recorded in the
CDE's log. `check` is the recipient's side: every file listed must be there, byte for byte.

Licence: GPL-3.0-or-later.
"""
import datetime
import hashlib
import json
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cde  # noqa: E402


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def issue(root, recipient, out):
    data = cde.load(root)
    sent = [e for e in data["log"] if e["action"] == "transmit"]
    last = next((e for e in reversed(sent) if e["to"] == recipient), None)
    before = {c["container"]: c["revision"] for c in last["containers"]} if last else {}
    number = f"T-{len(sent) + 1:04d}"
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    for container, states in sorted(data["containers"].items()):
        published = states.get("published")
        if not published:
            continue
        shutil.copyfile(root / "published" / container, out / container)
        change = ("new" if container not in before else
                  "unchanged" if before[container] == published["revision"] else f"replaces {before[container]}")
        lines.append({"container": container, "revision": published["revision"], "status": published["status"],
                      "sha256": published["sha256"], "bytes": (out / container).stat().st_size, "change": change})
    when = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    record = {"transmittal": number, "to": recipient, "from": cde.LEAD, "when": when, "containers": lines}
    (out / f"{number}.json").write_text(json.dumps(record, indent=1))
    table = [f"# Transmittal {number}", "", f"From {cde.LEAD} to {recipient}, {when[:10]}.", "",
             "| Container | Revision | Status | Change | SHA-256 |", "| --- | --- | --- | --- | --- |"]
    table += [f"| {c['container']} | {c['revision']} | {c['status']} | {c['change']} | `{c['sha256'][:12]}` |"
              for c in lines]
    (out / f"{number}.md").write_text("\n".join(table) + "\n")
    data["log"].append({"when": when, "action": "transmit", "transmittal": number, "to": recipient,
                        "containers": [{"container": c["container"], "revision": c["revision"]} for c in lines]})
    cde.save(root, data)
    for c in lines:
        print(f"{number} {c['container']} {c['revision']} {c['status']} {c['change']}")
    return number


def check(folder):
    record = json.loads(max(folder.glob("T-*.json")).read_text())
    problems = []
    for c in record["containers"]:
        path = folder / c["container"]
        if not path.exists():
            problems.append(f"{c['container']}: missing")
        elif sha256(path) != c["sha256"]:
            problems.append(f"{c['container']}: not the file sent as {c['revision']}")
    n = len(record["containers"])
    print(f"{record['transmittal']}: {n} container{'s' if n != 1 else ''}, "
          + ("all as sent" if not problems else f"{len(problems)} problem(s)"))
    for problem in problems:
        print("  " + problem)
    return problems


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    if sys.argv[2] == "issue":
        issue(folder, sys.argv[sys.argv.index("--to") + 1], pathlib.Path(sys.argv[-1]))
    else:
        sys.exit(1 if check(folder) else 0)
