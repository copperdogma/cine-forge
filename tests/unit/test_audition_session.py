"""Offline checks for immutable director snapshots and blinded, paired retake scoring."""

import base64
import importlib
import json
import wave
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
from pydantic import ValidationError

pytestmark = pytest.mark.unit
SCRIPTS = Path(__file__).resolve().parents[2] / "benchmarks" / "scripts"
KEY = {"panel": "take-set", "cases": {"A": ["listener"], "B": []}}


@pytest.fixture
def session(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    return importlib.import_module("audition_session")


def test_stale_tab_cannot_replace_another_tabs_snapshot(session, tmp_path):
    first, stale = (session.current(tmp_path, KEY) for _ in range(2))
    assert first.current == "A" and first.revision == 0 and not first.ratings
    first.ratings["A"] = session.Rating(note="An unfinished thought")
    saved = session.save(tmp_path, KEY, first)
    stale.current = "B"
    with pytest.raises(ValueError, match="Session changed"):
        session.save(tmp_path, KEY, stale)
    assert session.current(tmp_path, KEY) == saved
    with pytest.raises(ValueError, match="Different panel"):
        session.current(tmp_path, dict(KEY, panel="other"))


def test_lost_publish_race_preserves_winner(session, tmp_path, monkeypatch):
    # A second process wins after the revision check, immediately before publication.
    draft = session.current(tmp_path, KEY)
    winner = session.Session(panel=KEY["panel"], current="B", ratings={}, revision=1)
    link = session.os.link

    def competing_write(temp, destination):
        destination.write_text(winner.model_dump_json())
        link(temp, destination)

    monkeypatch.setattr(session.os, "link", competing_write)
    with pytest.raises(FileExistsError):
        session.save(tmp_path, KEY, draft)
    assert session.current(tmp_path, KEY) == winner
    assert not list(tmp_path.glob(".pending-*"))


@pytest.mark.parametrize(
    "change",
    [
        {"decision": "fault"},
        {"note": "Different view"},
        {"emotion": "anger"},
        {"preference": 5},
        {"revealed": False},
    ],
)
def test_reveal_locks_only_blind_answers(session, tmp_path, change):
    draft = session.current(tmp_path, KEY)
    draft.ratings["A"] = session.Rating(
        decision="usable", preference=2, emotion="fear", note="Short breath", revealed=True
    )
    saved = session.save(tmp_path, KEY, draft)
    edited = saved.model_copy(deep=True)
    edited.ratings["A"] = edited.ratings["A"].model_copy(update=change)
    with pytest.raises(ValueError, match="immutable"):
        session.save(tmp_path, KEY, edited)
    with pytest.raises(ValueError, match="Missing ratings"):
        session.save(tmp_path, KEY, saved.model_copy(update={"ratings": {}}))
    review = session.current(tmp_path, KEY)
    review.ratings["A"].reviews["listener"] = session.Critique(verdict="partly", evidence="mixed")
    review.ratings["A"].outcome = "keep"
    review.ratings["A"].followup = "Keep the breath."
    assert session.save(tmp_path, KEY, review).revision == 2
    assert session.current(tmp_path, KEY).ratings == review.ratings
    first = session.Session.model_validate_json((tmp_path / "rating-00000001.json").read_bytes())
    assert first.ratings == draft.ratings


@pytest.mark.parametrize(
    "rating",
    [
        {"preference": 0},
        {"preference": 6},
        {"preference": True},
        {"preference": "2"},
        {"decision": "accept"},
        {"note": "x" * 3001},
        {"expected": "reject"},
        {"reviews": {"listener": {"verdict": "agree", "score": 2}}},
    ],
)
def test_strict_snapshot_shape(session, rating):
    data = dict(panel="take-set", current="A", ratings={"A": rating}, revision=0)
    with pytest.raises(ValidationError):
        session.Session.model_validate_json(json.dumps(data))


@pytest.mark.parametrize(
    "case,rating",
    [
        ("A", {"revealed": True}),
        ("A", {"outcome": "review"}),
        ("A", {"decision": "usable", "reviews": {"listener": {}}}),
        ("B", {"decision": "unsure", "revealed": True, "reviews": {"listener": {}}}),
        ("unknown", {}),
    ],
)
def test_invalid_review_order_or_membership_leaves_no_snapshot(session, tmp_path, case, rating):
    draft = session.current(tmp_path, KEY)
    draft.ratings[case] = session.Rating.model_validate(rating)
    with pytest.raises(ValueError):
        session.save(tmp_path, KEY, draft)
    assert not list(tmp_path.iterdir())


@pytest.fixture
def paired(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    script = importlib.import_module("outlier_eval")
    monkeypatch.setattr(script, "DEST", tmp_path)
    monkeypatch.setattr(script.listener, "require_env", lambda _: "offline")
    monkeypatch.setattr(httpx, "post", Mock(side_effect=AssertionError("No network")))
    return script


def test_paired_requests_blind_truth_and_bind_receipts_to_arm(paired, tmp_path, monkeypatch):
    files = [tmp_path / f"secret-actor-{i}.wav" for i in range(2)]
    for i, path in enumerate(files):
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 2, 8000, 0, "NONE", ""))
            out.writeframes(bytes([i, 0]) * 8000)
    brief = "Check the reading against the reference."
    rows = [
        dict(
            id=f"secret-{i}",
            files=files,
            brief=brief,
            truth="secret-edit",
            expected=answer,
            axis="secret-axis",
        )
        for i, answer in enumerate(("accept", "reject"))
    ]
    assert paired.compare(rows, live=False) == []
    httpx.post.assert_not_called()
    prompts = []

    def reply(url, **kwargs):
        body = kwargs["json"]
        assert "secret" not in json.dumps(body)
        text, *audio = body["contents"][0]["parts"]
        prompts.append(text["text"])
        assert [base64.b64decode(a["inlineData"]["data"]) for a in audio] == [
            f.read_bytes() for f in files
        ]
        verdict = {"decision": "unsure", "evidence": "The last word is faint."}
        raw = dict(
            modelVersion=paired.MODEL,
            responseId=f"response-{len(prompts)}",
            candidates=[
                {"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(verdict)}]}}
            ],
            usageMetadata={
                "promptTokenCount": 100,
                "candidatesTokenCount": 20,
                "totalTokenCount": 120,
            },
        )
        return httpx.Response(200, json=raw, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", reply)
    results = paired.compare(rows, live=True)
    assert prompts == [
        paired.PROMPTS[arm] + brief for arm in ("original", "outliers", "outliers", "original")
    ]
    assert paired.compare(rows, live=False) == results
    assert all("truth" not in r and "expected" not in r for r in results)
    original = tmp_path / f"{paired.MODEL}-secret-0-original.json"
    (tmp_path / f"{paired.MODEL}-secret-0-outliers.json").write_bytes(original.read_bytes())
    with pytest.raises(ValueError, match="Attempt mismatch"):
        paired.compare(rows, live=False)


@pytest.fixture
def panel(paired):
    frozen = json.loads((paired.FIX / "panel.json").read_text())
    assert frozen["prompts"] == paired.PROMPTS
    rows = frozen["cases"]
    attempts = [
        dict(
            id=r["id"],
            arm=arm,
            response_id=f"{arm}-{r['id']}",
            decision=r["expected"],
            seconds=i + 1,
            cost=0.01,
        )
        for arm in paired.PROMPTS
        for i, r in enumerate(rows)
    ]
    return rows, attempts


def test_matched_briefs_and_per_arm_accounting(paired, panel):
    rows, attempts = panel
    axes = {r["axis"] for r in rows}
    assert len(axes) == 6
    for axis in axes:
        pair = [r for r in rows if r["axis"] == axis]
        assert {r["expected"] for r in pair} == {"accept", "reject"}
        assert len({(r["brief"], r["inputs"][0]) for r in pair}) == 1
        assert len({r["inputs"][1] for r in pair}) == 2
    positives = [a for a in attempts if a["arm"] == "original" and a["decision"] == "accept"]
    negatives = [a for a in attempts if a["arm"] == "original" and a["decision"] == "reject"]
    positives[0]["decision"] = "reject"
    negatives[0]["decision"] = negatives[1]["decision"] = "accept"
    positives[1]["decision"] = "unsure"
    scores = paired.summarize(rows, attempts[::-1])
    assert scores["original"] == dict(
        false_accepts=2, false_rejects=1, unsure=1, correct=8, seconds=6.5, cost=pytest.approx(0.12)
    )
    assert scores["outliers"]["correct"] == 12


@pytest.mark.parametrize("missing", ["response_id", "id", "arm", "attempt"])
def test_requires_unique_responses_and_complete_pairs(paired, panel, missing):
    rows, attempts = panel
    if missing == "attempt":
        attempts.pop()
    elif missing == "arm":
        attempts[0]["arm"] = "outliers"
    else:
        attempts[0][missing] = attempts[1][missing]
    with pytest.raises(ValueError, match="Incomplete"):
        paired.summarize(rows, attempts)


def test_report_separates_taste_and_reason_quality_from_missed_faults(session):
    report = importlib.import_module("audition_report")
    rows = [
        dict(
            id=k,
            group="Performances",
            axis="acting",
            expected=None,
            reviews=[dict(id="judge", model="Model", arm="prompt", decision="accept")],
        )
        for k in ("a", "b", "c")
    ]
    data = session.Session(
        panel="p",
        revision=1,
        current="a",
        ratings={
            "a": session.Rating(
                decision="usable",
                preference=1,
                revealed=True,
                note="private",
                reviews={"judge": session.Critique(verdict="agree", evidence="mixed")},
            ),
            "b": session.Rating(decision="fault", revealed=True),
            "c": session.Rating(decision="fault", revealed=False),
        },
    )
    result = report.summarize(rows, data)
    assert result["counts"]["usable_personally_disliked"] == 1
    counts = result["by_listener"]["Performances / Model / prompt"]
    assert counts["compared"] == 2 and counts["missed_fault"] == 1
    assert counts["verdict_agree"] == counts["reason_mixed"] == 1
    assert "private" not in json.dumps(result)


def test_correction_updates_report_and_preserves_first_impression(session, tmp_path):
    report = importlib.import_module("audition_report")
    draft = session.current(tmp_path, KEY)
    draft.ratings["A"] = session.Rating(
        decision="usable",
        preference=4,
        revealed=True,
        outcome="reject",
        reviews={"listener": session.Critique(verdict="agree")},
    )
    first = session.save(tmp_path, KEY, draft)
    first.ratings["A"].correction = session.Correction(decision="fault", preference=1)
    session.save(tmp_path, KEY, first)
    saved = session.current(tmp_path, KEY)
    assert saved.ratings["A"].decision == "usable"
    assert saved.ratings["A"].reviews["listener"].verdict == "agree"
    rows = [
        dict(
            id="A",
            group="Generated",
            axis="acting",
            expected=None,
            reviews=[dict(id="listener", model="Model", arm="prompt", decision="accept")],
        )
    ]
    result = report.summarize(rows, saved)
    assert result["counts"]["final_reject"] == result["counts"]["fault"] == 1
    assert result["by_listener"]["Generated / Model / prompt"]["missed_fault"] == 1


def test_director_can_rate_before_reveal_and_correct_without_changing_first_call(session, tmp_path):
    report = importlib.import_module("audition_report")
    key = dict(KEY, blindFirst=True)
    blind = session.current(tmp_path, key)
    blind.ratings["A"] = session.Rating(decision="usable", blind_call="reject")
    saved = session.save(tmp_path, key, blind)
    rows = [
        dict(
            id="A",
            group="Test",
            axis="identity",
            expected="accept",
            reviews=[dict(id="listener", model="Neon", arm="direction", decision="reject")],
        )
    ]
    result = report.summarize(rows, saved)
    assert result["counts"]["final_reject"] == result["counts"]["usable"] == 1
    assert result["counts"]["director_disputes_key"] == 1
    arm = result["by_listener"]["identity / Neon / direction"]
    assert arm["matches_blind_call"] == 1 and arm["matches_rating"] == 0
    saved.ratings["A"].revealed = True
    revealed = session.save(tmp_path, key, saved)
    changed = revealed.model_copy(deep=True)
    changed.ratings["A"].blind_call = "keep"
    with pytest.raises(ValueError, match="immutable"):
        session.save(tmp_path, key, changed)
    revealed.ratings["A"].correction = session.Correction(decision="usable", blind_call="keep")
    corrected = session.save(tmp_path, key, revealed)
    assert corrected.ratings["A"].blind_call == "reject"
    result = report.summarize(rows, corrected)
    assert result["counts"]["final_keep"] == 1
    assert result["counts"]["director_disputes_key"] == 0
    arm = result["by_listener"]["identity / Neon / direction"]
    assert arm["matches_blind_call"] == 1 and arm["matches_latest_call"] == 0


def test_direction_reveal_requires_blind_call(session, tmp_path):
    key = dict(KEY, blindFirst=True)
    draft = session.current(tmp_path, key)
    draft.ratings["A"] = session.Rating(decision="usable", revealed=True)
    with pytest.raises(ValueError, match="Choose Keep or Reject"):
        session.save(tmp_path, key, draft)
    draft.ratings["A"].blind_call = "keep"
    draft.ratings["A"].outcome = "reject"
    with pytest.raises(ValueError, match="Use the blind call"):
        session.save(tmp_path, key, draft)


def test_direction_builder_checks_recordings_and_judges(session, tmp_path):
    builder = importlib.import_module("build_direction_room")
    for idx in range(2):
        (tmp_path / f"test-{idx}.wav").write_bytes(bytes([idx]))
    case = dict(
        id="test",
        line="Hello.",
        brief="Softer.",
        axis="level",
        truth="Edited",
        source="Smoke test",
        expected="accept",
        hashes=[builder.digest(bytes([i])) for i in range(2)],
    )
    panel = dict(cases=[case])
    answers = dict(
        results=[
            dict(id="test", model=model, decision="accept", evidence="Softer.")
            for model in builder.MODELS
        ]
    )
    (pair,) = builder.pairs(panel, answers, tmp_path)
    assert pair["brief"] == "Softer." and pair["judgeBrief"].endswith("Hello. Softer.")
    assert len(pair["reviews"]) == 2 and pair["group"] == "Direction"
    case["hashes"].reverse()
    with pytest.raises(ValueError, match="differs"):
        list(builder.pairs(panel, answers, tmp_path))
    answers["results"].append(answers["results"][0])
    with pytest.raises(ValueError, match="judgment"):
        list(builder.pairs(panel, answers, tmp_path))
