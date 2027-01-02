"""Frozen crossover and separation of historical disagreements."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def screen(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("listen080")


def test_both_dispositions_for_every_preset(screen):
    p = screen.panel
    roster = list(p.roster())
    assert len(roster) == 8
    assert len({name for name, _, _ in roster}) == 8
    for model, voices in p.VOICES.items():
        roles = [cast for _, m, cast in roster if m == model]
        assert roles == [voices, voices[::-1]]
        assert len(set(voices)) == 2
    assert len(set(line for line, _ in p.BEATS)) == 4
    assert "week later" in p.BEATS[-1][1]
    assert "a week apart" in screen.RULE


def test_selected_disagreements_and_both_consensus_controls(screen):
    rows = screen.prior_cases()
    assert len(rows) == 8
    votes = [tuple(r["personality"] for r in row["reviews"]) for row in rows]
    assert sum(a != b for a, b in votes) == 6
    assert ("accept", "accept") in votes and ("reject", "reject") in votes
    assert {r["group"] for r in rows} == {"calibration"}


def test_cross_profile_gate_checks_anchor_and_return(screen, monkeypatch):
    rows = [
        dict(
            model="test",
            voice="one",
            role=i,
            id=str(i),
            files=[f"{i}-{j}.wav" for j in range(4)],
            decision=dict(continuity=True, ready=True),
        )
        for i in range(2)
    ]

    def ask(judge, tag, files, *args):
        assert [f.name for f in files] == ["0-0.wav", "0-3.wav", "1-0.wav", "1-3.wav"]
        return dict(decision="accept" if judge == screen.listen.JUDGES[0] else "unsure")

    monkeypatch.setattr(screen.it, "ask", ask)
    r = screen.compare("test", "one", rows, False)
    assert not r["same"] and not r["crossover"] and not r["ready"]
    with pytest.raises(ValueError, match="Missing crossover"):
        screen.compare("test", "one", rows[:1], False)


def test_longer_audio_budget_is_opt_in(screen, monkeypatch):
    paths = [screen.panel.MEDIA / f"cast0-0-0-{i}.wav" for i in range(4)]
    api = screen.it.api
    with pytest.raises(ValueError, match="Outside fixture"):
        api.prepare(api.ASTRA, paths, "")
    monkeypatch.setattr(api, "FOUR_CLIP_SCENE", True)
    for model in screen.listen.JUDGES:
        _, _, cost, meta = api.prepare(model, paths, "")
        assert 0 < cost < 0.2
        assert len(meta["inputs"]) == 4
