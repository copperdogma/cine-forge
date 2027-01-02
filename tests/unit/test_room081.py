"""Mechanical fixtures for the two-pass audition. No provider calls or quality claims."""

import importlib
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def room(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("room081")


@pytest.fixture
def report(room, tmp_path):
    files = sorted((room.ROOT / "benchmarks/fixtures/cast079").glob("*.wav"))
    labels = {tone: tone.title() for tone in ("bored", "afraid", "flat", "other", "unclear")}
    cases = []
    for i, tone in enumerate(("bored", "afraid")):
        votes = [
            dict(model="one", tone=tone, acting="accept", voice="reject", met="unsure"),
            dict(model="two", tone="flat", acting="reject", voice="accept", met="accept"),
        ]
        cases.append(
            dict(
                id=f"private-{i}",
                model="generator",
                voice="actor",
                group=("broad", "nuanced")[i],
                line="The script",
                direction=f"Play it {tone}",
                context="The situation",
                tone=tone,
                file=str(files[i].relative_to(room.ROOT)),
                sha256=room.digest(files[i].read_bytes()),
                reference=str(files[2].relative_to(room.ROOT)),
                reference_sha256=room.digest(files[2].read_bytes()),
                reviews=[dict(**v, evidence="Guided", blind_evidence="Initial") for v in votes],
            )
        )
    path = tmp_path / "mock.json"
    path.write_text(json.dumps(dict(labels=labels, cases=cases, controls=[{"hidden": True}])))
    return path


def test_private_panel_and_pinned_content(tmp_path, room, report):
    panel = room.build(tmp_path, report)
    key, details, pages = room.materialize(tmp_path, report)
    assert room.build(tmp_path, report) == panel == key["panel"]
    assert len(pages["blind"]) == len(pages["guided"]) == 2
    for item in pages["guided"]:
        assert set(item) == {"id", "clip", "line", "direction", "context", "baseline"}
        blind_id = details[item["id"]]["blind_id"]
        assert blind_id != item["id"]
        blind = pages["blind"][int(blind_id) - 1]
        assert blind == {"id": blind_id, "clip": item["clip"], "line": item["line"]}
        assert blind["clip"] != item["baseline"]
    report.write_text(report.read_text().replace("The script", "New script"))
    with pytest.raises(ValueError, match="drift"):
        room.build(tmp_path, report)


def test_no_stale_incomplete_or_out_of_phase_updates(tmp_path, room, report):
    room.build(tmp_path, report)
    key, details, _ = room.materialize(tmp_path, report)
    s = room.current(tmp_path, key)
    assert room.summary(tmp_path, key, details, s) is None
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s, advance=True)
    s.guided["1"] = room.Guided(action="try")
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)
    s.guided.clear()
    s.ratings["1"] = room.Impression(tone="unknown")
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)
    s.ratings["1"] = room.Impression(note="Draft")
    saved = room.save(tmp_path, key, s)
    assert room.current(tmp_path, key) == saved
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)


def test_blind_agreement_and_target_recognition_are_independent(tmp_path, room, report):
    room.build(tmp_path, report)
    key, details, _ = room.materialize(tmp_path, report)
    s = room.current(tmp_path, key)
    for d in details.values():
        s.ratings[d["blind_id"]] = room.Impression(
            tone="flat" if d["group"] == "broad" else "unclear", acting="reject", note="Draft"
        )
    s = room.save(tmp_path, key, s, advance=True)
    assert s.phase == "guided"
    assert room.summary(tmp_path, key, details, s) is None
    s.ratings["1"].note = "Changed"
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)
    s = room.current(tmp_path, key)
    for i in details:
        s.guided[i] = room.Guided(voice="accept", direction="reject", action="try")
    s = room.save(tmp_path, key, s, advance=True)
    assert s.phase == "revealed"
    original = room.summary(tmp_path, key, details, s)["blind"]
    assert original["broad"]["one"]["acting"]["false_accepts"] == 1
    assert original["broad"]["one"]["voice"]["false_rejects"] == 1
    assert original["broad"]["one"]["direction"]["model_unsure"] == 1
    assert original["broad"]["one"]["tone"]["wrong_tone"] == 1
    assert original["broad"]["two"]["tone"]["matches"] == 1
    assert original["nuanced"]["one"]["tone"]["human_unsure"] == 1
    assert original["nuanced"]["one"]["tone"]["total"] == 0
    assert original["requested"]["broad"]["director"]["identified"] == 0
    assert original["requested"]["broad"]["one"]["identified"] == 1
    assert original["actions"]["broad"]["try"] == 1
    for val in s.ratings.values():
        val.tone = "other"
    s.guided["1"].action = "keep"
    edited = room.save(tmp_path, key, s)
    results = room.summary(tmp_path, key, details, edited)
    assert results["blind_revision"] == s.revision
    assert results["blind"] == original
    assert results["latest"]["requested"]["nuanced"]["director"]["other"] == 1
    assert results["latest"]["nuanced"]["one"]["tone"]["total"] == 1
