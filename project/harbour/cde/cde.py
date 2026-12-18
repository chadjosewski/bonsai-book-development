"""A small common data environment on a shared folder, with ISO 19650's states (Chapter 99).

    python cde.py ROOT share CONTAINER FILE --by KMU
    python cde.py ROOT publish CONTAINER --by KMU
    python cde.py ROOT status
    python cde.py ROOT verify

Containers move from a party's work in progress to *shared* (status S1, revisions P01, P02 …)
only if they pass the BEP's requirements for the current stage (bep/check_register.py), and from
shared to *published* (status A1, revisions C01 …) only on the lead appointed party's say. A
superseded revision moves to *archived*. Every move is recorded in ROOT/cde.json with the file's
SHA-256, who did it and when; `verify` hashes every file in the CDE again and compares it with
the record, so a file changed or added behind the CDE's back is found.

Licence: GPL-3.0-or-later.
"""
import argparse
import csv
import datetime
import hashlib
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bep"))
import check_register  # noqa: E402

LEAD = "KMU"
STAGE = "Design"


def load(root):
    index = root / "cde.json"
    return json.loads(index.read_text()) if index.exists() else {"containers": {}, "log": []}


def save(root, data):
    (root / "cde.json").write_text(json.dumps(data, indent=1))


def register_row(container):
    with open(check_register.HERE / "RHQ-deliverables.csv", newline="", encoding="utf-8") as stream:
        return next((r for r in csv.DictReader(stream) if r["Container"] == container and r["Stage"] == STAGE), None)


def record(data, action, container, revision, status, by, digest):
    data["log"].append({"when": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                        "action": action, "container": container, "revision": revision, "status": status,
                        "by": by, "sha256": digest})


def archive(root, data, container, state):
    entry = data["containers"][container].get(state)
    if entry:
        target = root / "archived" / f"{entry['revision']}-{container}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(root / state / container, target)


def share(root, container, file, by):
    row = register_row(container)
    if row is None:
        return [f"{container} isn't in the register for the {STAGE} stage"]
    if row["Originator"] != by:
        return [f"{container} is {row['Originator']}'s to share, not {by}'s"]
    row = {**row, "File": str(pathlib.Path(file).resolve())}
    problems, results = check_register.check(row, STAGE)
    problems += [f"{name}: {failures} failed" for name, status, failures in results if status == "FAIL"]
    if problems:
        return problems
    data = load(root)
    entry = data["containers"].setdefault(container, {})
    revision = f"P{len([e for e in data['log'] if e.get('container') == container and e['action'] == 'share']) + 1:02d}"
    archive(root, data, container, "shared")
    (root / "shared").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(file, root / "shared" / container)
    digest = hashlib.sha256((root / "shared" / container).read_bytes()).hexdigest()
    entry["shared"] = {"revision": revision, "status": "S1", "sha256": digest}
    record(data, "share", container, revision, "S1", by, digest)
    save(root, data)
    return []


def publish(root, container, by):
    if by != LEAD:
        return [f"only the lead appointed party, {LEAD}, publishes"]
    data = load(root)
    shared = data["containers"].get(container, {}).get("shared")
    if not shared:
        return [f"{container} hasn't been shared"]
    revision = f"C{len([e for e in data['log'] if e.get('container') == container and e['action'] == 'publish']) + 1:02d}"
    archive(root, data, container, "published")
    (root / "published").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "shared" / container, root / "published" / container)
    data["containers"][container]["published"] = {"revision": revision, "status": "A1", "sha256": shared["sha256"],
                                                   "from": shared["revision"]}
    record(data, "publish", container, revision, "A1", by, shared["sha256"])
    save(root, data)
    return []


def verify(root):
    """Every file in shared/, published/ and archived/ must be the one the log recorded."""
    data, problems = load(root), []
    expected = {}
    for container, states in data["containers"].items():
        for state, entry in states.items():
            expected[root / state / container] = (entry["sha256"], f"{entry['revision']} {state}")
    for entry in data["log"]:   # an archived file is a superseded revision, recorded when it was made
        if entry["action"] in ("share", "publish"):
            path = root / "archived" / f"{entry['revision']}-{entry['container']}"
            expected.setdefault(path, (entry["sha256"], f"{entry['revision']} archived"))
    for state in ("shared", "published", "archived"):
        for path in sorted((root / state).glob("*")) if (root / state).is_dir() else []:
            if path not in expected:
                problems.append(f"{path.relative_to(root)}: not in the record")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != expected[path][0]:
                problems.append(f"{path.relative_to(root)}: changed since it was recorded as {expected[path][1]}")
    for path, (_, what) in expected.items():
        if path.parent.name != "archived" and not path.exists():
            problems.append(f"{path.relative_to(root)}: missing, recorded as {what}")
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=pathlib.Path)
    parser.add_argument("action", choices=["share", "publish", "status", "verify"])
    parser.add_argument("container", nargs="?")
    parser.add_argument("file", nargs="?")
    parser.add_argument("--by")
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    if args.action == "status":
        for container, states in load(args.root)["containers"].items():
            print(container, {s: f"{e['revision']} {e['status']}" for s, e in states.items()})
        return
    if args.action == "verify":
        problems = verify(args.root)
        print("changed:" if problems else "every file is as recorded", *problems, sep="\n  ")
        sys.exit(1 if problems else 0)
    problems = share(args.root, args.container, args.file, args.by) if args.action == "share" \
        else publish(args.root, args.container, args.by)
    print("refused:" if problems else "done", *problems, sep="\n  ")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
