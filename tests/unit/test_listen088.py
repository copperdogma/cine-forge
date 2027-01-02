"""Frozen media, per-arm agreement, and uncertainty scoring."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def scorer(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("score088")


def test_contract(scorer):
    e = scorer.e
    rows, human = e.inputs()
    assert e.contract(rows) == scorer.read(e.FIX)
    assert len(rows) == len(human) == 9
    assert e.CAP * len(e.RULES) <= 5
    assert len({rule for rule, _ in e.RULES.values()}) == 3


def test_probabilities(scorer):
    call = dict(child=25, parent=25, employee=25, friend=25, evidence="Soft vowels")
    choice, p = scorer.prediction("probability", call)
    assert choice == "tie" and scorer.brier(p, "friend") == 0.75
    call.update(friend=26)
    assert scorer.prediction("probability", call) == ("invalid", None)
    call.update(child=24)
    choice, p = scorer.prediction("probability", call)
    assert choice == "friend" and scorer.brier(p, "friend") < 0.75
    with pytest.raises(ValueError):
        scorer.prediction("forced", dict(choice="unsure", evidence="Low pitch"))


def test_agreement_is_not_recovery(scorer):
    calls = [
        dict(clip=i, choice=v, evidence="Quiet restart", cost=1, seconds=1)
        for i, v in enumerate(("parent", "friend", "unsure"))
    ]
    cases = [dict(id=i, target="friend") for i in range(3)]
    human = {0: "parent", 1: "friend", 2: "employee"}
    s = scorer.summarize("original", calls, cases, human)["summary"]
    assert (s["director"], s["target"], s["unsure"], s["decisive"]) == (2, 1, 1, 2)
    with pytest.raises(ValueError, match="Unpaired"):
        scorer.summarize("original", calls, cases[::-1], human)
