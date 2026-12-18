"""The gas plant's checks find exactly the four planted problems (BRIEF.md § 10) and nothing else,
and its layout passes the spacing rules (BRIEF.md § 5). Run from the repository root:

    python -m pytest project/gasplant/checks/tests -q

Licence: GPL-3.0-or-later.
"""
import pathlib
import subprocess
import sys

PLANT = pathlib.Path(__file__).resolve().parents[2]


def run(script, *models):
    return subprocess.run([sys.executable, str(PLANT / "checks" / script), *(str(PLANT / m) for m in models)],
                          capture_output=True, text=True)


def test_piping_finds_the_planted_problems():
    result = run("check_piping.py", "MBR-PIP.ifc", "MBR-EQP.ifc", "MBR-STR.ifc")
    assert result.returncode == 1
    found = [line.strip() for line in result.stdout.splitlines() if line.startswith("  ")]
    assert found == [
        "100-DR-8001-A1-N, 50-DR-8014-A1-N: unconnected joint at (66.80, 27.80, -0.99)",
        "250-PG-2005-B1-N: 250-PG-2005-B1-N gate valve is Class 300, its class B1 needs Class 600",
        "80-FL-7012-A1-N: passes through the V-201A platform",
        "V-102 Slug catcher: no relief valve on it reaches the flare",
    ]


def test_layout_passes_the_spacing_rules():
    result = run("check_spacing.py", "MBR-EQP.ifc", "MBR-CIV.ifc")
    assert result.returncode == 0, result.stdout
    assert result.stdout.count("pass") == 4


def test_construction_issue_fixes_them():
    result = run("check_piping.py", "MBR-PIP-C01.ifc", "MBR-EQP-C01.ifc", "MBR-STR-C01.ifc")
    assert result.returncode == 0, result.stdout
    assert [line for line in result.stdout.splitlines() if line.startswith("  ")] == []


def test_construction_issue_is_supported():
    result = run("check_supports.py", "MBR-PIP-C01.ifc", "MBR-STR-C01.ifc")
    assert result.returncode == 0, result.stdout


def test_construction_issue_passes_the_spacing_rules():
    result = run("check_spacing.py", "MBR-EQP-C01.ifc", "MBR-CIV.ifc")
    assert result.returncode == 0, result.stdout
