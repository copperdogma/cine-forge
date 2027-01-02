"""Verify blind separation and paired listening without network access."""

import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def trial(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("listen082")


def test_balanced_blind_schedule(trial):
    e = trial.e
    seen = set()
    for i, _j, keys in trial.schedule():
        assert {k.split("-")[1] for k in keys} == set(e.TONES)
        assert {k.split("-")[0] for k in keys} == {"short", "rich"}
        text = trial.brief(i, keys, True)
        assert "Relieved" in text
        for key in keys:
            assert (i, key) not in seen
            seen.add((i, key))
            assert e.config(key)[0] not in text
            assert e.config(key)[1] not in text
            assert " ".join(e.script(i, key)) in text
            assert e.config(key)[1] in trial.brief(i, keys, False)
    assert len(seen) == 36


def test_paired_requests(trial, monkeypatch):
    e = trial.e
    for i, (model, voice) in enumerate(e.ROSTER):
        for tone in e.TONES:
            line = " ".join(e.script(i, "short-" + tone))
            assert line == " ".join(e.script(i, "rich-" + tone))
            monkeypatch.setattr(e.old, "LINE", line)

            def capture(m, v, text, direction):
                if m == e.cast.GOOGLE:
                    return text, direction
                return text, e.cast.TAGS[0][0]

            monkeypatch.setattr(e.cast, "direct", capture)
            monkeypatch.setattr(e.old.routes, "router", capture)
            old = e.render(model, voice, "short-" + tone)
            new = e.render(model, voice, "rich-" + tone)
            assert old[0] == line
            assert new[0].replace("[" + e.NOTES[tone][4] + "] ", "") == line
            assert old[1] != new[1]


def test_blind_to_guided_mapping(trial):
    director = importlib.import_module("director082")
    key = {"panel": "x", "order": {"blind": {"1": "a", "2": "b"}, "guided": {"1": "b", "2": "a"}}}
    key["tones"] = trial.e.LABELS
    details = {"1": {"blind_id": "2"}, "2": {"blind_id": "1"}}
    rows = {}
    for idx, arm in enumerate(("short", "rich")):
        rows["ab"[idx]] = dict(
            model="actor",
            voice="v",
            tone="terrified",
            arm=arm,
            group="broad",
            baseline_reviews=[dict(model="judge", met="accept")],
            reviews=[dict(model="judge", met="reject")],
        )
    s = SimpleNamespace(panel="x", revision=3, ratings={}, guided={})
    with pytest.raises(ValueError):
        director.compare(s, key, details, rows)
    for k in ("1", "2"):
        s.ratings[k] = director.room.Impression(
            tone="terrified" if k == "2" else "flat", acting="accept"
        )
        s.guided[k] = director.room.Guided(
            voice="accept",
            direction="accept" if k == "1" else "reject",
            action="try" if k == "1" else "reject",
        )
    result = director.compare(s, key, details, rows)
    assert result["by_arm"]["all/rich"]["tone_match"] == 1
    assert result["short_to_rich"]["all/action"] == {"reject→try": 1}
    assert result["director_to_judge"]["judge/baseline"]["reject→accept"] == 1
