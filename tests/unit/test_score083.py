"""Cue-placement mechanics on fake WAV bytes, without provider calls or ratings."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def panel(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    scorer = importlib.import_module("score083")
    monkeypatch.setattr(scorer, "ROOT", tmp_path)
    monkeypatch.setattr(scorer, "MEDIA", tmp_path)
    t = scorer.trial

    def recording(stem):
        path = tmp_path / (stem + ".wav")
        path.write_bytes(stem.encode())
        return dict(
            file=path.name,
            sha256=t.panel.it.api.digest(path.read_bytes()),
            generation=dict(cost=0.01, seconds=1.25),
        )

    cases, refs = [], []
    for i, (model, voice) in enumerate(t.ROSTER):
        ref = dict(model=model, voice=voice, **recording(t.old.stem(i, "neutral")))
        refs.append(ref)
        for arm in t.ARMS:
            for scene, (tone, context, direction, start, end) in t.SCENES.items():
                name = t.old.stem(i, f"{arm}-{scene}")
                reviews = [
                    dict(
                        model=j,
                        tones={"warm": "strong", tone: "subtle"},
                        acting="accept",
                        met="accept",
                        integrity="accept",
                        voice="accept",
                        drift="reject",
                    )
                    for j in scorer.JUDGES
                ]
                cases.append(
                    dict(
                        id=name,
                        scene=scene,
                        model=model,
                        voice=voice,
                        arm=arm,
                        tone=tone,
                        group=scorer.GROUPS[tone],
                        context=context,
                        direction=direction,
                        line=f"{start} {end}",
                        reference=ref["file"],
                        reference_sha256=ref["sha256"],
                        reviews=reviews,
                        **recording(name),
                    )
                )
    calls = [dict(response_id=str(i), cost=0.02) for i in range(64)]
    return scorer, dict(labels=t.LABELS, cases=cases, references=refs, calls=calls)


def test_pair_within_judge_and_voice(panel):
    scorer, data = panel
    model, voice = scorer.trial.ROSTER[1]
    a, b = scorer.JUDGES
    for row in data["cases"]:
        if (row["model"], row["voice"], row["scene"]) == (model, voice, "station"):
            first, second = row["reviews"]
            if row["arm"] == "middle":
                first["drift"] = "accept"
                second["drift"] = "unsure"
            else:
                second["drift"] = "accept"
    data["cases"].reverse()
    result = scorer.summarize(data)
    rich = result["groups"]["broad"][model]["middle"]
    assert rich["n"] == 4
    assert rich["passed"]["voice"] == 4
    assert rich["passed"]["joint"] == rich["passed"]["no_drift"] == 3
    assert rich["uncertain_votes"]["no_drift"] == 1
    changes = result["drift_transitions"]
    assert changes[a][model][voice] == {"stable→stable": 3, "stable→drift": 1}
    assert changes[b][model][voice] == {"stable→stable": 3, "drift→unsure": 1}
    assert changes[a][model]["sarah"] == {"stable→stable": 4}
    assert rich["latency_ms"] == 1250
    assert rich["cost_usd"] == pytest.approx(0.01)
    assert result["generation_usd"] == pytest.approx(0.36)
    assert result["listening_usd"] == pytest.approx(1.28)


def test_tones_diagnostic_only(panel):
    scorer, data = panel
    row = data["cases"][0]
    row["reviews"][0]["tones"] = {"unclear": None}
    row["reviews"][1]["tones"] = {"flat": None}
    group = scorer.summarize(data)["groups"][row["group"]][row["model"]][row["arm"]]
    assert group["passed"]["joint"] == 4
    a, b = scorer.JUDGES
    assert group["target_intensity"][a] == {"subtle": 3, "unclear": 1}
    assert group["target_intensity"][b] == {"subtle": 3, "absent": 1}


@pytest.mark.parametrize(
    "tones",
    [
        {},
        {"bad": "subtle"},
        {"warm": None},
        {"warm": "loud"},
        {"warm": "strong", "flat": None},
        {"unclear": "moderate"},
    ],
)
def test_invalid_emotions(panel, tones):
    scorer, data = panel
    data["cases"][0]["reviews"][0]["tones"] = tones
    with pytest.raises(ValueError):
        scorer.summarize(data)


@pytest.mark.parametrize("field", ["reference", "sha256", "line", "id", "direction", "arm"])
def test_unbalanced_panel(panel, field):
    scorer, data = panel
    data["cases"][0][field] = "wrong"
    with pytest.raises(ValueError):
        scorer.summarize(data)


def test_duplicate_calls(panel):
    scorer, data = panel
    data["calls"][-1] = data["calls"][0]
    with pytest.raises(ValueError, match="receipts"):
        scorer.summarize(data)


def test_duplicate_judge(panel):
    scorer, data = panel
    row = data["cases"][0]
    row["reviews"][1] = row["reviews"][0]
    with pytest.raises(ValueError, match="listeners"):
        scorer.summarize(data)
