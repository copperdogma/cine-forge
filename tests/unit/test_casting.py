"""API checks with a synthetic two-speaker project. No hosted voice calls."""

import hashlib
import json
import wave
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from cine_forge.ai import audition_listener, speech
from cine_forge.api.app import create_app
from cine_forge.schemas.audition_review import AuditionReview, ListenerReceipt
from cine_forge.schemas.casting import ReadBook, Speech, Take
from cine_forge.services import InjectedAssetService
from tests.storyboard_fixtures import seed_storyboard_project
from tests.unit.test_directorial_intent_api import _post
from tests.unit.test_injected_assets import _wav_bytes

pytestmark = pytest.mark.unit


def _check_wav(store, take):
    media = store.project_dir / take.media
    assert hashlib.sha256(media.read_bytes()).hexdigest() == take.digest
    with wave.open(str(media)) as audio:
        assert audio.getnchannels() == 1
        assert audio.getframerate() == 24000
        assert audio.getnframes() == pytest.approx(take.duration * 24000)
        assert any(audio.readframes(audio.getnframes()))


def _speech(text, voice, direction):
    return Speech(
        audio=_wav_bytes(0.5 if voice == "Kore" else 0.25),
        model="fixture-tts",
        request_id="voice-request-" + voice,
        cost_usd=0.001,
        usage={"total_output_tokens": 50},
        prompt=json.dumps([text, voice, direction]),
    )


def _book(client, url):
    response = client.get(url)
    assert response.status_code == 200, response.text
    return ReadBook.model_validate(response.json())


def _edit(client, url, expected_version, action, **fields):
    payload = _post(
        client, url + "/edit", expected_version=expected_version, action=action, **fields
    )
    result = ReadBook.model_validate(payload)
    assert result.cast.version == expected_version + 1
    return result


def _body(line, voice="Kore", version=0, **fields):
    return dict(line_id=line.id, voice=voice, expected_version=version, **fields)


def _take(client, url, line, voice, version=0, **fields):
    payload = _body(line, voice, version, allow_provider=True, **fields)
    return Take.model_validate(_post(client, url + "/takes", **payload))


def _lines(book):
    return [line for line in book.scenes[0].lines if line.status == "spoken"]


def _refused(client, url, body, codes=(404, 409, 422)):
    response = client.post(url, json=body)
    assert response.status_code in codes, response.text


def _opinion(**overrides):
    data = dict(
        transcript="We can still stop this.",
        words="accept",
        technical="accept",
        plausible="accept",
        evidence="Clear words with a soft falling pitch.",
        receipts=[
            ListenerReceipt(model="listener", request_id=k, usage={}, cost_usd=0.002)
            for k in ("transcript", "direction")
        ],
    )
    return AuditionReview(**{**data, **overrides})


@pytest.fixture
def project(tmp_path: Path, monkeypatch):
    # Forbid transport even if the process has real provider credentials.
    monkeypatch.setattr(speech, "_post", Mock(side_effect=AssertionError("Unexpected upload")))
    monkeypatch.setattr(speech, "configured", lambda: True)
    monkeypatch.setattr(audition_listener, "review", Mock(side_effect=lambda *args: _opinion()))
    provider = Mock(side_effect=_speech)
    monkeypatch.setattr(speech, "synthesize", provider)
    client = TestClient(create_app(workspace_root=tmp_path))
    opened = _post(client, "/api/projects/new", project_path=str(tmp_path / "project"))
    url = f"/api/projects/{opened['project_id']}/casting"
    store = seed_storyboard_project(tmp_path)["store"]
    return client, url, store, provider


