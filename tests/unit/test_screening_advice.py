"""Provider boundary for director commentary, without external calls."""

import json

import pytest

from cine_forge.ai import screening
from cine_forge.ai.errors import LLMCallError
from cine_forge.schemas.directorial_intent import Moment
from cine_forge.schemas.screening import Note, ScreeningRequest

pytestmark = pytest.mark.unit


def _request(**kwargs):
    moment = Moment(cut_version=3, start=1.25, end=2.25)
    return ScreeningRequest(
        notes=[
            Note(id="d", text="Keep the glance", moment=moment, visit=3, elapsed_ms=1512),
            Note(
                id="a",
                text="A longer pause?",
                speaker="assistant",
                source="assistant",
                moment=moment,
                visit=3,
                elapsed_ms=600000,
            ),
        ],
        purpose=kwargs.pop("purpose", "review"),
        **kwargs,
    )


def _response(note_id="d", finish="stop"):
    result = {
        "reply": "Keep the glance.",
        "proposals": [
            dict(
                note_id=note_id,
                kind="preserve",
                subject="Rose",
                intent="Keep her glance",
                reason="It reveals affection.",
            )
        ],
    }
    return {
        "choices": [{"message": {"content": json.dumps(result)}, "finish_reason": finish}],
        "usage": {"prompt_tokens": 160, "completion_tokens": 24},
        "model": screening.MODEL,
        "id": "response-1",
    }


def test_screening_advice_stays_tool_free_and_scoped(monkeypatch):
    calls = []

    def transport(payload, **kwargs):
        calls.append(payload)
        return _response()

    monkeypatch.setattr(screening.llm, "_openai_transport", transport)
    result = screening.advise(_request(include_frames=True), [b"one", b"two"])
    assert result.proposals[0].note_id == "d"
    (payload,) = calls
    assert not payload["store"] and "tools" not in payload
    assert payload["response_format"]["json_schema"]["strict"]
    system, user = payload["messages"]
    assert system["role"] == "system"
    text, first, second = user["content"]
    assert json.loads(text["text"])["turns"][1]["elapsed_ms"] == 600000
    assert first["image_url"]["url"] == "data:image/jpeg;base64,b25l"
    assert second["image_url"]["url"] == "data:image/jpeg;base64,dHdv"


def test_save_and_unrequested_images_never_call_provider(monkeypatch):
    monkeypatch.setattr(screening.llm, "_openai_transport", lambda *a, **k: pytest.fail())
    with pytest.raises(ValueError):
        screening.advise(_request(), [b"private"])
    with pytest.raises(ValueError):
        screening.advise(_request(purpose="save"), [])


@pytest.mark.parametrize("citation", ["a", "absent"])
def test_proposals_cannot_cite_assistant_or_unknown_turn(monkeypatch, citation):
    monkeypatch.setattr(screening.llm, "_openai_transport", lambda *a, **k: _response(citation))
    with pytest.raises(LLMCallError, match="unknown director note"):
        screening.advise(_request(), [])


@pytest.mark.parametrize(
    "failure", ["malformed", "substituted", "truncated", "provider", "timeout"]
)
def test_errors_do_not_leak_private_content(monkeypatch, capsys, caplog, failure):
    def transport(*args, **kwargs):
        response = _response()
        if failure == "malformed":
            response["choices"][0]["message"]["content"] = "private"
        elif failure == "substituted":
            response["model"] = "private"
        elif failure == "truncated":
            response["choices"][0]["finish_reason"] = "length"
        elif failure == "timeout":
            raise TimeoutError("private")
        else:
            raise LLMCallError("private")
        return response

    monkeypatch.setattr(screening.llm, "_openai_transport", transport)
    with pytest.raises(LLMCallError) as error:
        screening.advise(_request(), [])
    assert "private" not in str(error.value) + caplog.text + str(capsys.readouterr())
