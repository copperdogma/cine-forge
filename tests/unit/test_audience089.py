"""Regression checks for distinct perceptibility and acting measures."""

import importlib
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def scorer(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("score089")


def test_contract(scorer):
    a = scorer.a
    frozen = a.read(a.FIX)
    assert frozen == a.contract()
    assert 1.1 + 6 * 0.65 <= 5
    assert len(a.ORDER) == len(set(a.ORDER)) == 12
    assert set(a.ORDER) == {(c, t) for c in a.CONTEXTS for t in a.e.PEOPLE}
    baseline = a.read(a.prior.FIX)["prompts"]
    for arm in ("forced", "probability"):
        assert frozen["prompts"][arm] == baseline[arm]


def test_blind_guess_and_approval_independent(scorer):
    row = dict(sha256="clip", context="sad", target="child", file="clip.wav")
    calls = {}
    for i in range(2):
        calls["clip", i, "forced"] = dict(choice="parent", evidence="Soft vowels")
        calls["clip", i, "probability"] = dict(
            child=40, parent=40, friend=10, employee=10, evidence="Soft vowels"
        )
        calls["clip", i, "quality"] = dict(
            words="accept", technical="accept", plausible="accept", evidence="Soft vowels"
        )
    texts = [scorer.a.LINE] * 2
    r = scorer.evaluate(row, calls, texts)
    assert r["eligible"] and r["judges"]["astra"]["top"] == "tie"
    with pytest.raises(ValueError, match="Missing"):
        scorer.metrics([r])
    full = [dict(r, context=c, target=t) for c, t in scorer.a.ORDER]
    stats = scorer.metrics(full)["all"]["astra"]
    assert stats["plausible"] == {"accept": 12}
    assert stats["forced"]["recovered"] == 3
    calls["clip", 1, "quality"]["plausible"] = "reject"
    assert scorer.evaluate(row, calls, texts)["eligible"]
    assert not scorer.evaluate(row, calls, [texts[0], texts[0][4:]])["eligible"]
    calls["clip", 0, "quality"]["technical"] = "reject"
    assert not scorer.evaluate(row, calls, texts)["eligible"]


def test_sampling(scorer):
    rows = [
        dict(id=i, context=c, target=t, eligible=i != 5) for i, (c, t) in enumerate(scorer.a.ORDER)
    ]
    chosen = scorer.select(rows)
    assert len(chosen) == 9 and 5 not in chosen
    assert sorted(Counter(rows[i]["target"] for i in chosen).values()) == [2, 2, 2, 3]
    for r in rows:
        if r["context"] == "sad":
            r["eligible"] = False
    with pytest.raises(ValueError):
        scorer.select(rows)
