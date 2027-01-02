"""Offline contracts for the independent and comparative director passes."""

import importlib
import json
import random
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def room(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("solo_room")


def test_spaced_repeats_are_distinct_from_different_takes(room):
    module = importlib.import_module("solo_eval")
    for seed in range(200):
        plan = module.assign(list(range(8)), random.Random(seed))
        seen = {}
        prev = None
        for i, a in plan["solo"].items():
            token = a["scene"], a["take"]
            if token in seen:
                assert int(i) - seen[token] >= 11
            seen[token] = int(i)
            assert prev != a["scene"]
            prev = a["scene"]
        assert len(seen) == 24
        assert {c["scene"] for c in plan["compare"].values()} == set(range(8))
        assert all(sorted(c["order"]) == [0, 1, 2] for c in plan["compare"].values())


def test_rebuild_stable_without_key_leak(room, tmp_path):
    panel = room.build(tmp_path)
    key, _, pages = room.materialize(tmp_path)
    assert room.build(tmp_path) == panel == key["panel"]
    assert all(set(c) == {"line", "id", "brief", "clips"} for c in pages["solo"] + pages["compare"])
    solo = Counter(c["clips"]["A"] for c in pages["solo"])
    assert Counter(solo.values()) == {1: 20, 2: 4}
    assert set(solo) == {a for c in pages["compare"] for a in c["clips"].values()}
    key["order"]["solo"]["1"]["take"] += 1
    (tmp_path / "key.json").write_text(json.dumps(key))
    with pytest.raises(ValueError, match="drift"):
        room.build(tmp_path)


def test_freeze_solo_then_compare_and_preserve_changes(room, tmp_path):
    m = importlib.import_module("solo_eval")
    room.build(tmp_path)
    key, rows, _ = room.materialize(tmp_path)
    s = room.current(tmp_path, key)
    assert room.summary(tmp_path, key, rows, s) is None
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s, True)
    s.choices["1"] = m.Choice(pick="A")
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)
    s.choices = {}
    seen = set()
    for i, a in key["order"]["solo"].items():
        token = a["scene"], a["take"]
        s.ratings[i] = m.Rating(quality=3, action="try" if token in seen else "keep")
        seen.add(token)
    compare = room.save(tmp_path, key, s, True)
    assert compare.phase == "compare"
    with pytest.raises(ValueError):
        room.save(tmp_path, key, s)
    compare.ratings["1"].quality = 1
    with pytest.raises(ValueError):
        room.save(tmp_path, key, compare)
    compare.ratings["1"].quality = 3
    with pytest.raises(ValueError):
        room.save(tmp_path, key, compare, True)
    for i in key["order"]["compare"]:
        compare.choices[i] = m.Choice(pick="none")
    final = room.save(tmp_path, key, compare, True)
    final.ratings["1"].action = "reject"
    final.choices["1"].pick = "C"
    updated = room.save(tmp_path, key, final)
    results = room.summary(tmp_path, key, rows, updated)
    blind = results["blind"]
    assert blind["actions"] == {"keep": 24}
    assert blind["none_despite_usable"] == 8
    assert blind["repeats"] == blind["retry_at_same_quality"] == 4
    assert blind["threshold_crossings"] == blind["repeat_quality_changes"] == 0
    assert blind["total_takes"] == 24
    assert results["latest"]["actions"]["reject"] == 1
    assert results["latest"]["decisive"] == 1


def test_second_choice_can_be_usable_without_being_favourite(room, tmp_path):
    m = importlib.import_module("solo_eval")
    room.build(tmp_path)
    key, rows, _ = room.materialize(tmp_path)
    s = room.current(tmp_path, key)
    for i, a in key["order"]["solo"].items():
        action = "reject" if a["take"] == rows[a["scene"]]["selected"] else "try"
        s.ratings[i] = m.Rating(quality=3, action=action)
    for i in key["order"]["compare"]:
        s.choices[i] = m.Choice(pick="tie")
    result = m.score(s, key, rows)
    assert result["alternates"] == result["usable_scenes"] == 8
    assert result["selected_usable"] == result["decisive"] == 0
    assert result["ties"] == 8
    assert result["recognition"]["false_accepts"] >= 8


def test_paired_critics_use_identical_blind_ratings(room, tmp_path):
    m = importlib.import_module("solo_eval")
    room.build(tmp_path)
    key, rows, _ = room.materialize(tmp_path)
    s = room.current(tmp_path, key)
    for row in rows.values():
        row["baseline"] = [{"decision": "accept"} for _ in range(3)]
        row["reviews"] = [{"decision": d} for d in ("reject", "accept", "unsure")]
    for i, a in key["order"]["solo"].items():
        s.ratings[i] = m.Rating(quality=3, action="try" if a["take"] else "reject")
    for i in key["order"]["compare"]:
        s.choices[i] = m.Choice(pick="tie")
    assert room.summary(tmp_path, key, rows, s) is None
    result = room.scored(s, key, rows)
    assert result["baseline_recognition"] == {"matches": 16, "false_accepts": 8}
    assert result["recognition"] == {"matches": 16, "unsure": 8}


def test_short_quiet_clip_meets_original_loudness_tolerance(room, tmp_path):
    panel = importlib.import_module("direction_panel")
    source = Path(__file__).parents[2] / "benchmarks/fixtures/quiet078.wav"
    raw = panel.audio(source.read_bytes())
    dest = tmp_path / "quiet.wav"
    assert abs(panel.scale(raw, dest, -26) + 26) <= 0.2
    assert len(panel.audio(dest.read_bytes())) == len(raw)
