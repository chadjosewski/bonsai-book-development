"""The extension refuses to register on a Bonsai it wasn't tested with (Chapter 87)."""
import sys
import types

import pytest

import corner_curtain_wall


@pytest.fixture
def fake_blender(monkeypatch):
    def with_bonsai(major, minor):
        monkeypatch.setitem(sys.modules, "bpy", types.ModuleType("bpy"))
        bonsai = types.ModuleType("bonsai")
        bonsai.bbim_semver = {"major": str(major), "minor": str(minor), "patch": "0"}
        monkeypatch.setitem(sys.modules, "bonsai", bonsai)
    return with_bonsai


def test_refuses_another_minor_release(fake_blender):
    fake_blender(0, 8)
    with pytest.raises(RuntimeError, match="tested with Bonsai 0.9.x, not 0.8"):
        corner_curtain_wall.register()


def test_refuses_without_bonsai(monkeypatch):
    monkeypatch.setitem(sys.modules, "bpy", types.ModuleType("bpy"))
    monkeypatch.setitem(sys.modules, "bonsai", None)            # import bonsai raises ImportError
    with pytest.raises(RuntimeError, match="needs Bonsai"):
        corner_curtain_wall.register()


def test_reads_the_version(fake_blender):
    fake_blender(0, 9)
    assert corner_curtain_wall.bonsai_version() == (0, 9)
