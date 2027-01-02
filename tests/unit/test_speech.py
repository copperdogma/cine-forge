"""Offline verification of Google speech wire format, provenance and privacy."""

import base64
import io
import json
import wave
from unittest.mock import Mock

import pytest

from cine_forge.ai import speech

pytestmark = pytest.mark.unit


def _audio():
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\x34\x12" * 240)
    return output.getvalue()


def _response(**updates):
    audio = {"type": "audio", "data": base64.b64encode(_audio()).decode()}
    result = {
        "id": "interaction-1",
        "model": speech.MODEL,
        "status": "completed",
        "usage": {"total_input_tokens": 50, "total_output_tokens": 125},
        "steps": [{"type": "model_output", "content": [audio]}],
    }
    return json.dumps({**result, **updates}).encode()


@pytest.fixture
def connection(monkeypatch):
    monkeypatch.setattr(speech, "resolve_env", lambda name: "TEST_KEY")
    client = Mock()
    client.getresponse.return_value.status = 200
    client.getresponse.return_value.read.return_value = _response()
    monkeypatch.setattr(speech.http.client, "HTTPSConnection", lambda *a, **k: client)
    return client


def test_exact_lines_keep_style_separate_from_dialogue(connection):
    line = "Wait… are you sure?"
    result = speech.synthesize(line, "Kore", "Alarmed, but trying to hide it.")
    verb, url, body, headers = connection.request.call_args.args
    assert (verb, url) == ("POST", "/v1beta/interactions")
    assert headers["x-goog-api-key"] == "TEST_KEY"
    assert result.prompt == body.decode() and "TEST_KEY" not in result.prompt
    payload = json.loads(body)
    assert payload["model"] == speech.MODEL and payload["store"] is False
    assert payload["generation_config"]["speech_config"] == [{"voice": "Kore"}]
    assert payload["input"][0]["content"] == [
        {
            "type": "text",
            "text": line,
            "annotations": [
                {"type": "speech_metadata", "style": "Alarmed, but trying to hide it."}
            ],
        }
    ]
    assert result.audio == _audio() and "audio" not in result.model_dump(mode="json")
    assert result.model == speech.MODEL and result.request_id == "interaction-1"
    assert result.usage["total_output_tokens"] == 125
    assert result.cost_usd == pytest.approx(0.0023)
    assert speech.PRICE_PER_MINUTE == pytest.approx(0.027)


def test_dialogue_uses_named_speakers_in_order_without_guessing_cost(connection):
    connection.getresponse.return_value.read.return_value = _response(usage={})
    result = speech.dialogue(
        [("B", "Why?", ""), ("A", "Because.", "Quiet"), ("B", "Right.", "Brisk")],
        {"A": "Orus", "B": "Kore"},
    )
    payload = json.loads(result.prompt)
    assert payload["generation_config"]["speech_config"]["speakers"] == [
        {"speaker": "A", "voice": "Orus"},
        {"speaker": "B", "voice": "Kore"},
    ]
    content = payload["input"][0]["content"]
    assert [turn["annotations"][0]["speaker"] for turn in content] == ["B", "A", "B"]
    assert [turn["text"] for turn in content] == ["Why?", "Because.", "Right."]
    assert result.cost_usd is None


def test_no_custom_voice_blank_text_or_undeclared_speaker(connection):
    for text, voice in (("Say this", "voice_123"), ("  ", "Orus"), ("x" * 8001, "Kore")):
        with pytest.raises(ValueError):
            speech.synthesize(text, voice, "")
    with pytest.raises(ValueError):
        speech.dialogue([("C", "Hey", "")], {"A": "Orus", "B": "Kore"})
    connection.request.assert_not_called()


def test_no_credentials_no_request(monkeypatch, connection):
    monkeypatch.setattr(speech, "resolve_env", lambda name: None)
    assert not speech.configured()
    with pytest.raises(ValueError, match="Configure"):
        speech.synthesize("Test", "Orus", "")
    connection.request.assert_not_called()


@pytest.mark.parametrize("bad", [b"bad", b"", _audio()[:-2]])
def test_broken_audio_is_not_a_take(connection, bad):
    part = {"type": "audio", "data": base64.b64encode(bad).decode()}
    connection.getresponse.return_value.read.return_value = _response(
        steps=[{"type": "model_output", "content": [part]}]
    )
    with pytest.raises(ValueError, match="charges"):
        speech.synthesize("Test", "Kore", "")
    connection.request.assert_called_once()


@pytest.mark.parametrize(
    "failure", [TimeoutError("TEST_KEY"), 503, b"TEST_KEY", _response(status="failed")]
)
def test_no_redirects_retries_or_response_leaks(connection, failure):
    if isinstance(failure, Exception):
        connection.request.side_effect = failure
    elif isinstance(failure, int):
        connection.getresponse.return_value.status = failure
    else:
        connection.getresponse.return_value.read.return_value = failure
    with pytest.raises(ValueError, match="charges") as error:
        speech.synthesize("Private", "Leda", "")
    assert "TEST_KEY" not in str(error.value)
    assert "Private" not in str(error.value)
    connection.request.assert_called_once()
    connection.close.assert_called_once()


def test_stateless_completed_take_can_omit_interaction_id(connection):
    body = json.loads(_response())
    del body["id"]
    connection.getresponse.return_value.read.return_value = json.dumps(body).encode()
    assert speech.synthesize("Line", "Kore", "").request_id is None
    body["model"] = "unexpected"
    connection.getresponse.return_value.read.return_value = json.dumps(body).encode()
    with pytest.raises(ValueError):
        speech.synthesize("Line", "Kore", "")
