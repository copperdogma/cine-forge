"""Mechanical selection and save/reveal tests. No inference or quality estimates."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def app(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("room084")


def test_varied_panel_with_agreements_and_disagreements(app):
    cases = []
    for kind, i, keys in app.listener.schedule():
        for k in keys:
            if kind == "range":
                reviews = [
                    dict(tones={k: "strong"}),
                    dict(tones={k: "strong"} if i % 2 else {"warm": "strong"}),
                ]
            else:
                reviews = [dict(decision="accept"), dict(decision="reject" if i % 2 else "accept")]
            cases.append(
                dict(kind=kind, i=i, key=k, clips=app.listener.clips(kind, i, k), reviews=reviews)
            )
    rows = app.select(cases)
    assert len(rows) == 9 and len({x for r in rows for x in r["clips"]}) == 12
    for kind in app.KINDS:
        group = [r for r in rows if r["kind"] == kind]
        assert len({app.variety(r) for r in group}) == 3
        assert {bool(app.gap(r)) for r in group} == {False, True}
    assert {r["key"] for r in rows if r["kind"] == "continuity"} == {"switch", "same"}


def test_single_pass_preserves_locked_ratings(app, tmp_path):
    order = {"1": "a", "2": "b", "3": "c"}
    key = dict(
        panel="panel",
        single=True,
        order=dict(blind=order, guided=order),
        kinds=dict(zip(order, app.KINDS, strict=True)),
        tones=app.e.LABELS,
    )
    s = app.room.current(tmp_path, key, app.Session)
    s.ratings["1"] = app.Rating(tones=dict(amused="moderate", warm=None))
    s.ratings["2"] = app.Rating(decision="reject")
    s.ratings["3"] = app.Rating(decision="unsure")
    s = app.room.save(tmp_path, key, s, False, app.complete)
    with pytest.raises(ValueError):
        app.room.save(tmp_path, key, s, True, app.complete)
    s.ratings["1"].tones["warm"] = "strong"
    s = app.room.save(tmp_path, key, s, True, app.complete)
    assert s.phase == "revealed"
    s.ratings["2"].decision = "accept"
    s = app.room.save(tmp_path, key, s, False, app.complete)
    results = app.room.summary(
        tmp_path, key, {}, s, lambda rating, *_: rating.ratings["2"].decision
    )
    assert (results["blind"], results["latest"]) == ("reject", "accept")


def test_no_cue_leaks(app):
    counts = {}
    for kind, i, keys in app.listener.schedule():
        text = app.listener.brief(kind, keys)
        assert len((app.listener.RULES[kind] + text).encode()) < 1900
        if kind == "direction":
            assert all(app.e.SCENES[k][2] in text for k in keys)
        else:
            assert not any(app.e.script(i, k)[1][0] in text for k in keys if k in app.e.KEYS)
        counts.setdefault(kind, set()).add(text)
    assert len(counts["range"]) == len(counts["continuity"]) == 1
