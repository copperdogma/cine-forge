"""Fresh-pair contract, independent of provider access and private ratings."""

import importlib
import json
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def report(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("report_direction")


@pytest.fixture
def panel(report):
    return json.loads(report.PANEL.read_text())


def test_axis_and_loudness_balance(panel):
    rows = panel["cases"]
    assert len({c["id"] for c in rows}) == 24
    for axis, n in (("identity", 4), ("timing", 2), ("intensity", 2)):
        part = [c for c in rows if c["axis"] == axis]
        assert Counter(c["expected"] for c in part) == dict(accept=n, reject=n)
    intensity = [c for c in rows if c["axis"] == "intensity"]
    assert sum(c["lufs"][0] == c["lufs"][1] for c in intensity) == 2
    for c in rows:
        a, b = c["lufs"]
        if a != b:
            assert c["axis"] == "intensity" and abs(a - b) == 5
            assert c["expected"] == ("reject" if b < a else "accept")
    generated = [c for c in rows if c["axis"] == "acting"]
    assert len(generated) == 8
    assert all(c["expected"] is None for c in generated)
    for line in {c["line"] for c in generated}:
        a, b = [c for c in generated if c["line"] == line]
        assert a["brief"] == b["brief"] and a["hashes"][0] == b["hashes"][0]
        assert a["hashes"][1] != b["hashes"][1] and a["take"][1] != b["take"][1]


def test_original_actor_key_and_intensity_votes(report, panel):
    sources = json.loads(report.PANEL.with_name("sources075.json").read_text())
    names = sources["pairs"]
    assert len({n[:4] for pair in names for n in pair}) == 20
    pilot = importlib.import_module("audio_humans")
    previous = importlib.import_module("heldout_delivery")
    seen = {s[:4] for s in pilot.CLIPS} | {s[:4] for s, _ in previous.CLIPS}
    for c in panel["cases"]:
        if c["axis"] not in ("identity", "intensity"):
            continue
        a, b = c["truth"].removeprefix("CREMA-D ").split(" / ")
        assert {a[:4], b[:4]}.isdisjoint(seen)
        assert a.split("_")[1] == b.split("_")[1]
        if c["axis"] == "identity":
            assert (a[:4] == b[:4]) == (c["expected"] == "accept")
        else:
            for field in ("meanEmoResp", "meanEmoRespNorm"):
                diff = float(sources["voice_votes"][a][field]) - float(
                    sources["voice_votes"][b][field]
                )
                assert abs(diff) >= 17 and (diff > 0) == (c["expected"] == "accept")


@pytest.fixture
def results(report, panel):
    return dict(
        results=[
            dict(
                id=c["id"],
                axis=c["axis"],
                model=m,
                decision=c["expected"] or "accept",
                response_id=m + c["id"],
                evidence="Mechanical test only",
                seconds=1,
                cost=0.001,
            )
            for c in panel["cases"]
            for m in report.MODELS
        ]
    )


@pytest.mark.parametrize("failure", ["missing", "repeated", "wrong", "leak"])
def test_invalid_run_fails_closed(report, panel, results, failure):
    rows = results["results"]
    if failure == "missing":
        rows.pop()
    elif failure == "repeated":
        rows[-1]["response_id"] = rows[0]["response_id"]
    elif failure == "wrong":
        rows[1]["model"] = "other"
    else:
        next(c for c in panel["cases"] if c["axis"] == "acting")["expected"] = "accept"
    with pytest.raises(ValueError):
        report.verify(panel, results)


def test_corrections_do_not_change_key_or_erase_unsure(report, panel, results):
    session = importlib.import_module("audition_session")
    cases, groups = report.verify(panel, results)
    a, b = [k for k, v in cases.items() if v["axis"] == "acting"][:2]
    state = session.Session(
        panel="test",
        revision=1,
        current=b,
        ratings={
            a: session.Rating(
                decision="usable",
                blind_call="reject",
                revealed=True,
                correction=session.Correction(decision="unsure", blind_call="keep"),
            ),
            b: session.Rating(decision="usable", blind_call="reject"),
        },
    )
    for r in report.summarize(cases, groups, state):
        acting = r["scores"]["acting"]
        assert acting["reference"] is None
        assert acting["director_quality"]["n"] == 1
        assert acting["director_call"]["n"] == 2 and acting["director_call"]["matches"] == 1


def test_retained_speech_and_listener_provenance(report):
    data = json.loads(report.RESULT.read_text())
    assert report.digest(report.PANEL.read_bytes()) == data["panel"]
    assert len(data["generations"]) == 12
    assert len({g["sha256"] for g in data["generations"]}) == 12
    for g in data["generations"]:
        path = report.PANEL.parent / "direction075" / f"{g['line']}-{g['take']}.wav"
        assert report.digest(path.read_bytes()) == g["sha256"]
        assert bool(g["response_id"]) == (g["model"] == "gpt-audio-1.5")
    assert len({r["response_id"] for r in data["results"]}) == 48
    assert 0 < sum(row["cost"] for row in data["generations"] + data["results"]) <= 5
    for r in report.score():
        assert r["scores"]["acting"]["reference"] is None
        assert r["scores"]["identity"]["reference"]["n"] == 8
