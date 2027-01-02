"""Offline checks for the paired listener experiment. No private labels or live calls."""

import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def report(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("report_director_listening")


def test_director_decisions_are_separate_from_corrected_usability(report):
    ratings = {
        f"trial-{i}": SimpleNamespace(
            revealed=True, decision="unsure", outcome="reject", correction=None
        )
        for i in range(6)
    }
    ratings["trial-2"].correction = SimpleNamespace(decision="usable")
    session = SimpleNamespace(ratings=ratings, panel=report.PANEL, revision=578)
    with pytest.raises(ValueError, match="revision"):
        report.labels(session)
    session.revision = 579
    final, usable = report.labels(session)
    assert len(final) == 6 and final["trial-2"] == "reject"
    assert usable == {"trial-2": "accept"}
    ratings["trial-3"].revealed = False
    with pytest.raises(ValueError, match="Incomplete"):
        report.labels(session)


def test_abstention_never_counts_as_correct_or_rejection(report):
    truth = dict(a="reject", b="accept", c="accept", d="reject")
    items = {
        k: dict(decision=v)
        for k, v in zip("abcd", ["accept", "reject", "unsure", "reject"], strict=True)
    }
    assert report.stats(items, truth) == dict(
        n=4, matches=1, false_accepts=1, false_rejects=1, unsure=1
    )


def test_matrix_requires_exact_panel_and_one_unique_response_per_cell(report):
    key = report.FIX / "listening074-performance.json"
    data = json.loads((report.RESULTS / key.name).read_text())
    cases, arms = report.groups("performance", key, data)
    assert len(arms) == 4 and all(r["expected"] is None for r in cases.values())
    with pytest.raises(ValueError, match="Panel mismatch"):
        report.groups("performance", key, dict(data, panel="different"))
    with pytest.raises(ValueError, match="Incomplete"):
        report.groups("performance", key, dict(data, results=data["results"][:-1]))
    data["results"][1]["response_id"] = data["results"][0]["response_id"]
    with pytest.raises(ValueError, match="repeated"):
        report.groups("performance", key, data)


def test_arms_differ_only_in_instruction_text(report, monkeypatch):
    runner = importlib.import_module("director_listening")
    rows = runner.inputs("performance")
    key = json.loads((report.FIX / "listening074-performance.json").read_text())
    assert json.loads(json.dumps(runner.snapshot(rows))) == key
    for model in report.MODELS:
        bodies = []
        for prompt in report.PROMPTS.values():
            monkeypatch.setattr(runner.api, "RULE", prompt)
            row = rows[1]
            _, body, _, _ = runner.api.prepare(model, row["files"], row["brief"])
            parts = (
                body["contents"][0]["parts"] if "contents" in body else body["input"][0]["content"]
            )
            assert parts[0].pop("text") == prompt + row["brief"]
            assert len(parts) == 3
            bodies.append(body)
        assert bodies[0] == bodies[1]


def test_intensity_shortcut_separates_ties_and_wrong_direction(report, monkeypatch):
    delivery = importlib.import_module("heldout_delivery")
    monkeypatch.setattr(delivery, "loudness", float)
    rows = [
        dict(id=i, files=pair, expected="accept")
        for i, pair in enumerate([(-15, -20), (-20, -15), (-15, -15)])
    ]
    assert [r["matches"] for r in delivery.loudness_baseline(rows)] == [True, False, False]


def test_new_actor_panel_matches_voice_votes_and_excludes_pilot_speakers(report):
    humans = importlib.import_module("audio_humans")
    clips = json.loads((report.FIX / "delivery074-sources.json").read_text())["clips"]
    cases = json.loads((report.FIX / "listening074-transfer.json").read_text())["cases"]
    actors = {c["clip"].split("_")[0] for c in clips}
    assert len(actors) == 6 and actors.isdisjoint(c.split("_")[0] for c in humans.CLIPS)
    assert len(cases) == 6 and len(clips) == 12
    for row, a, b in zip(cases, clips[::2], clips[1::2], strict=True):
        assert row["hashes"] == [a["sha256"], b["sha256"]]
        assert a["clip"][:-2] == b["clip"][:-2]
        delta = b["intensity"]["meanEmoResp"] - a["intensity"]["meanEmoResp"]
        assert abs(delta) >= 17
        assert row["expected"] == ("accept" if delta < 0 else "reject")


def test_cross_task_response_is_never_a_scored_mismatch(report):
    key = report.FIX / "listening074-performance.json"
    data = json.loads((report.RESULTS / key.name).read_text())
    data["results"][0]["decision"] = "neutral"
    with pytest.raises(ValueError, match="outside requested task"):
        report.groups("performance", key, data)
