"""Mechanical room checks using synthetic PCM, never used as listening evidence."""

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
    for n, context in enumerate(("neutral", "sad", "warm")):
        for k, target in enumerate(("child", "friend", "parent", "employee")):
            path = root / f"{context}-{target}.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", ""))
                wav.writeframes(bytes([len(rows), 0]) * 24000)
            judges = {
                "astra": dict(
                    choice="child",
                    evidence="Private reason",
                    probabilities=dict(child=10, friend=70, parent=10, employee=10),
                ),
                "neon": dict(
                    choice="parent",
                    evidence="Private reason",
                    probabilities=dict(child=40, friend=40, parent=15, employee=5),
                ),
            }
            rows.append(
                dict(
                    id=hashlib.sha256(path.read_bytes()).hexdigest(),
                    path=path.name,
                    target=target,
                    context=context,
                    selected=k != n,
                    judges=judges,
                )
            )
    path = root / "listen089.json"
    path.write_text(json.dumps(rows))
    return path


def test_blind_contexts_and_reveal(app, tmp_path):
    path = fixture(tmp_path)
    key, answers, pages = app.materialize(tmp_path, True, path)
    assert app.materialize(tmp_path, False, path)[0] == key
    assert len(answers) == len(pages["blind"]) == 9
    assert all(set(card) == {"id", "clip", "kind"} for card in pages["blind"])
    assert set(key["order"]["blind"].values()) == {
        r["id"] for r in json.loads(path.read_text()) if r["selected"]
    }
    s = app.room.current(tmp_path, key, app.Session)
    s.ratings = {i: app.Rating(decision="child") for i in answers}
    s.ratings["1"] = app.Rating(decision="unsure", note="Several fit")
    s = app.room.save(tmp_path, key, s, False, app.complete)
    assert app.room.summary(tmp_path, key, answers, s, app.score) is None
    s = app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings["1"].decision = "friend"
    s = app.room.save(tmp_path, key, s, False, app.complete)
    result = app.room.summary(tmp_path, key, answers, s, app.score)
    assert result["blind"]["Astra forced"]["matches"] == 8
    assert result["blind"]["Astra probability"]["disagreements"] == 8
    assert result["blind"]["Neon probability"]["ties"] == 8
    assert result["blind"]["Neon probability"]["disagreements"] == 0
    assert result["latest"]["Neon forced"]["disagreements"] == 9
    assert result["latest"]["Astra probability"]["matches"] == 1
    assert result["latest"]["Neon probability"]["ties"] == 9
    assert s.ratings["1"].note == "Several fit"
    assert result["details"]["1"]["context"] in app.CONTEXTS.values()
    assert result["details"]["1"]["reviews"][0]["probabilities"]["friend"] == 70


def test_reject_invalid_selection_or_distribution(app, tmp_path):
    path = fixture(tmp_path)
    rows = json.loads(path.read_text())
    rows[0]["selected"] = True
    with pytest.raises(ValueError, match="three cards"):
        app.select_contexts(rows)
    for row in rows:
        row["selected"] = row["target"] != "child"
    with pytest.raises(ValueError, match="all audiences"):
        app.select_contexts(rows)
    rows[1]["judges"]["astra"]["probabilities"]["child"] = 11
    with pytest.raises(ValueError, match="probabilities"):
        app.details(rows[1])
