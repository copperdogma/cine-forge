"""Wire-level checks for the two independent listening calls. No live audio uploads."""

import base64
import json
import wave
from unittest.mock import Mock

import pytest

from cine_forge.ai import audition_listener as listener
from cine_forge.schemas.casting import ReadLine
from cine_forge.schemas.models import ArtifactRef

pytestmark = pytest.mark.unit


def _wav(path, sample):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", ""))
        w.writeframes(sample * 100)
    return path


@pytest.fixture
def line():
    return ReadLine(
        id="1",
        scene=ArtifactRef(artifact_type="scene", version=1, path="private/path"),
        index=1,
        speaker="Rose",
        status="spoken",
        original="Private version",
        text="It's still green.",
        hint="PRIVATE",
    )


@pytest.fixture
def wav(tmp_path):
    return _wav(tmp_path / "candidate.wav", b"\x11\x22")


def answer(request_id, **verdict):
    return {
        "modelVersion": listener.MODEL,
        "responseId": request_id,
        "candidates": [
            {
                "finishReason": "STOP",
                "content": {
                    "parts": [{"thought": True, "text": "PRIVATE"}, {"text": json.dumps(verdict)}]
                },
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 200,
            "candidatesTokenCount": 25,
            "thoughtsTokenCount": 35,
            "totalTokenCount": 260,
            "promptTokensDetails": [{"modality": "AUDIO", "tokenCount": 90}],
        },
    }


def opinion(**changes):
    fields = dict(words="accept", technical="accept", plausible="accept", evidence="Slow emphasis.")
    fields.update(changes)
    return answer("judge", **fields)


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setattr(listener, "resolve_env", lambda key: "testcredential")
    conn = Mock()
    monkeypatch.setattr(listener.http.client, "HTTPSConnection", lambda *_a, **_kw: conn)
    response = conn.getresponse.return_value
    response.status = 200
    response.read.side_effect = [
        json.dumps(answer("blind", transcript="IT’S still green!")).encode(),
        json.dumps(opinion()).encode(),
    ]
    return conn


def test_separate_transcript_and_comparison(service, line, wav, tmp_path):
    reference = _wav(tmp_path / "reference.wav", b"\x11\x34")
    result = listener.review(wav, line, "More impatient", reference)
    assert result.transcript == "IT’S still green!" and result.words == "accept"
    assert result.warnings == []
    assert [r.request_id for r in result.receipts] == ["blind", "judge"]
    assert all(r.cost_usd == pytest.approx((200 * 3 + 60 * 15) / 1e6) for r in result.receipts)
    assert all(r.usage["thoughtsTokenCount"] == 35 for r in result.receipts)
    assert not any(secret in result.model_dump_json() for secret in ["PRIVATE", "testcredential"])
    first, second = service.request.call_args_list
    for call in (first, second):
        verb, endpoint, body, headers = call.args
        assert verb == "POST" and listener.MODEL in endpoint
        assert headers["x-goog-api-key"] == "testcredential"
        assert b"PRIVATE" not in body and b"testcredential" not in body
        settings = json.loads(body)["generationConfig"]
        assert settings["thinkingConfig"] == {"thinkingLevel": "MEDIUM"}
        assert settings["maxOutputTokens"] == 4096
    blind, audio = json.loads(first.args[2])["contents"][0]["parts"]
    assert "green" not in blind["text"] and "impatient" not in blind["text"]
    assert base64.b64decode(audio["inlineData"]["data"]) == wav.read_bytes()
    brief, ref, new = json.loads(second.args[2])["contents"][0]["parts"]
    assert "More impatient" in brief["text"] and line.text in brief["text"]
    assert "SECOND" in brief["text"]
    assert base64.b64decode(ref["inlineData"]["data"]) == reference.read_bytes()
    assert new == audio and service.close.call_count == 2


@pytest.mark.parametrize(
    ("text", "words", "expected"),
    [
        ("It it is green", "accept", "unsure"),
        ("It it is green", "reject", "reject"),
        ("It's still green.", "reject", "reject"),
        ("It's still green.", "unsure", "unsure"),
    ],
)
def test_preserve_disagreement_and_rejections(service, line, wav, text, words, expected):
    service.getresponse.return_value.read.side_effect = [
        json.dumps(answer("transcription", transcript=text)),
        json.dumps(opinion(words=words, technical="reject", plausible="reject")),
    ]
    result = listener.review(wav, line, "")
    assert result.words == expected and result.transcript == text
    assert result.plausible == result.technical == "reject"
    assert result.evidence == "Slow emphasis." and result.warnings
    assert service.request.call_count == 2
    assert len(json.loads(service.request.call_args.args[2])["contents"][0]["parts"]) == 2


@pytest.mark.parametrize(
    "fault",
    [
        "identity",
        "empty",
        "incomplete",
        "usage",
        "text_only",
        "response_id",
        "transport",
        "timeout",
        "continuation",
        "reasoning",
        "schema",
        "oversized",
        "truncated",
    ],
)
def test_reject_invalid_responses_without_retry(service, line, wav, fault):
    raw = answer("first", transcript="Something.")
    response = service.getresponse.return_value
    match fault:
        case "identity":
            raw["modelVersion"] = "other"
        case "empty":
            raw["candidates"] = []
        case "incomplete":
            raw["candidates"][0]["finishReason"] = "MAX_TOKENS"
        case "usage":
            raw["usageMetadata"]["totalTokenCount"] = 2
        case "text_only":
            raw["usageMetadata"]["promptTokensDetails"] = []
        case "response_id":
            raw["responseId"] = " "
        case "transport":
            response.status = 503
        case "timeout":
            service.request.side_effect = TimeoutError("testcredential")
        case "continuation":
            raw["continuationToken"] = "continue"
        case "reasoning":
            raw["usageMetadata"]["thoughtsTokenCount"] = True
        case "schema":
            raw = opinion()
        case "oversized":
            raw["data"] = "a" * (1024 * 1024)
        case "truncated":
            raw["candidates"][0]["content"]["parts"][1]["text"] = "{"
    response.read.side_effect = [json.dumps(raw)]
    with pytest.raises(ValueError, match="verify") as error:
        listener.review(wav, line, "")
    assert service.request.call_count == service.close.call_count == 1
    assert "testcredential" not in str(error.value)


def test_duplicate_receipt(service, line, wav):
    service.getresponse.return_value.read.side_effect = [
        json.dumps(answer("judge", transcript=line.text)),
        json.dumps(opinion()),
    ]
    with pytest.raises(ValueError, match="Duplicate"):
        listener.review(wav, line, "")


def test_preflight_before_sending(service, monkeypatch, line, wav, tmp_path):
    with pytest.raises(ValueError):
        listener.review(wav, line, "", _wav(tmp_path / "ref.wav", b"\0\0"))
    with pytest.raises(ValueError):
        listener.review(wav, line, "X" * 12000)
    monkeypatch.setattr(listener, "resolve_env", lambda _: None)
    with pytest.raises(ValueError, match="key"):
        listener.review(wav, line, "")
    service.request.assert_not_called()
