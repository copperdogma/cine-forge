"""Technical control replay stays independent of acting judgments and private ratings."""

import importlib
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def technical(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("technical076")


def test_edits_recover_units_and_distinguish_tail_padding(technical):
    rows = technical.controls()
    assert len(rows) == 12
    assert all(r["correct"] for r in rows)
    values = {r["id"]: r["value"] for r in rows}
    assert values["pitch_semitones-retake-05"] == pytest.approx(2, abs=0.5)
    assert values["pitch_semitones-retake-08"] == pytest.approx(10, abs=0.75)
    assert values["speed_factor-faster"] == pytest.approx(1.06, abs=0.015)
    assert values["level_db-retake-03"] == pytest.approx(-3, abs=0.1)
    assert values["pause_ms-retake-00"] == pytest.approx(260, abs=2)
    assert values["pause_ms-retake-06"] == 0
    assert values["gap_ms-retake-11"] == pytest.approx(400, abs=2)
    assert values["signal-silence"] == 0
    assert values["signal-same"] == 1


def test_no_gaps_in_key_and_no_different_thresholds_per_label(technical):
    rows = json.loads(technical.KEY.read_text())["cases"]
    with pytest.raises(ValueError, match="Missing or duplicate"):
        technical.check(rows[:-1], {})
    rows[0]["min"] += 1
    with pytest.raises(ValueError, match="Different tolerances"):
        technical.check(rows, {})


def test_unmeasurable_never_matches_negative_control(technical, monkeypatch):
    rows = json.loads(technical.KEY.read_text())["cases"]
    paths = {r["edit"]: r["hashes"] for r in rows}
    monkeypatch.setattr(technical, "sha", lambda p: p)
    monkeypatch.setattr(technical, "measure", lambda *_: None)
    assert all(not r["correct"] for r in technical.check(rows, paths))
    rows[0]["hashes"] = ["unknown", "unknown"]
    with pytest.raises(ValueError, match="Changed control"):
        technical.check(rows, paths)


def test_generated_takes_checked_even_when_not_selected(technical, tmp_path):
    # Mechanical fixture only. No offline signal test can rate an actor.
    rows = []
    for i in range(1, 9):
        name = f"scene-{i:02}"
        hashes = []
        for take in range(3):
            data = bytes(4800) if i == 8 and take == 1 else b"\x01\x00" * 2400
            path = technical._write(tmp_path / f"{name}-{take}.wav", data)
            hashes.append(technical.sha(path))
        rows.append(dict(id=name, hashes=hashes, selected=0))
    checks = technical.signals(rows, tmp_path)
    assert len(checks) == 24
    assert [r["file"] for r in checks if not r["valid"]] == ["scene-08-1.wav"]
    with pytest.raises(ValueError, match="Incomplete"):
        technical.signals(rows[:-1], tmp_path)
    rows[0]["hashes"][0] = "unknown"
    with pytest.raises(ValueError, match="Changed generated"):
        technical.signals(rows, tmp_path)
