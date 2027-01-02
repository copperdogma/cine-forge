"""Mechanical checks for balanced, independently prompted, blind 085 challenges."""

import importlib
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def trial(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    app = importlib.import_module("room085")
    with app.cohort():
        yield app


def test_held_out_briefs(trial):
    e = trial.e
    listener = trial.room.listener
    jobs = listener.schedule()
    assert len(jobs) == 36
    coverage = Counter()
    for kind, i, keys in jobs:
        text = listener.brief(kind, keys)
        assert len((listener.RULES[kind] + text).encode()) <= 1900
        if kind != "direction":
            continue
        for key in keys:
            coverage[i, key] += 1
            assert e.SCENES[key][2] in text
            assert e.ALTERNATES[key][2] not in text
            assert e.script(i, key)[0] == e.SCENES[key][0]
            assert e.alternative(i, key) != e.alternative(i ^ 1, key)
            assert (e.script(i, key)[1] == e.ALTERNATES[key]) == e.alternative(i, key)
    assert len(coverage) == 36 and set(coverage.values()) == {1}
    for i in range(6):
        assert sum(e.alternative(i, k) for k in e.SCENES) == 3


def test_blind_selection(trial):
    cases = []
    for kind, i, keys in trial.room.listener.schedule():
        for k in keys:
            value = (
                dict(tones={k: "strong"})
                if kind == "range"
                else dict(
                    decision="reject" if trial.e.alternative(i, k) else "accept", integrity="accept"
                )
            )
            cases.append(
                dict(
                    i=i,
                    key=k,
                    kind=kind,
                    clips=trial.room.listener.clips(kind, i, k),
                    reviews=[dict(model=m, evidence="mock", **value) for m in ["one", "two"]],
                )
            )
    picks = trial.select(cases)
    assert Counter(r["kind"] for r in picks) == dict(range=3, direction=4, continuity=2)
    scenes = [r for r in picks if r["kind"] == "direction"]
    assert len({r["key"] for r in scenes}) == 4
    assert sum(trial.approved(r) for r in scenes) == 2
    assert sum("Alternate" in trial.details(r)["target"] for r in scenes) == 2
    assert len({c for r in picks for c in r["clips"]}) == 11
    assert len({trial.room.variety(r) for r in picks if r["kind"] == "range"}) == 3
    for r in cases:
        if r["kind"] == "direction":
            r["reviews"][0]["decision"] = "unsure"
    with pytest.raises(ValueError, match="approved"):
        trial.select(cases)


def test_trial_scope_restores_earlier_panel(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    trial = importlib.import_module("listen085")
    base = trial.e.base
    previous = base.REPORT, base.ROSTER, base.script, trial.score.KINDS
    with trial.cohort():
        assert base.REPORT != previous[0]
        assert len(trial.listener.schedule()) == 36
    assert previous == (base.REPORT, base.ROSTER, base.script, trial.score.KINDS)
    assert len(trial.listener.schedule()) == 30
