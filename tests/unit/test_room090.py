"""Mechanical smoke fixtures for blind direction judgments. Synthetic PCM only."""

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
    app = importlib.import_module("room090")
    monkeypatch.setattr(app.room, "ROOT", tmp_path)
    return app


def fixture(root):
    rows = []
    for n in range(9):
        path = root / f"{n}.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", ""))
            wav.writeframes(bytes([n, 0]) * 24000)
        review = dict(technical="accept", words="accept", evidence="Private evidence")
        rows.append(
            dict(
                id=hashlib.sha256(path.read_bytes()).hexdigest(),
                path=path.name,
                line="There's a cupboard by the stairs.",
                context="A guest has arrived.",
                direction="Show warmth.",
                cue="Private acting cue",
                tier="Private intention",
                judges=dict(
                    astra=dict(plausible="accept", **review),
                    neon=dict(plausible=["reject", "unsure", "accept"][n % 3], **review),
                ),
            )
        )
    report = root / "report.json"
    report.write_text(json.dumps(rows))
    return report


def test_only_brief_and_clip_until_reveal(app, tmp_path):
    report = fixture(tmp_path)
    key, answers, pages = app.materialize(tmp_path, True, report)
    assert key == app.materialize(tmp_path, False, report)[0]
    assert len(answers) == 9
    assert all(
        set(row) == {"id", "kind", "clip", "line", "direction", "context"} for row in pages["blind"]
    )
    assert "Private" not in json.dumps(pages["blind"])
    assert answers["1"]["cue"] == "Private acting cue"
    (tmp_path / "0.wav").write_bytes((tmp_path / "1.wav").read_bytes())
    with pytest.raises(ValueError, match="Changed audio"):
        app.materialize(tmp_path, False, report)


def test_score_and_correction(app, tmp_path):
    from room084 import Rating

    key, answers, _ = app.materialize(tmp_path, True, fixture(tmp_path))
    s = app.room.current(tmp_path, key, app.Session)
    with pytest.raises(ValueError):
        app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings = {i: Rating(decision="accept") for i in answers}
    s = app.room.save(tmp_path, key, s, False, app.complete)
    assert app.score(s, key, answers)["Neon"]["false_rejects"] == 3
    assert app.score(s, key, answers)["Neon"]["model_unsure"] == 3
    s.ratings["1"].decision = "reject"
    s.ratings["2"].decision = "unsure"
    s.ratings["3"].note = "Personal"
    s = app.room.save(tmp_path, key, s, False, app.complete)
    assert app.room.summary(tmp_path, key, answers, s, app.score) is None
    s = app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings["1"].decision = "accept"
    s = app.room.save(tmp_path, key, s, False, app.complete)
    result = app.room.summary(tmp_path, key, answers, s, app.score)
    assert result["blind"]["Astra"] == dict(
        total=8, matches=7, model_unsure=0, human_unsure=1, false_accepts=1, false_rejects=0
    )
    assert result["latest"]["Astra"]["matches"] == 8
    assert s.ratings["3"].note == "Personal"
