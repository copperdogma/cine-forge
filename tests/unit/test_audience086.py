"""Check recovery of the intended audience independently of human acceptability."""

import importlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def trial(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("audience086")


def test_quartets(trial):
    rows = []
    for i in range(3):
        assert len({trial.script(i, t)[0] for t in trial.PEOPLE}) == 1
        for target in trial.PEOPLE:
            vote = dict(choice=target, evidence="A specific cue")
            rows.append(
                dict(group=i, target=target, id=str(len(rows)), judges=dict(astra=vote, neon=vote))
            )
    rows[0]["judges"]["neon"] = dict(choice="unsure", evidence="Too close to tell")
    rows[1]["judges"]["astra"] = dict(choice="child", evidence="Vowel sounds")
    assert trial.score(rows) == dict(
        total=12,
        joint=10,
        disagree=2,
        astra=dict(matches=11, unsure=0),
        neon=dict(matches=11, unsure=1),
    )
    with pytest.raises(ValueError):
        trial.score(rows[:-1])
    rows[-1]["id"] = rows[0]["id"]
    with pytest.raises(ValueError):
        trial.score(rows)


@pytest.mark.parametrize("tag", ["086", "087"])
def test_frozen_reviews_and_media(trial, tag):
    scorer = importlib.import_module("score086")
    rows = scorer.read(trial.RESULTS / f"listen{tag}.json")
    report = scorer.read(trial.RESULTS / f"perform{tag}.json")
    fixture = scorer.read(trial.cast.FIX / f"perform{tag}.json")
    assert scorer.verify(rows, report, fixture, trial.cast.ROOT)["total"] == 12
    rows[0]["judges"]["astra"]["evidence"] = "A changed response"
    with pytest.raises(ValueError, match="Changed review"):
        scorer.verify(rows, report, fixture, trial.cast.ROOT)
    rows[0]["path"] = rows[1]["path"]
    with pytest.raises(ValueError, match="Changed assignment"):
        scorer.verify(rows, report, fixture, trial.cast.ROOT)


def test_screened_round_only_changes_dialogue(trial):
    scorer = importlib.import_module("score086")
    original, screened = (
        scorer.read(trial.cast.FIX / f"perform{tag}.json") for tag in ("086", "087")
    )
    old = original.pop("assignments")
    new = screened.pop("assignments")
    assert original == screened
    assert len(new) == 12
    assert len(set(trial.SCREENED_LINES)) == 3
    assert not set(trial.SCREENED_LINES).intersection(trial.LINES)
    for (i, _), (line, cue), (replacement, new_cue) in zip(
        original["order"], old, new, strict=True
    ):
        assert cue == new_cue
        assert line == trial.LINES[i]
        assert replacement == trial.SCREENED_LINES[i]


def test_repeated_words_excluded_without_using_judge_votes(trial):
    scorer = importlib.import_module("score086")
    rows = scorer.read(trial.RESULTS / "listen087.json")
    for row in rows:
        del row["judges"]
    clean = trial.clean_performances(rows)
    assert len(clean) == 9
    assert {(r["group"], r["target"]) for r in rows if r not in clean} == {
        (0, "employee"),
        (1, "employee"),
        (1, "parent"),
    }
    rows[0]["id"] = "different audio"
    with pytest.raises(ValueError, match="coverage"):
        trial.clean_performances(rows)
