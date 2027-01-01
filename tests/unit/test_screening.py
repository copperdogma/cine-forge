"""Real API with synthetic cut metadata and a deterministic, tool-free adviser."""

from unittest.mock import Mock

import pytest

from cine_forge.ai.errors import LLMCallError
from cine_forge.schemas.screening import Advice, ScreeningTranscript
from cine_forge.services import screening
from tests.unit.test_directorial_intent_api import ROSE, _cut, _moment, _post
from tests.unit.test_directorial_intent_api import project as cut_project  # noqa: F401

pytestmark = pytest.mark.unit


def _note(key="glance", **updates):
    return {
        "id": key,
        "text": "Keep Rose’s glance. Maybe change the angle.",
        "moment": _moment(1, 2),
        "visit": 1,
        "elapsed_ms": 1500,
        "speaker": "director",
        "source": "typed",
        **updates,
    }


def _proposal(kind, key, intent):
    return {"kind": kind, "note_id": key, "intent": intent, "reason": "Timing", "subject": "Rose"}


@pytest.fixture
def screening_case(cut_project, monkeypatch):  # noqa: F811
    client, direction, store = cut_project
    _cut(store, "glance", "door")
    url = direction.removesuffix("/directorial-intent") + "/screenings"
    adviser = Mock(side_effect=AssertionError("Unrequested AI call"))
    monkeypatch.setattr(screening.assistant, "advise", adviser)
    return client, url, store, adviser


def test_save_preserves_visits_paused_turns_and_asides_without_ai(screening_case, monkeypatch):
    client, url, store, adviser = screening_case
    monkeypatch.setattr(screening, "_frames", Mock(side_effect=AssertionError("No frames")))
    notes = [
        _note(),
        _note("later", elapsed_ms=601500, text="No, keep that angle."),
        _note("aside", elapsed_ms=602000, moment=_moment(5, 6), text="Cut sooner here."),
        _note("again", visit=2, elapsed_ms=604000, text="Yes, this glance."),
    ]
    saved = _post(client, url, purpose="save", notes=notes, include_frames=True)
    assert saved["notes"] == notes
    assert saved["model"] is None and saved["frames"] == 0 and saved["proposals"] == []
    adviser.assert_not_called()
    ref = store.latest_ref("conversation", saved["transcript_id"])
    original = store.latest_ref("final_output", "project")
    artifact = store.load_artifact(ref)
    assert artifact.metadata.lineage == [original]
    parsed = ScreeningTranscript.model_validate(artifact.data)
    assert [t.content for t in parsed.turns] == [n["text"] for n in notes]
    assert all(t.references == [original] for t in parsed.turns)
    _cut(store, "door", "glance")
    assert client.get(url, params={"cut_version": 1}).json() == [saved]
    assert client.get(url, params={"cut_version": 2}).json() == []
    assert store.list_versions("conversation", saved["transcript_id"]) == [ref]


@pytest.mark.parametrize("purpose", ["ask", "review"])
def test_discussion_does_not_run_tools_or_promote_proposals(screening_case, monkeypatch, purpose):
    client, url, store, adviser = screening_case
    forbidden = Mock(side_effect=AssertionError("Screenings must never execute chat tools"))
    monkeypatch.setattr("cine_forge.ai.chat.execute_tool", forbidden)
    adviser.side_effect = None
    proposals = [
        _proposal("preserve", "glance", "Keep the glance."),
        _proposal("withdrawn", "glance", "Change the angle."),
        _proposal("change", "pause", "Try a shorter pause."),
        _proposal("question", "pause", "Which pause?"),
    ]
    adviser.return_value = Advice(reply="Which pause?", proposals=proposals)
    notes = [
        _note(),
        _note("pause", text="Forget the angle. Could we shorten the pause?", elapsed_ms=601500),
    ]
    source = store.latest_ref("final_output", "project")
    record = _post(client, url, purpose=purpose, notes=notes)
    assert record["proposals"] == proposals
    assert record["notes"][:-1] == notes
    reply = record["notes"][-1]
    assert reply["speaker"] == reply["source"] == "assistant"
    assert reply["text"] == "Which pause?"
    assert reply["moment"] == notes[-1]["moment"]
    assert reply["elapsed_ms"] == 601500
    adviser.assert_called_once()
    assert adviser.call_args.args[1] == []
    forbidden.assert_not_called()
    assert store.list_versions("final_output", "project") == [source]
    assert store.list_entities("decision") == []
    assert client.get(url, params={"cut_version": 1}).json() == [record]


def test_frames_require_opt_in_and_follow_last_director_moment(screening_case, monkeypatch):
    client, url, _, adviser = screening_case
    frames = Mock(return_value=[b"before", b"at"])
    monkeypatch.setattr(screening, "_frames", frames)
    adviser.side_effect = None
    adviser.return_value = Advice(reply="Keep the glance.", proposals=[])
    notes = [_note(), _note("aside", moment=_moment(6, 7), text="And here?")]
    record = _post(client, url, purpose="ask", notes=notes, include_frames=True)
    assert record["frames"] == 2
    assert frames.call_args.args[-1].id == "aside"
    assert adviser.call_args.args[1] == frames.return_value
    assert "before" not in str(record)


