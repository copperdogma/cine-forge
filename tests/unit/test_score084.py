"""Offline scoring mechanics with synthetic reviews and fake WAV bytes."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def panel(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    scorer = importlib.import_module("score084")
    monkeypatch.setattr(scorer, "ROOT", tmp_path)
    monkeypatch.setattr(scorer, "MEDIA", tmp_path)
    trial = scorer.trial
    records = {}
    cases = []
    for i, (m, v) in enumerate(trial.ROSTER):
        for k in trial.KEYS:
            stem = trial.old.stem(i, k)
            path = tmp_path / (stem + ".wav")
            path.write_bytes(stem.encode())
            records[stem] = dict(
                file=path.name,
                sha256=trial.panel.it.api.digest(path.read_bytes()),
                model=m,
                voice=v,
                line=trial.script(i, k)[0],
                generation=dict(cost=0.01, seconds=1.2),
            )
        for kind, keys in scorer.KINDS.items():
            for k in keys:
                stem = trial.old.stem(i, k)
                clips = [stem]
                if kind == "range":
                    value = dict(tones={k: trial.RANGE[k][0]})
                elif kind == "direction":
                    value = dict(decision="accept", integrity="accept")
                else:
                    clips = [
                        trial.old.stem(i, "opening"),
                        trial.old.stem(i ^ int(k == "switch"), "return"),
                    ]
                    value = dict(decision="accept" if k == "same" else "reject")
                reviews = [dict(model=j, evidence="Synthetic test", **value) for j in scorer.JUDGES]
                cases.append(dict(id=stem, i=i, key=k, clips=clips, kind=kind, reviews=reviews))
    calls = [dict(response_id=str(i), cost=0.02) for i in range(60)]
    return scorer, dict(cases=cases, recordings=records, calls=calls, labels=trial.LABELS)


def test_separate_measures(panel):
    scorer, data = panel
    rows = {r["key"]: r for r in data["cases"] if r["i"] == 0}
    a, b = scorer.JUDGES
    rows["sad"]["reviews"][1]["tones"] = {"sad": "subtle", "angry": "strong"}
    rows["afraid"]["reviews"][0]["tones"] = {"unclear": None}
    rows["result"]["reviews"][0]["integrity"] = "reject"
    rows["cover"]["reviews"][1]["decision"] = "unsure"
    rows["switch"]["reviews"][0]["decision"] = "accept"
    rows["same"]["reviews"][1]["decision"] = "unsure"
    data["cases"].reverse()
    result = scorer.summarize(data)
    model = scorer.trial.ROSTER[0][0]
    groups = result["groups"]
    r = groups["range"][model]
    assert r["n"] == 12 and r["passed"] == dict(recognized=11, intensity=10, joint=10)
    assert r["judges"][a]["unclear"] == r["judges"][b]["extra_labels"] == 1
    d = groups["direction"][model]
    assert d["n"] == 6 and d["passed"] == dict(fit=5, integrity=5, joint=4)
    assert d["judges"][b]["unsure"] == 1
    c = groups["continuity"][model]
    assert c["n"] == 4 and c["passed"] == dict(same=1, switch=1, joint=2)
    assert c["judges"][a]["same"] == c["judges"][b]["switch"] == 2
    assert c["syntheses"] == 4
    assert c["cost_usd"] == pytest.approx(0.01)
    assert c["latency_ms"] == pytest.approx(1200)
    assert result["generation_usd"] == pytest.approx(0.66)
    assert result["listening_usd"] == pytest.approx(1.2)


@pytest.mark.parametrize(
    "tones",
    [
        {},
        {"oops": "strong"},
        {"flat": "subtle"},
        {"warm": None},
        {"unclear": None, "warm": "subtle"},
        {"sad": "faint"},
    ],
)
def test_invalid_tone_votes(panel, tones):
    scorer, data = panel
    data["cases"][0]["reviews"][0]["tones"] = tones
    with pytest.raises(ValueError):
        scorer.summarize(data)


@pytest.mark.parametrize("field", ["voice", "model", "file", "line", "sha256"])
def test_recording_corruption(panel, field):
    scorer, data = panel
    next(iter(data["recordings"].values()))[field] = "corrupt"
    with pytest.raises(ValueError):
        scorer.summarize(data)


def test_switch_requires_other_voice(panel):
    scorer, data = panel
    cases = {r["key"]: r for r in data["cases"] if r["i"] == 1}
    cases["switch"]["clips"] = cases["same"]["clips"]
    with pytest.raises(ValueError, match="assignment"):
        scorer.summarize(data)


def test_semantic_contamination(panel):
    scorer, data = panel
    row = next(r for r in data["cases"] if r["kind"] == "direction")
    row["reviews"][0]["decision"] = "good"
    with pytest.raises(ValueError, match="decision"):
        scorer.summarize(data)


def test_duplicate_judges(panel):
    scorer, data = panel
    reviews = data["cases"][0]["reviews"]
    reviews[0] = reviews[1]
    with pytest.raises(ValueError, match="listeners"):
        scorer.summarize(data)


def test_bad_receipt(panel):
    scorer, data = panel
    data["calls"][0]["response_id"] = None
    with pytest.raises(ValueError, match="receipts"):
        scorer.summarize(data)


def test_duplicate_cases(panel):
    scorer, data = panel
    data["cases"][0] = data["cases"][1]
    with pytest.raises(ValueError, match="Unbalanced"):
        scorer.summarize(data)
