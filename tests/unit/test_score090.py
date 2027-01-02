import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def scorer(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("score090")


def test_transcript_equivalence(scorer):
    assert scorer.words("Seven. It's still here.") == scorer.words("7, it’s still here")
    assert scorer.words("They moved the meeting") != scorer.words("They move the meeting")


def test_selection(scorer):
    cases = [
        dict(
            scene=i,
            tier=t,
            eligible=True,
            judges={k: dict(plausible="accept") for k in scorer.NAMES},
        )
        for i in range(9)
        for t in scorer.TIERS
    ]
    cases[0]["judges"]["astra"]["plausible"] = "reject"
    cases[1]["eligible"] = False
    selected = scorer.select(cases)
    assert cases[0] in selected and cases[1] not in selected
    assert len({r["scene"] for r in selected}) == 9
    assert all(sum(r["tier"] == k for r in selected) == 3 for k in scorer.TIERS)
    for r in cases[:3]:
        r["eligible"] = False
    with pytest.raises(ValueError):
        scorer.select(cases)


def test_frozen_contract(scorer):
    p = scorer.p
    assert p.contract() == p.a.read(p.FIX)
    assert p.CAP * 9 <= 5
    assert p.a.QUALITY == p.a.read(p.a.FIX)["prompts"]["quality"]["rule"]
    for i in range(9):
        group = [j for j in p.ORDER if j["scene"] == i]
        assert len({j["cue"] for j in group}) == 3
        for k in ("context", "direction", "line", "voice"):
            assert len({j[k] for j in group}) == 1
