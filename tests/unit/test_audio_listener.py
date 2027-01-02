"""Offline wire, blinding and accounting checks. No model quality scores."""

import base64
import importlib
import json
import sys
import wave
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest

pytestmark = pytest.mark.unit
SCRIPTS = Path(__file__).resolve().parents[2] / "benchmarks" / "scripts"
CHAT = "gpt-audio-1.5"
GEMINI = "gemini-4-carbon"
DECISION = {"decision": "reject", "evidence": "There is no audible speech."}


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    # The CLI imports adjacent modules by script name.
    monkeypatch.syspath_prepend(str(SCRIPTS))
    benchmark = importlib.import_module("audio_benchmark")
    listener = importlib.import_module("audio_listener")
    monkeypatch.setattr(listener, "OUT", tmp_path)
    monkeypatch.setattr(benchmark, "OUT", tmp_path)
    monkeypatch.setattr(listener, "require_env", lambda _: "FAKE_KEY")
    monkeypatch.setattr(httpx, "post", Mock(side_effect=AssertionError("No network")))
    return benchmark, listener


def _wav(path, seconds=1, sample=0):
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, 8000, 0, "NONE", ""))
        out.writeframes(bytes([sample, 0]) * 8000 * seconds)
    return path


def _reply(model):
    text = json.dumps(DECISION)
    if model == GEMINI:
        return {
            "modelVersion": model,
            "responseId": "result-1",
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {
                        "parts": [{"thought": True, "text": "private reasoning"}, {"text": text}]
                    },
                }
            ],
            "usageMetadata": {
                "promptTokenCount": 100,
                "candidatesTokenCount": 20,
                "thoughtsTokenCount": 10,
                "totalTokenCount": 130,
            },
        }
    if model == CHAT:
        return {
            "model": model,
            "id": "result-2",
            "choices": [{"finish_reason": "stop", "message": {"content": text}}],
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 20,
                "total_tokens": 120,
                "prompt_tokens_details": {"audio_tokens": 80},
            },
        }
    return {
        "model": model,
        "id": "result-3",
        "status": "completed",
        "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
        "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
    }


def _http(data):
    return httpx.Response(200, json=data, request=httpx.Request("POST", "https://example.invalid"))


@pytest.mark.parametrize("target, microdollars", [("astra", 1600), (CHAT, 2810), (GEMINI, 1000)])
def test_request_blinding_order_and_usage_settlement(
    pilot, monkeypatch, tmp_path, target, microdollars
):
    benchmark, listener = pilot
    model = listener.ASTRA if target == "astra" else target
    path = tmp_path / f"{model}-secret-actor.json"
    files = [_wav(tmp_path / f"secret-actor-{i}.wav", sample=i) for i in (1, 2)]
    brief = "Compare these two recordings in order."
    row = dict(
        id="secret-actor",
        axis="secret-axis",
        files=files,
        brief=brief,
        expected="hidden-answer",
        voice_votes="hidden-votes",
    )
    _wav(tmp_path / "probe.wav")
    requests = []

    def post(url, *, headers, json, timeout):
        requests.append(json)
        if len(requests) == 3:
            # Reservation must exist before transport, with no result yet.
            assert path.exists() and '"reserved"' in path.read_text()
            assert '"verdict"' not in path.read_text()
        return _http(_reply(model))

    monkeypatch.setattr(httpx, "post", post)
    assert not benchmark.run([row], model, paid=True)["complete"]
    assert len(requests) == 3  # Native and parity silence probes, then the real case.
    body = requests[-1]
    wire = json.dumps(body)
    for secret in ("secret-actor", "secret-axis", "hidden-answer", "hidden-votes", "FAKE_KEY"):
        assert secret not in wire
    if model == GEMINI:
        first, *parts = body["contents"][0]["parts"]
        audio = [p["inlineData"]["data"] for p in parts]
    elif model == CHAT:
        first, *parts = body["messages"][0]["content"]
        audio = [p["input_audio"]["data"] for p in parts]
    else:
        first, *parts = body["input"][0]["content"]
        audio = [p["audio_url"].split(",", 1)[1] for p in parts]
    assert first["text"] == listener.RULE + brief
    assert [base64.b64decode(b) for b in audio] == [f.read_bytes() for f in files]
    record = json.loads(path.read_text())
    assert "FAKE_KEY" not in path.read_text()
    assert record["request_hash"] == listener.digest(wire.encode())
    assert record["inputs"] == [listener.digest(f.read_bytes()) for f in files]
    assert record["verdict"] == DECISION and record["raw"] == _reply(model)
    assert record["exposure"] == pytest.approx(microdollars / 1e6)
    assert 0 < record["exposure"] < record["reserved"]
    benchmark.run([row], model, paid=True)
    assert len(requests) == 3
    with pytest.raises(ValueError, match="Attempt mismatch"):
        benchmark.run([dict(row, brief="A different brief.")], model, paid=False)


