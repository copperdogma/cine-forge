"""Offline mechanics for multi-interpretation feedback and cue placement."""

import importlib
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def app(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("room083")


def test_placement_only(app, monkeypatch):
    e = app.score083.trial

    def fake(m, v, line, direction):
        return f"[{e.cast.TAGS[0][0]}] {line}"

    monkeypatch.setattr(e.old.routes, "router", fake)
    for name in e.SCENES:
        a, b = [e.render(*e.ROSTER[0], arm + "-" + name) for arm in e.ARMS]
        assert a != b
        assert re.findall(r"\[.*?\]", a) == re.findall(r"\[.*?\]", b)
        assert (
            re.sub(r"\[.*?\] ", "", a) == re.sub(r"\[.*?\] ", "", b) == e.parts("front-" + name)[0]
        )


def test_multiple_and_optional_primary(app):
    labels = app.score083.trial.LABELS
    t = app.Impression(tones={"angry": "strong", "irritated": "subtle"}, acting="accept")
    assert t.complete(labels)
    t.primary = "angry"
    assert t.complete(labels)
    t.primary = "amused"
    assert not t.valid_labels(labels)
    t.primary = None
    t.tones["angry"] = None
    assert t.valid_labels(labels) and not t.complete(labels)
    for x in ("flat", "unclear"):
        t.tones = {x: None, "warm": "moderate"}
        assert not t.valid_labels(labels)
        t.tones = {x: None}
        assert t.complete(labels)
        t.tones[x] = "strong"
        assert not t.valid_labels(labels)


def test_blind_snapshot_and_drift(app, tmp_path):
    key = dict(
        panel="x",
        tones=app.score083.trial.LABELS,
        order=dict(blind={"1": "a", "2": "b"}, guided={"1": "b", "2": "a"}),
    )
    s = app.room.current(tmp_path, key, app.Session)
    for i in ("1", "2"):
        s.ratings[i] = app.Impression(tones={"warm": "strong", "irritated": None}, acting="accept")
    s = app.room.save(tmp_path, key, s, False, app.complete)
    with pytest.raises(ValueError):
        app.room.save(tmp_path, key, s, True, app.complete)
    for t in s.ratings.values():
        t.tones["irritated"] = "subtle"
    s = app.room.save(tmp_path, key, s, True, app.complete)
    details = {}
    for i, arm, blind_id in (("1", "middle", "2"), ("2", "front", "1")):
        details[i] = dict(
            model="actor",
            voice="voice",
            group="nuanced",
            arm=arm,
            scene="coffee",
            tone="irritated",
            reviews=[],
            blind_id=blind_id,
        )
        s.guided[i] = app.Guided(voice="accept", direction="accept", action="keep")
    assert not app.complete(s, key)
    s.guided["1"].drift = "accept"
    s.guided["2"].drift = "reject"
    s = app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings["1"].tones = {"flat": None}
    s = app.room.save(tmp_path, key, s, False, app.complete)
    report = app.room.summary(tmp_path, key, details, s, app.score)
    assert report["blind"]["drift_transitions"]["actor/voice"]["stable→drift"] == 1
    for version, n in (("blind", 2), ("latest", 1)):
        assert report[version]["target_intensity"]["director/irritated"]["subtle"] == n
