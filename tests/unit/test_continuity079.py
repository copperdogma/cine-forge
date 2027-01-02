"""A great isolated delivery must never compensate for losing the character."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def listener(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("listen079")


def votes(listener):
    return [
        dict(
            model=m,
            voice="accept",
            personality="accept",
            profile="reserved",
            acting="accept",
            integrity="accept",
        )
        for m in listener.JUDGES
    ]


@pytest.mark.parametrize("axis", ["voice", "personality"])
@pytest.mark.parametrize("answer", ["reject", "unsure"])
def test_critical_axes_are_noncompensatory(listener, axis, answer):
    pair = votes(listener)
    assert listener.decision(pair, 0)["ready"]
    pair[0][axis] = answer
    result = listener.decision(pair, 0)
    assert result["acting"] and not result["continuity"] and not result["ready"]


def test_wrong_personality_even_if_stable(listener):
    result = listener.decision(votes(listener), 1)
    assert result["voice"] and result["personality"] and not result["fit"]
    assert not result["continuity"] and not result["ready"]


def test_technical_failure_cannot_be_hidden(listener):
    pair = votes(listener)
    pair[1]["integrity"] = "reject"
    result = listener.decision(pair, 0)
    assert result["continuity"] and not result["ready"]


def test_one_judge_cannot_clear_a_role(listener):
    pair = votes(listener)
    with pytest.raises(ValueError):
        listener.decision(pair[:1], 0)
    with pytest.raises(ValueError):
        listener.decision([pair[0], pair[0]], 0)


def test_return_to_anchor_is_separate_request(listener):
    assert listener.cast.BEATS[0] == listener.cast.BEATS[-1]
    for model, voices in listener.CANDIDATES.items():
        assert len(set(voices)) == 2
        assert len(set(listener.clips(model, 0) + listener.clips(model, 1))) == 8


def test_future_panel_freezes_the_eight_inputs(listener, tmp_path, monkeypatch):
    import json
    import shutil

    panel = importlib.import_module("continuity_panel")
    source = dict(
        model="fixture",
        voices=["one", "two"],
        request_ids=[str(i) for i in range(8)],
        generation_cost_usd=0.01,
        generation_config="Mechanical smoke test only",
    )
    (tmp_path / "source.json").write_text(json.dumps(source))
    for role in range(2):
        for j, path in enumerate(listener.clips(listener.cast.GOOGLE, role)):
            shutil.copyfile(path, tmp_path / f"{role}-{j}.wav")

    def simulate(tag, files, live):
        assert len(files) == 4 and not live
        pair = votes(listener)
        if tag.endswith("1"):
            for item in pair:
                item["profile"] = "open"
        return pair

    monkeypatch.setattr(listener, "review", simulate)
    assert panel.run(tmp_path, False)["ready"]
    shutil.copyfile(tmp_path / "1-1.wav", tmp_path / "0-1.wav")
    with pytest.raises(ValueError, match="Panel changed"):
        panel.prepare(tmp_path)