def test_pair_swap_preserves_other_performance_and_cast_identity(project):
    client, url, store, provider = project
    initial = _book(client, url)
    assert initial.cast.version == 0 and not initial.takes
    assert initial.timeline == store.latest_ref("timeline", "project")
    mara, owen = _lines(initial)
    assert [mara.text, owen.text] == ["We can still stop this.", "No. We let it run."]
    assert [mara.speaker, owen.speaker] == ["MARA", "OWEN"]
    assert mara.scene == owen.scene == store.latest_ref("scene", "scene_001")
    provider.assert_not_called()

    fixed = _take(client, url, mara, "Kore", direction="Quietly, almost a whisper.")
    first = _take(client, url, owen, "Puck")
    second = _take(client, url, owen, "Charon", direction="More resolve.")
    assert first.line == second.line == owen
    assert len({fixed.id, first.id, second.id}) == 3
    assert len({fixed.media, first.media, second.media}) == 3
    assert fixed.duration == pytest.approx(0.5)
    assert fixed.usage == {"total_output_tokens": 50}
    assert fixed.cost_usd == 0.005 and fixed.model == "fixture-tts"
    assert fixed.request_id == "voice-request-Kore"
    assert json.loads(fixed.prompt) == [mara.text, "Kore", fixed.direction]
    before = {t.media: (store.project_dir / t.media).read_bytes() for t in (fixed, first, second)}
    _check_wav(store, fixed)
    assert _book(client, url).cast == initial.cast

    _edit(client, url, 0, "cast", speaker=owen.speaker, voice="Puck")
    _edit(client, url, 1, "select", line_id=mara.id, take_id=fixed.id)
    pair = _edit(client, url, 2, "select", line_id=owen.id, take_id=first.id)
    assert pair.cast.selected == {mara.id: fixed.id, owen.id: first.id}
    swapped = _edit(client, url, 3, "select", line_id=owen.id, take_id=second.id)
    assert swapped.cast.selected == {mara.id: fixed.id, owen.id: second.id}
    assert swapped.cast.voices == pair.cast.voices == {owen.speaker: "Puck"}
    restored = _edit(client, url, 4, "restore", restore_version=3)
    assert restored.cast.selected == pair.cast.selected
    cleared = _edit(client, url, 5, "clear", line_id=owen.id)
    assert cleared.cast.selected == {mara.id: fixed.id}
    assert cleared.cast.voices == restored.cast.voices
    assert {t.id for t in _book(client, url).takes} == {fixed.id, first.id, second.id}
    assert all((store.project_dir / path).read_bytes() == data for path, data in before.items())
    assert provider.call_count == 3


def test_correction_invalidates_only_one_read_and_preserves_original_dialogue(project):
    client, url, store, provider = project
    mara, owen = _lines(_book(client, url))
    first = _take(client, url, mara, "Kore")
    second = _take(client, url, owen, "Puck")
    _edit(client, url, 0, "select", line_id=mara.id, take_id=first.id)
    _edit(client, url, 1, "select", line_id=owen.id, take_id=second.id)
    correction = {"speaker": "MARA", "text": "Can we stop it?"}
    edited = _edit(client, url, 2, "correct", line_id=mara.id, correction=correction)
    changed, unchanged = _lines(edited)
    assert edited.cast.selected == {owen.id: second.id}
    assert changed.original == mara.text and changed.text == correction["text"]
    assert unchanged == owen
    assert store.latest_ref("scene", "scene_001") == mara.scene
    _refused(
        client,
        url + "/edit",
        dict(
            expected_version=3,
            action="select",
            line_id=mara.id,
            take_id=first.id,
        ),
    )
    new = _take(client, url, changed, "Kore", 3, temporary=True)
    assert new.temporary and new.line == changed
    assert json.loads(new.prompt)[0] == correction["text"]
    assert new.id != first.id
    assert _book(client, url).cast == edited.cast
    assert provider.call_count == 3


def test_no_submission_without_permission_valid_voice_and_current_line(project):
    client, url, _, provider = project
    mara, _ = _lines(_book(client, url))
    _refused(client, url + "/takes", _body(mara))
    _refused(client, url + "/takes", _body(mara, "Custom clone", allow_provider=True))
    _refused(client, url + "/takes", dict(_body(mara), line_id="absent", allow_provider=True))
    _edit(client, url, 0, "cast", speaker=mara.speaker, voice="Kore")
    _refused(client, url + "/takes", _body(mara, allow_provider=True), (409,))
    _refused(
        client,
        url + "/edit",
        dict(expected_version=0, action="cast", speaker=mara.speaker, voice="Puck"),
        (409,),
    )
    assert _book(client, url).cast.voices == {mara.speaker: "Kore"}
    assert not _book(client, url).takes
    provider.assert_not_called()


