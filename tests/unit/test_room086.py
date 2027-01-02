"""Mechanical audience-room tests with synthetic PCM. No listening evidence."""

import hashlib
import importlib
import json
import wave
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    app = importlib.import_module("room086")
    monkeypatch.setattr(app.room, "ROOT", tmp_path)
    return app


def fixture(root):
    rows = []
    for group in range(3):
        for target in ("child", "friend", "employee", "parent"):
            name = f"{group}-{target}"
            with wave.open(str(root / f"{name}.wav"), "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", ""))
                wav.writeframes(bytes([len(rows), 0]) * 24000)
            judges = {
                k: dict(choice=v, evidence="Private")
                for k, v in [("astra", "child"), ("neon", "unsure")]
            }
            rows.append(
                dict(
                    id=hashlib.sha256((root / f"{name}.wav").read_bytes()).hexdigest(),
                    group=group,
                    target=target,
                    path=f"{name}.wav",
                    judges=judges,
                )
            )
    report = root / "report.json"
    report.write_text(json.dumps(rows))
    return report


def test_frozen_blind_panel(app, tmp_path):
    report = fixture(tmp_path)
    key, answers, pages = app.materialize(tmp_path, True, report)
    assert key == app.materialize(tmp_path, False, report)[0]
    assert len(answers) == 9
    assert all(set(x) == {"id", "kind", "clip"} for x in pages["blind"])
    assert set(key["order"]["blind"].values()) == {
        x["id"]
        for x in json.loads(report.read_text())
        if x["path"] not in {"0-child.wav", "1-friend.wav", "2-employee.wav"}
    }
    (tmp_path / "0-parent.wav").write_bytes((tmp_path / "0-friend.wav").read_bytes())
    with pytest.raises(ValueError, match="Changed recording"):
        app.materialize(tmp_path, False, report)


def test_ratings_preserve_blind_and_defer_unsure(app, tmp_path):
    key, answers, _ = app.materialize(tmp_path, True, fixture(tmp_path))
    s = app.room.current(tmp_path, key, app.Session)
    with pytest.raises(ValueError):
        app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings = {i: app.Rating(decision="child") for i in answers}
    s.ratings["1"].note = "Keep this"
    s.ratings["1"].decision = "unsure"
    s = app.room.save(tmp_path, key, s, False, app.complete)
    assert app.room.summary(tmp_path, key, answers, s, app.score) is None
    s = app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings["1"].decision = "friend"
    s = app.room.save(tmp_path, key, s, False, app.complete)
    result = app.room.summary(tmp_path, key, answers, s, app.score)
    assert s.ratings["1"].note == "Keep this"
    assert result["blind"]["Astra"]["matches"] == 8
    assert result["blind"]["Neon"]["abstained"] == 8
    assert result["latest"]["Astra"]["decisive_director"] == 9
