"""Permanent direction sweeps must preserve blind independence and strict acceptance."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def scorer(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("score081")


def test_matched_and_negative_panels(scorer):
    p = scorer.panel
    groups = p.schedule()
    assert groups == p.schedule()
    for group in groups["blind"] + groups["guided"]:
        assert len(set(a for a, b in group)) == len(set(b for a, b in group)) == 3
    assert sorted(a for group in groups["blind"] for a, b in group) == sorted(p.e.TONES + ["flat"])
    guided = [pair for group in groups["guided"] for pair in group]
    assert sorted(guided) == sorted([(k, k) for k in p.e.TONES] + list(p.WRONG.items()))
    assert p.e.NOTES["afraid"][2] not in p.brief(groups["blind"][0], True)


@pytest.mark.parametrize("axis", ["tone", "voice", "integrity", "acting", "met"])
def test_no_compensation(scorer, axis):
    reviews = [
        dict(
            model=m, tone="bored", voice="accept", acting="accept", integrity="accept", met="accept"
        )
        for m in scorer.panel.listener.JUDGES
    ]
    rows = [dict(tone="bored", reviews=reviews, generation=dict(seconds=1, cost=0.02))]
    assert scorer.counts(rows)["passed"]["strict"] == 1
    reviews[0][axis] = "unclear" if axis == "tone" else "unsure"
    assert scorer.counts(rows)["passed"]["strict"] == 0
    reviews[0][axis] = "flat" if axis == "tone" else "reject"
    assert scorer.counts(rows)["passed"]["strict"] == 0
    reviews[0] = reviews[1]
    with pytest.raises(ValueError):
        scorer.counts(rows)


def test_trio_limit_opt_in(scorer, monkeypatch):
    api = scorer.panel.it.api
    files = [scorer.panel.wavefile(i, k) for i in range(3) for k in scorer.e.TONES]
    import wave

    def duration(path):
        with wave.open(str(path)) as f:
            return f.getnframes() / f.getframerate()

    sample = max(files, key=duration)
    trio = [sample] * 3
    assert 16 < duration(sample) * 3 <= 24
    with pytest.raises(ValueError, match="fixture budget"):
        api.prepare(api.ASTRA, trio, "")
    monkeypatch.setattr(api, "THREE_TAKE_PANEL", True)
    api.prepare(api.ASTRA, trio, "")
