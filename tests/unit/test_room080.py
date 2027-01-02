"""Narrow mechanical smoke data for local audition storage and calibration math."""

import importlib
import json
import random
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def room(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("room080")


@pytest.fixture
def report(room, tmp_path):
    files = sorted((room.ROOT / "benchmarks/fixtures/cast079").glob("*.wav"))[:4]
    assert len(files) == 4
    cases = []
    for i in range(3):
        votes = [
            dict(
                model="first",
                voice="accept",
                personality="reject",
                profile="reserved",
                acting="unsure",
                integrity="accept",
                evidence="Listener note",
            ),
            dict(
                model="second",
                voice="reject",
                personality="accept",
                profile="open",
                acting="accept",
                integrity="unsure",
                evidence="Other note",
            ),
        ]
        cases.append(
            dict(
                id=f"hidden-{i}",
                group=("fresh" if i < 2 else "calibration"),
                voice=f"actor-{i}",
                model="generator",
                role=i % 2,
                reviews=votes,
                lines=["Script"] * 4,
                beats=["Direction"] * 4,
                files=[str(f.relative_to(room.ROOT)) for f in files],
                hashes=[room.digest(f.read_bytes()) for f in files],
            )
        )
    path = tmp_path / "mock.json"
    path.write_text(json.dumps(dict(cases=cases)))
    return path


def rated(room, home, key):
    session = room.current(home, key)
    for k in key["order"]:
        session.ratings[k] = room.Rating(
            voice="reject",
            personality="accept",
            profile="reserved",
            acting="accept",
            integrity="unsure",
            action="try",
            note="Private note",
        )
    return session


def test_assign_spreads_shared_voices_across_variants(room):
    rows = {i: dict(voice=str(i % 4), model=str(i // 4)) for i in range(16)}
    order = room.assign(rows, random.Random(50))
    assert set(order.values()) == rows.keys()
    for i, j in zip(order.values(), list(order.values())[1:], strict=False):
        assert rows[i]["voice"] != rows[j]["voice"]


def test_panel_binding_and_blind_payload(room, report, tmp_path):
    panel = room.build(tmp_path, report)
    key, details, items = room.materialize(tmp_path, report)
    assert panel == key["panel"] == room.build(tmp_path, report)
    assert set(details) == set(key["order"]) == {"1", "2", "3"}
    assert all(set(i) == {"id", "lines", "beats", "clips"} for i in items)
    assert all(c.startswith("data:audio/wav;base64,") for i in items for c in i["clips"])
    raw = json.loads(report.read_text())
    raw["cases"][0]["voice"] = "Changed"
    report.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="drift"):
        room.materialize(tmp_path, report)


def test_reject_changed_recording_or_duplicate_listener(room, report, tmp_path):
    raw = json.loads(report.read_text())
    row = raw["cases"][0]
    row["reviews"][1]["model"] = "first"
    report.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="independent"):
        room.build(tmp_path, report)
    row["hashes"][0] = "mismatch"
    report.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="audio"):
        room.build(tmp_path, report)
    assert not (tmp_path / "key.json").exists()


def test_calibration_keeps_groups_and_abstentions_separate(room, report, tmp_path):
    key, details, _ = room.materialize(tmp_path, report)
    session = rated(room, tmp_path, key)
    i = next(i for i, d in details.items() if d["group"] == "calibration")
    session.ratings[i].profile = "unclear"
    result = room.score(session, key, details)
    first, second = result["fresh"]["first"], result["fresh"]["second"]
    assert first["voice"]["false_accepts"] == first["personality"]["false_rejects"] == 2
    assert first["acting"]["model_unsure"] == first["acting"]["total"] == 2
    assert second["integrity"]["total"] == second["integrity"]["model_unsure"] == 0
    assert second["integrity"]["human_unsure"] == 2
    assert second["profile"]["wrong_profile"] == second["voice"]["matches"] == 2
    assert result["calibration"]["first"]["profile"]["total"] == 0
    assert result["calibration"]["first"]["voice"]["false_accepts"] == 1
    assert result["actions"]["fresh"]["try"] == 2
    assert "Private note" not in json.dumps(result)


def test_blind_snapshot_and_revisions(room, report, tmp_path):
    room.build(tmp_path, report)
    key, details, _ = room.materialize(tmp_path, report)
    s = room.current(tmp_path, key)
    s.ratings["1"] = room.Rating(action="try")
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s, True)
    room.save(tmp_path, key, s)
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)
    complete = room.save(tmp_path, key, rated(room, tmp_path, key))
    assert room.summary(tmp_path, key, details, complete) is None
    reveal = room.save(tmp_path, key, complete, True)
    with pytest.raises(ValueError):
        room.save(tmp_path, key, reveal, True)
    reveal.ratings["1"].voice = None
    with pytest.raises(ValueError):
        room.save(tmp_path, key, reveal)
    reveal.ratings["1"].voice = "accept"
    correction = room.save(tmp_path, key, reveal)
    result = room.summary(tmp_path, key, details, correction)
    group = details["1"]["group"]
    assert result["blind_revision"] == reveal.revision
    assert result["blind"][group]["first"]["voice"]["matches"] == 0
    assert result["latest"][group]["first"]["voice"]["matches"] == 1
    assert "Private note" not in json.dumps(result)