@pytest.mark.parametrize(
    "target,path,replacement",
    [
        ("astra", ("model",), "wrong"),
        ("astra", ("status",), "incomplete"),
        ("astra", ("error",), {"message": "failed"}),
        ("astra", ("output",), []),
        ("astra", ("usage", "input_tokens"), True),
        (CHAT, ("id",), ""),
        (CHAT, ("choices", 0, "finish_reason"), "length"),
        (CHAT, ("usage", "total_tokens"), 119),
        (CHAT, ("usage", "prompt_tokens_details", "audio_tokens"), True),
        (CHAT, ("usage", "prompt_tokens_details", "audio_tokens"), 0),
        (CHAT, ("usage", "prompt_tokens_details", "audio_tokens"), 101),
        (CHAT, ("choices", 0, "message", "content"), "not JSON"),
        (CHAT, ("choices", 0, "message", "content"), json.dumps(dict(DECISION, guess=True))),
        (CHAT, ("choices", 0, "message", "content"), json.dumps(dict(DECISION, evidence=""))),
        (GEMINI, ("responseId",), ""),
        (GEMINI, ("continuationToken",), "pending"),
        (GEMINI, ("candidates", 0, "finishReason"), "MAX_TOKENS"),
        (GEMINI, ("usageMetadata", "totalTokenCount"), 120),
        (GEMINI, ("candidates", 0, "content", "parts"), [{"thought": True, "text": "no"}]),
    ],
)
def test_incomplete_malformed_or_misbilled_response_rejected(pilot, target, path, replacement):
    _, listener = pilot
    model = listener.ASTRA if target == "astra" else target
    envelope = _reply(model)
    owner = envelope
    for name in path[:-1]:
        owner = owner[name]
    owner[path[-1]] = replacement
    with pytest.raises(ValueError):
        listener.parse(model, envelope)


@pytest.mark.parametrize("failure", ["timeout", "malformed", "excess"])
def test_failure_keeps_entire_reservation_and_never_retries(pilot, monkeypatch, tmp_path, failure):
    _, listener = pilot
    clip = _wav(tmp_path / "clip.wav")
    data = _reply(CHAT)
    if failure == "malformed":
        data["choices"] = []
    if failure == "excess":
        data["usage"].update(completion_tokens=100000, total_tokens=100100)
    request = Mock(return_value=_http(data))
    if failure == "timeout":
        request.side_effect = httpx.TimeoutException("offline")
    monkeypatch.setattr(httpx, "post", request)
    with pytest.raises((ValueError, RuntimeError, httpx.TimeoutException)):
        listener.listen(CHAT, "attempt", [clip], "Test")
    path = tmp_path / f"{CHAT}-attempt.json"
    record = json.loads(path.read_text())
    assert record["reserved"] == record["exposure"] == (4096 * 32 + 512 * 10) / 1e6
    assert "verdict" not in record
    with pytest.raises(FileExistsError):
        listener.listen(CHAT, "attempt", [clip], "Test")
    with pytest.raises(RuntimeError, match="budget"):
        listener.reserve("unaffordable", 4.9, {})
    assert not (tmp_path / "unaffordable.json").exists()
    request.assert_called_once()


def test_preflight_rejects_oversize_inputs_before_spend(pilot, tmp_path):
    _, listener = pilot
    clip = _wav(tmp_path / "clip.wav", seconds=9)
    for files, brief in [([], ""), ([clip, clip], ""), ([clip], "é" * 701)]:
        with pytest.raises(ValueError, match="budget"):
            listener.listen(CHAT, "invalid", files, brief)
    assert not list(tmp_path.glob("*.json"))