def test_wrong_line_unknown_take_and_missing_recording_do_not_change_cast(project):
    client, url, store, provider = project
    mara, owen = _lines(_book(client, url))
    take = _take(client, url, mara, "Kore")
    _refused(
        client,
        url + "/edit",
        dict(expected_version=0, action="select", line_id=owen.id, take_id=take.id),
    )
    _refused(
        client,
        url + "/edit",
        dict(expected_version=0, action="select", line_id=mara.id, take_id="take-" + "f" * 32),
    )
    _refused(client, url + "/edit", dict(expected_version=0, action="restore", restore_version=7))
    (store.project_dir / take.media).unlink()
    _refused(
        client,
        url + "/edit",
        dict(expected_version=0, action="select", line_id=mara.id, take_id=take.id),
    )
    book = _book(client, url)
    assert not book.cast.selected and book.cast.version == 0
    assert provider.call_count == 1


def test_project_recording_requires_rights_and_never_calls_provider(project):
    client, url, store, provider = project
    InjectedAssetService(store.project_dir).inject_asset(
        target_kind="scene",
        target_id="scene_001",
        purpose="dialogue_audio",
        filename="mara.wav",
        content=_wav_bytes(),
        content_type="audio/wav",
    )
    book = _book(client, url)
    (recording,) = book.recordings
    mara, _ = _lines(book)
    request = _body(mara, voice="Mara session", recording_id=recording.id)
    _refused(client, url + "/takes", request)
    _refused(client, url + "/takes", dict(request, rights="   "))
    granted = dict(request, rights="Performer licensed this specific recording for table reads.")
    _refused(client, url + "/takes", dict(granted, recording_id="missing"))
    _refused(client, url + "/takes", dict(granted, voice="kore"))
    take = Take.model_validate(_post(client, url + "/takes", **granted))
    assert take.source == recording.source
    assert take.rights == granted["rights"]
    assert take.request_id is None
    _check_wav(store, take)
    assert take.media != recording.media
    assert (store.project_dir / recording.media).read_bytes() == _wav_bytes()
    saved = store.load_artifact(store.latest_ref("voice_take", take.id))
    assert recording.source in saved.metadata.lineage
    assert mara.scene in saved.metadata.lineage
    assert not _book(client, url).cast.selected
    provider.assert_not_called()


def test_missing_or_altered_selection_is_flagged_and_clearable(project):
    client, url, store, _ = project
    mara, _ = _lines(_book(client, url))
    take = _take(client, url, mara, "Kore")
    selected = _edit(client, url, 0, "select", line_id=mara.id, take_id=take.id)
    assert selected.stale == []
    ref = store.latest_ref("voice_take", take.id)
    assert ref in store.load_artifact(store.latest_ref("voice_cast", "project")).metadata.lineage
    path = store.project_dir / take.media
    path.write_bytes(_wav_bytes(0.1))
    assert _book(client, url).stale == [mara.id]
    path.unlink()
    assert _book(client, url).stale == [mara.id]
    assert not _edit(client, url, 1, "clear", line_id=mara.id).stale


def test_generic_editor_cannot_change_voice_performance_or_selection(project):
    client, url, store, _ = project
    mara, _ = _lines(_book(client, url))
    take = _take(client, url, mara, "Kore")
    _edit(client, url, 0, "select", line_id=mara.id, take_id=take.id)
    for kind, key in (("voice_take", take.id), ("voice_cast", "project")):
        ref = store.latest_ref(kind, key)
        path = f"{url.removesuffix('/casting')}/artifacts/{kind}/{key}/edit"
        _refused(
            client, path, {"data": {}, "rationale": "Change reference", "source": "ai"}, (422,)
        )
        assert store.latest_ref(kind, key) == ref


def test_marking_an_action_removes_it_from_auditions(project):
    client, url, _, provider = project
    mara, owen = _lines(_book(client, url))
    result = _edit(
        client,
        url,
        0,
        "correct",
        line_id=mara.id,
        correction={"speaker": mara.speaker, "text": mara.text, "action": True},
    )
    assert _lines(result) == [owen]
    assert result.scenes[0].lines[0].status == "action"
    _refused(client, url + "/takes", _body(mara, version=1, allow_provider=True))
    provider.assert_not_called()


