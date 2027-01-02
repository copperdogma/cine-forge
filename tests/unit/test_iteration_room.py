"""Narrow room mechanics using synthetic test-only WAVs. Never score these fixtures."""

import base64
import importlib
import io
import json
import wave
from collections import Counter
from pathlib import Path

import pytest
from pydantic import ValidationError

pytestmark = pytest.mark.unit


@pytest.fixture
def room(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("iteration_room")


def audio_value(value):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        w.writeframes(bytes([value, 0]) * 240)
    return b.getvalue() + b"PRIVATE SOURCE"


@pytest.fixture
def panel(tmp_path, room):
    rows = []
    for i in range(8):
        hashes = []
        name = f"secret-{i}"
        for j in range(3):
            path = tmp_path / f"{name}-{j}.wav"
            path.write_bytes(audio_value(i * 3 + j))
            hashes.append(room.digest(path.read_bytes()))
        rows.append(
            dict(
                id=name,
                brief="Test only",
                line=f"Mechanical {i}",
                hashes=hashes,
                selected=i % 3,
                reviews=["hidden evidence"],
            )
        )
    report = tmp_path / "source.json"
    report.write_text(json.dumps(dict(cases=rows)))
    return report


def test_rebuild_keeps_randomization_and_hides_key(room, panel, tmp_path):
    key = room.build(tmp_path, panel, tmp_path)
    assert room.build(tmp_path, panel, tmp_path) == key
    arms = key["cases"]
    assert Counter(a["pick"] for a in arms.values()) == dict(A=4, B=4)
    assert max(Counter(a["pick"] for a in arms.values() if a["selected"]).values()) == 3
    html = (tmp_path / "index.html").read_text()
    assert "hidden evidence" not in html and "secret-" not in html
    payload = json.JSONDecoder().raw_decode(html.split("const data=")[1])[0]
    for item in payload["items"]:
        arm = arms[item["id"]]
        assert set(item) == {"id", "line", "brief", "clips"}
        for side, value in item["clips"].items():
            raw = base64.b64decode(value.split(",")[1], validate=True)
            take = arm["selected"] if arm["pick"] == side else 0
            assert raw == audio_value(int(arm["id"][-1]) * 3 + take).removesuffix(b"PRIVATE SOURCE")
    (tmp_path / "secret-0-2.wav").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed audio"):
        room.build(tmp_path, panel, tmp_path)


def test_disallow_unfinished_reveal_or_stale_edits(room, panel, tmp_path):
    key = room.build(tmp_path, panel, tmp_path)
    old = room.current(tmp_path, key)
    old.ratings["1"] = room.Rating(direction="tie")
    with pytest.raises(ValueError, match="Rate every"):
        room.save(tmp_path, key, old, True)
    updated = room.save(tmp_path, key, old)
    with pytest.raises(ValueError, match="Stale"):
        room.save(tmp_path, key, old)
    updated.revealed_at = updated.revision
    with pytest.raises(ValueError, match="Stale"):
        room.save(tmp_path, key, updated)
    with pytest.raises(ValidationError):
        room.Rating(direction="neither")


def test_blind_score_is_preserved_after_corrections(room, panel, tmp_path):
    key = room.build(tmp_path, panel, tmp_path)
    state = room.current(tmp_path, key)
    changed = []
    for k, a in key["cases"].items():
        if a["selected"]:
            changed.append(k)
        state.ratings[k] = room.Rating(direction=a["pick"], acting="tie", overall="neither")
    k = changed[0]
    state = room.save(tmp_path, key, state, True)
    assert state.revealed_at == 1
    state.ratings[k].direction = "A" if state.ratings[k].direction == "B" else "B"
    state = room.save(tmp_path, key, state)
    results = room.summary(tmp_path, key, state)
    assert results["blind"]["counts"]["acting"]["ties"] == 5
    assert results["blind"]["counts"]["direction"]["wins"] == 5
    assert results["blind"]["counts"]["overall"]["neither"] == 5
    assert results["latest"]["counts"]["direction"]["wins"] == 4
    assert results["latest"]["counts"]["direction"]["losses"] == 1
    assert all(
        c["unchanged"] == 3 and sum(c.values()) == 8 for c in results["latest"]["counts"].values()
    )


def test_three_take_review_is_blind_and_preserves_unanimous_rejection(room, panel, tmp_path):
    arms = {str(i): dict(id=str(i), selected=i % 3, order=[2, 0, 1]) for i in range(4)}
    key = dict(panel="three", three=True, cases=arms)
    state = room.current(tmp_path, key)
    assert isinstance(state, room.ThreeSession)
    with pytest.raises(ValidationError):
        room.ThreeRating(overall="tie")
    for k in arms:
        state.ratings[k] = room.ThreeRating(overall="none")
    saved = room.save(tmp_path, key, state, True)
    saved.ratings["0"].overall = "B"
    saved.ratings["1"].overall = "A"
    updated = room.save(tmp_path, key, saved)
    scores = room.summary(tmp_path, key, updated)
    assert scores["blind"]["counts"]["rejected"] == 4
    assert scores["latest"]["counts"] == dict(matched=1, alternate=1, rejected=2)
