"""Each exercise's checker passes its reference solution and fails its starting model (Chapter 100)."""
import json
import pathlib
import sys

import pytest

TRAINING = pathlib.Path(__file__).resolve().parents[1]
KMU = TRAINING.parents[2] / "kmu"
sys.path.insert(0, str(TRAINING))
import check_exercise  # noqa: E402

EXERCISES = json.loads((TRAINING / "exercises.json").read_text())["exercises"]


@pytest.mark.parametrize("exercise", EXERCISES, ids=[e["title"] for e in EXERCISES])
def test_solution_passes_and_start_fails(exercise):
    passed, text = check_exercise.feedback(exercise["id"], str(KMU / exercise["solution"]))
    assert passed, text
    passed, text = check_exercise.feedback(exercise["id"], str(KMU / exercise["start"]))
    assert not passed


def test_mutants_are_caught():
    """Every mistake in mutants.py is caught, except the known limits it lists."""
    import subprocess
    result = subprocess.run([sys.executable, str(TRAINING / "mutants.py")], capture_output=True, text=True,
                            encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
