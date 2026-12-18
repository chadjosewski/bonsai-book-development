"""Build a Blender extension's zip and its repository listing without Blender (Chapter 90).

Blender's own `blender --command extension build` and `server-generate` do the same, and are what
a release is checked with; this lets CI, which has no Blender, make the package from the source.

    python build_extension.py SOURCE_DIR OUT_DIR

Writes OUT_DIR/<id>-<version>.zip and OUT_DIR/index.json listing every zip in OUT_DIR.

Licence: GPL-3.0-or-later.
"""
import fnmatch
import hashlib
import json
import pathlib
import sys
import tomllib
import zipfile

LISTED = ["schema_version", "id", "name", "tagline", "version", "type", "maintainer", "license",
          "blender_version_min", "blender_version_max", "website", "permissions", "platforms", "tags"]


def excluded(relative: str, patterns) -> bool:
    """Gitignore-style patterns, as the manifest's paths_exclude_pattern uses them: a leading slash
    anchors to the source folder, a trailing slash matches folders."""
    parts = relative.split("/")
    for pattern in patterns:
        anchored, folder = pattern.startswith("/"), pattern.endswith("/")
        core = pattern.strip("/")
        if anchored:
            candidates = ["/".join(parts[: i + 1]) for i in range(len(parts) - (1 if folder else 0))]
        else:
            candidates = parts[:-1] if folder else parts
        if any(fnmatch.fnmatch(c, core) for c in candidates):
            return True
    return False


def build(source: pathlib.Path, out: pathlib.Path) -> pathlib.Path:
    manifest = tomllib.loads((source / "blender_manifest.toml").read_text(encoding="utf-8"))
    patterns = manifest.get("build", {}).get("paths_exclude_pattern", [])
    out.mkdir(parents=True, exist_ok=True)
    archive = out / f"{manifest['id']}-{manifest['version']}.zip"
    files = sorted(p for p in source.rglob("*") if p.is_file()
                   and not excluded(p.relative_to(source).as_posix(), patterns))
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as package:
        for path in files:
            package.write(path, path.relative_to(source).as_posix())
    return archive


def listing(out: pathlib.Path) -> dict:
    data = []
    for archive in sorted(out.glob("*.zip")):
        with zipfile.ZipFile(archive) as package:
            manifest = tomllib.loads(package.read("blender_manifest.toml").decode("utf-8"))
        entry = {key: manifest[key] for key in LISTED if key in manifest}
        entry.update(archive_url=f"./{archive.name}", archive_size=archive.stat().st_size,
                     archive_hash="sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest())
        data.append(entry)
    return {"version": "v1", "blocklist": [], "data": data}


if __name__ == "__main__":
    source, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    print("built", build(source, out))
    (out / "index.json").write_text(json.dumps(listing(out), indent=2))
    print("listed", len(listing(out)["data"]), "package(s)")