def test_concurrent_operators_cannot_overwrite_same_cast_version(project):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    client, url, _, provider = project
    mara, _ = _lines(_book(client, url))
    ready = Barrier(2)

    def choose(voice):
        body = dict(action="cast", speaker=mara.speaker, voice=voice, expected_version=0)
        ready.wait(timeout=5)
        return client.post(url + "/edit", json=body)

    with ThreadPoolExecutor(max_workers=2) as workers:
        responses = list(workers.map(choose, ["Kore", "Zephyr"]))
    assert sorted(response.status_code for response in responses) == [200, 409]
    accepted = next(result.json() for result in responses if result.status_code == 200)
    assert _book(client, url).cast.model_dump() == accepted["cast"]
    provider.assert_not_called()


def test_rejected_silent_take_never_reaches_the_audition_list(project):
    client, url, store, provider = project
    mara, _ = _lines(_book(client, url))
    reply = _speech(mara.text, "Kore", "")
    provider.side_effect = None
    provider.return_value = reply.model_copy(
        update={"audio": reply.audio[:44] + bytes(len(reply.audio) - 44)}
    )
    response = client.post(url + "/takes", json=_body(mara, allow_provider=True))
    assert response.status_code == 422 and "digital silence" in response.text
    assert not _book(client, url).takes
    assert not list((store.project_dir / "artifacts/voice_take_media").glob("*/line.wav"))
    provider.assert_called_once()


@pytest.mark.parametrize("axis", ["technical", "words"])
def test_unusable_take_stays_private_and_cannot_displace_cast(project, axis):
    client, url, store, provider = project
    line, _ = _lines(_book(client, url))
    fixed = _take(client, url, line, "Kore")
    approved = _edit(client, url, 0, "select", take_id=fixed.id)
    listener = audition_listener.review
    listener.side_effect = lambda *args: _opinion(**{axis: "reject"})
    for retry, count in [(False, 2), (True, 4)]:
        _refused(
            client, url + "/takes", _body(line, version=1, allow_provider=True, allow_retry=retry)
        )
        assert provider.call_count == count
    view = _book(client, url)
    assert view.cast == approved.cast and view.takes == [fixed]
    _check_wav(store, fixed)


def test_opted_in_retry_only_once_preserves_evidence(project):
    client, url, store, provider = project
    line, _ = _lines(_book(client, url))
    audition_listener.review.side_effect = [
        _opinion(plausible="reject", evidence="Too flat."),
        _opinion(plausible="reject", evidence="Still flat."),
    ]
    t = _take(client, url, line, "Kore", allow_retry=True)
    assert t.review.retry_reason == "Too flat." and t.review.prior_cost_usd == 0.005
    assert t.review.plausible == "reject" and t.cost_usd == 0.01
    assert provider.call_count == 2 and _book(client, url).takes == [t]
    assert not _book(client, url).cast.selected


def test_uncertainty_does_not_trigger_retry_or_share_other_voice(project):
    client, url, _, provider = project
    line, _ = _lines(_book(client, url))
    provider.side_effect = lambda *args: _speech(*args).model_copy(update={"model": speech.MODEL})
    first = _take(client, url, line, "Kore")
    _edit(client, url, 0, "select", take_id=first.id)
    audition_listener.review.side_effect = lambda *args: _opinion(
        words="unsure", plausible="unsure"
    )
    other = _take(client, url, line, "Puck", 1, allow_retry=True)
    assert (
        other.review.reference_take_id is None
        and audition_listener.review.call_args.args[-1] is None
    )
    again = _take(client, url, line, "Kore", 1, allow_retry=True)
    assert again.review.reference_take_id == first.id
    assert audition_listener.review.call_args.args[-1].is_file()
    assert provider.call_count == 3


def test_listener_failure_never_exposes_take_or_retries(project):
    client, url, store, provider = project
    line, _ = _lines(_book(client, url))
    audition_listener.review.side_effect = ValueError("No valid receipt")
    _refused(client, url + "/takes", _body(line, allow_provider=True, allow_retry=True))
    assert not _book(client, url).takes and provider.call_count == 1
    assert not list((store.project_dir / "artifacts/voice_take_media").glob("*/line.wav"))