def test_score_requires_full_coverage_each_threshold_and_zero_false_accepts(pilot):
    benchmark, _ = pilot
    rows = json.loads(benchmark.KEY.read_text())["cases"]
    by_emotion = [r["id"] for r in rows if r["axis"] == "emotion"]
    good = [r["id"] for r in rows if r["expected"] == "accept"]
    bad = [r["id"] for r in rows if r["expected"] == "reject"]
    answers = {r["id"]: r["expected"] for r in rows}
    assert benchmark.score(rows, answers)["numeric_gate"]
    unsafe = benchmark.score(rows, {**answers, bad[0]: "accept"})
    assert unsafe["controls"] == 9 and unsafe["false_accepts"] == 1
    assert not unsafe["numeric_gate"]
    answers.update({by_emotion[0]: "unsure", good[0]: "reject", bad[0]: "unsure"})
    assert benchmark.score(rows, answers) == dict(
        emotion=5,
        controls=8,
        false_accepts=0,
        false_rejects=1,
        unsure=2,
        complete=True,
        numeric_gate=True,
    )
    for extra in (by_emotion[1], good[1]):
        assert not benchmark.score(rows, {**answers, extra: "unsure"})["numeric_gate"]
    del answers[bad[0]]
    partial = benchmark.score(rows, answers)
    assert not partial["complete"] and not partial["numeric_gate"]


def test_offline_default_and_frozen_key_integrity(pilot, monkeypatch, tmp_path):
    benchmark, listener = pilot
    monkeypatch.setattr(sys, "argv", ["audio_benchmark.py"])
    clip = _wav(tmp_path / "example.wav")
    key = tmp_path / "fixture.data"
    row = dict(id="example", axis="gain", brief="Listen.", expected="reject")
    metadata = dict(row, inputs=[dict(sha256=listener.digest(clip.read_bytes()))])
    key.write_text(json.dumps({"cases": [metadata]}))
    monkeypatch.setattr(benchmark, "KEY", key)
    monkeypatch.setattr(benchmark, "cases", lambda root: [dict(row, files=[clip])])
    benchmark.main()
    assert not (tmp_path / "pilot.freeze").exists()
    assert not list(tmp_path.glob("*.json"))
    httpx.post.assert_not_called()
    (tmp_path / "pilot.freeze").write_text("{}")
    monkeypatch.setattr(sys, "argv", ["audio_benchmark.py", "--live"])
    with pytest.raises(ValueError, match="Changed harness"):
        benchmark.main()
    httpx.post.assert_not_called()
    _wav(clip, sample=9)
    with pytest.raises(ValueError, match="Golden drift"):
        benchmark.verified(tmp_path)


def test_unknown_case_cannot_replace_required_answer(pilot):
    benchmark, _ = pilot
    rows = json.loads(benchmark.KEY.read_text())["cases"]
    answers = {r["id"]: r["expected"] for r in rows}
    answers["unrecognized"] = answers.pop("voice-0")
    assert not benchmark.score(rows, answers)["complete"]


def test_replay_binds_raw_receipt_to_verdict_and_request(pilot, tmp_path, monkeypatch):
    _, listener = pilot
    path = tmp_path / "clip.wav"
    _wav(path)
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: _http(_reply(GEMINI)))
    listener.listen(GEMINI, "one", [path], "Test")
    receipt = json.loads((tmp_path / f"{GEMINI}-one.json").read_text())
    for field, value in [
        ("raw", None),
        ("verdict", {"decision": "accept"}),
        ("request_hash", "bad"),
        ("exposure", 0),
    ]:
        with pytest.raises(ValueError):
            listener.verify_receipt({**receipt, field: value}, GEMINI, [path], "Test")


def test_streaming_pcm_keeps_samples_and_regular_wav_keeps_trailing_data(pilot, tmp_path):
    module = importlib.import_module("voice_trial")
    data = _wav(tmp_path / "a.wav", sample=2).read_bytes()
    stream = data[:4] + b"\xff" * 4 + data[8:40] + b"\xff" * 4 + data[44:]
    assert module.fixed_length(stream) == data
    assert module.fixed_length(data + b"metadata") == data + b"metadata"
    with pytest.raises(ValueError):
        module.fixed_length(stream[:-1])
