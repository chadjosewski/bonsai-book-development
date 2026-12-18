"""Packaging without Blender gives the same package as Blender's own build (Chapter 90)."""
import json
import pathlib
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import build_extension as B  # noqa: E402

SOURCE = pathlib.Path(__file__).resolve().parents[2] / "corner_curtain_wall"
# What `blender --command extension build` put in 1.1.0's zip, on Blender 5.2.5.
BLENDER_BUILT = ["__init__.py", "blender_manifest.toml", "bridge.py", "commands.py", "core.py", "guard.ids",
                 "mcp_server.py", "operators.py", "prop.py", "ui.py"]


def test_patterns():
    patterns = ["__pycache__/", "/tests/", ".*", "*.zip"]
    assert B.excluded("tests/test_core.py", patterns)
    assert B.excluded("sub/__pycache__/x.pyc", patterns)
    assert B.excluded(".gitignore", patterns)
    assert not B.excluded("sub/tests.py", patterns)
    assert not B.excluded("core.py", patterns)


def test_same_files_as_blender(tmp_path):
    archive = B.build(SOURCE, tmp_path)
    assert sorted(n for n in zipfile.ZipFile(archive).namelist() if "__pycache__" not in n) == BLENDER_BUILT


def test_listing(tmp_path):
    B.build(SOURCE, tmp_path)
    entry = B.listing(tmp_path)["data"][0]
    assert entry["id"] == "corner_curtain_wall" and entry["archive_url"].endswith(".zip")
    assert entry["archive_hash"].startswith("sha256:")
    json.dumps(entry)