@pytest.mark.parametrize(
    ("notes", "status"),
    [
        ([], 422),
        ([_note(), _note()], 422),
        ([_note(moment=_moment(1, 2, 2))], 404),
        ([_note(), _note("aside", moment=_moment(1, 2, 2))], 422),
        ([_note(moment=_moment(7, 8.1))], 422),
        ([_note(moment=_moment(2, 1))], 422),
        ([_note(source="assistant")], 422),
        ([_note(speaker="assistant", source="assistant")], 422),
        ([_note(), _note("last", speaker="assistant", source="assistant")], 422),
        ([_note(execute=True)], 422),
    ],
)
def test_invalid_screening_rejected_before_ai_or_storage(screening_case, notes, status):
    client, url, store, adviser = screening_case
    response = client.post(url, json={"purpose": "ask", "notes": notes})
    assert response.status_code == status, response.text
    adviser.assert_not_called()
    assert not store.list_entities("conversation")


def test_failed_provider_allows_manual_save_without_retry_or_leak(screening_case):
    client, url, store, adviser = screening_case
    adviser.side_effect = LLMCallError("sensitive provider detail")
    notes = [_note()]
    response = client.post(url, json={"purpose": "ask", "notes": notes})
    assert response.status_code == 503
    assert "sensitive provider detail" not in response.text
    assert not store.list_entities("conversation")
    assert _post(client, url, purpose="save", notes=notes)["notes"] == notes
    adviser.assert_called_once()


@pytest.mark.parametrize("invalid_target", ["missing", "reply"])
def test_proposals_cannot_attach_to_unseen_or_assistant_turns(screening_case, invalid_target):
    client, url, store, adviser = screening_case
    adviser.side_effect = None
    adviser.return_value = Advice(
        reply="Keep her smile.", proposals=[_proposal("preserve", invalid_target, "Keep smiling")]
    )
    notes = [_note(), _note("reply", speaker="assistant", source="assistant")]
    response = client.post(url, json={"purpose": "review", "notes": notes})
    assert response.status_code == 422
    assert not store.list_entities("conversation")
    assert not store.list_entities("decision")


def test_history_is_project_scoped(screening_case, tmp_path):
    client, url, _, adviser = screening_case
    _post(client, url, purpose="save", notes=[_note()])
    other = _post(client, "/api/projects/new", project_path=str(tmp_path / "other"))
    path = f"/api/projects/{other['project_id']}/screenings"
    assert client.get(path, params={"cut_version": 1}).json() == []
    response = client.post(path, json={"purpose": "ask", "notes": [_note()]})
    assert response.status_code == 404
    adviser.assert_not_called()


def test_undo_preserves_screening_source_and_requires_unlock(screening_case):
    client, url, store, _ = screening_case
    transcript = _post(client, url, purpose="save", notes=[_note()])
    choices = url.removesuffix("/screenings") + "/directorial-intent"
    source = dict(
        ROSE, moment=_moment(1, 2), screening_note_id="glance", screening_proposal_id="manual"
    )
    saved = _post(client, choices, **source)
    path = f"{choices}/{saved['id']}"
    _post(client, path, action="lock", expected_version=1)
    undo = {"action": "deactivate", "expected_version": 2}
    assert client.post(path, json=undo).status_code == 409
    _post(client, path, action="unlock", expected_version=2)
    inactive = _post(client, path, action="deactivate", expected_version=3)
    assert not inactive["active"]
    restored = _post(client, path, action="activate", expected_version=4)
    assert restored["active"] and restored["choice"] == source
    assert len(store.list_versions("decision", saved["id"])) == 5
    assert client.get(url, params={"cut_version": 1}).json() == [transcript]


def test_withdrawals_survive_save_and_repeated_review(screening_case):
    client, url, _, adviser = screening_case
    withdrawal = _proposal("withdrawn", "glance", "Move the camera")
    body = dict(notes=[_note()], proposals=[withdrawal])
    saved = _post(client, url, purpose="save", **body)
    assert saved["proposals"] == [withdrawal]
    adviser.side_effect = None
    adviser.return_value = Advice(
        reply="Keep the glance.",
        proposals=[dict(withdrawal, kind="change"), _proposal("preserve", "glance", "Keep it")],
    )
    reviewed = _post(client, url, purpose="review", **body)
    assert [p["kind"] for p in reviewed["proposals"]] == ["withdrawn", "preserve"]
    assert client.get(url, params={"cut_version": 1}).json() == [reviewed, saved]


def test_followup_keeps_independent_choices_and_replaces_retraction(screening_case):
    client, url, _, adviser = screening_case
    keep = _proposal("preserve", "glance", "Keep the glance")
    move = _proposal("change", "glance", "Move the camera")
    other = dict(keep, subject="Mariner")
    body = dict(
        notes=[_note(), _note("later", text="Any other ideas?")], proposals=[keep, move, other]
    )
    adviser.side_effect = None
    adviser.return_value = Advice(reply="Looks good.", proposals=[])
    assert _post(client, url, purpose="ask", **body)["proposals"] == [keep, move, other]
    withdrawn = dict(move, kind="withdrawn")
    adviser.return_value = Advice(reply="Understood.", proposals=[withdrawn])
    assert _post(client, url, purpose="ask", **body)["proposals"] == [keep, withdrawn, other]
