"""Mechanical fixtures for paired prompt scoring. No model calls or real judgments."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def panel(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    scorer = importlib.import_module("score082")
    monkeypatch.setattr(scorer, "ROOT", tmp_path)
    cases, refs = [], []

    def recording(name):
        path = tmp_path / (name + ".wav")
        path.write_bytes(name.encode())
        return dict(
            file=path.name,
            sha256=scorer.panel.it.api.digest(path.read_bytes()),
            generation=dict(cost=0.01, seconds=1.25),
        )

    def reviews(tone):
        return [
            dict(
                model=m,
                tone=tone,
                acting="accept",
                voice="accept",
                met="accept",
                integrity="accept",
            )
            for m in scorer.panel.listener.JUDGES
        ]

    for model, voices in scorer.VOICES.items():
        for voice in voices:
            ref = dict(model=model, voice=voice, **recording(f"ref{len(refs)}"))
            refs.append(ref)
            for arm in scorer.ARMS:
                for group, tones in scorer.GROUPS.items():
                    for tone in tones:
                        name = f"case{len(cases)}"
                        i = scorer.trial.ROSTER.index((model, voice))
                        line = scorer.trial.script(i, f"{arm}-{tone}")
                        context, direction = scorer.trial.NOTES[tone][:2]
                        cases.append(
                            dict(
                                id=name,
                                voice=voice,
                                model=model,
                                arm=arm,
                                group=group,
                                tone=tone,
                                reference=ref["file"],
                                reference_sha256=ref["sha256"],
                                line=" ".join(line),
                                context=context,
                                direction=direction,
                                baseline_reviews=reviews(tone),
                                reviews=reviews(tone),
                                **recording(name),
                            )
                        )
    calls = [dict(response_id=str(i), cost=0.02) for i in range(72)]
    return scorer, dict(cases=cases, references=refs, calls=calls)


def test_paired_scoring(panel):
    scorer, data = panel
    row = data["cases"][0]
    row["baseline_reviews"][1]["met"] = "unsure"
    result = scorer.summarize(data)
    arms = result["groups"]["broad"][row["model"]]
    old = arms["short"]["baseline"]
    assert old["n"] == 4 and old["passed"]["strict"] == 3
    assert old["passed"]["tone"] == 4 and old["uncertain_votes"]["met"] == 1
    assert arms["short"]["revised"]["passed"]["strict"] == 4
    assert arms["rich"]["baseline"]["passed"]["strict"] == 4
    assert result["groups"]["nuanced"][row["model"]]["rich"]["revised"]["n"] == 2
    assert result["generation_usd"] == pytest.approx(0.42)
    assert result["listening_usd"] == pytest.approx(1.44)
    assert old["latency_ms"] == 1250


@pytest.mark.parametrize(
    "field,value",
    [
        ("arm", "rich"),
        ("line", "Changed"),
        ("direction", "Changed"),
        ("reference", "other.wav"),
        ("sha256", "corrupt"),
    ],
)
def test_rejects_unpaired_media(panel, field, value):
    scorer, data = panel
    data["cases"][0][field] = value
    with pytest.raises(ValueError):
        scorer.summarize(data)


def test_requires_distinct_receipts(panel):
    scorer, data = panel
    data["calls"][-1] = data["calls"][0]
    with pytest.raises(ValueError, match="receipts"):
        scorer.summarize(data)


def test_pair_cannot_share_wrong_rotation(panel):
    scorer, data = panel
    for row in data["cases"]:
        if row["tone"] == "terrified":
            row["line"] = data["cases"][0]["line"]
    with pytest.raises(ValueError, match="rotation"):
        scorer.summarize(data)
