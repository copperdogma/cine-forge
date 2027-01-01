"""Story 243 API boundaries using two synthetic clips, not a visual quality eval."""

import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from cine_forge.api.app import create_app
from cine_forge.modules.timeline.final_output_v1.main import run_module
from cine_forge.schemas import ArtifactMetadata, ArtifactRef, GeneratedVideoArtifact
from tests.render_fixtures import seed_final_output_project
from tests.unit.test_directorial_intent_api import ROSE, _moment, _post

pytestmark = pytest.mark.unit

REQUEST = {"cut_version": 1, "slot": 0, "change": "Move closer to Rose."}


@pytest.fixture
def screening(tmp_path: Path):
    client = TestClient(create_app(workspace_root=tmp_path))
    opened = _post(client, "/api/projects/new", project_path=str(tmp_path / "project"))
    project = "/api/projects/" + opened["project_id"]
    store = seed_final_output_project(tmp_path)["store"]
    output = run_module(inputs={}, params={}, context={"project_dir": str(store.project_dir)})
    cut = output["artifacts"][0]
    store.save_artifact(
        "final_output", "project", cut["data"], ArtifactMetadata.model_validate(cut["metadata"])
    )
    return client, project + "/render-revisions", project + "/directorial-intent", store


def _get(client, url, version=1):
    result = client.get(url, params={"cut_version": version})
    assert result.status_code == 200, result.text
    return result.json()


def _plan(client, url, **kwargs):
    return _post(client, url + "/plan", **{**REQUEST, **kwargs})


def _generate(plan):
    return {"request": plan["request"], "fingerprint": plan["fingerprint"]}


def _trial(client, url):
    plan = _plan(client, url)
    assert not plan["delivery"]["blockers"]
    trial = _post(client, url + "/generate", **_generate(plan))
    assert trial["plan"] == plan
    return trial, f"{url}/trials/{trial['id']}/review"


def _approve(**verdicts):
    return dict(verdicts=verdicts, improvement="yes", continuity="yes", accept=True)


def _denied(client, url, body):
    response = client.post(url, json=body)
    assert response.status_code in {409, 422}, response.text


def _streams(path):
    result = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-c",
            "copy",
            "-f",
            "streamhash",
            "-",
        ],
        capture_output=True,
        check=True,
        text=True,
        timeout=20,
    )
    return [line for line in result.stdout.splitlines() if line and not line.startswith("#")]


def test_local_trial_is_isolated_accept_only_one_clip_and_restore_history(screening):
    client, url, notebook, store = screening
    base = store.latest_ref("final_output", "project")
    original = store.load_artifact(base).data
    movie = store.project_dir / original["video"]["relative_path"]
    before = movie.read_bytes()
    track = store.latest_ref("track_manifest", "project")
    first, second = _get(client, url)["slots"]
    assert first["end"] == second["start"] == 4
    rose = _post(client, notebook, **ROSE, moment=_moment(0.5, 1.5))
    _post(client, notebook, **ROSE, moment=_moment(4, 5))
    trial, review = _trial(client, url)
    assert [c["id"] for c in trial["plan"]["choices"]] == [rose["id"]]
    assert trial["cost_usd"] == 0
    assert trial["request_id"] is None
    ref = ArtifactRef.model_validate(trial["video"])
    video = GeneratedVideoArtifact.model_validate(store.load_artifact(ref).data)
    assert ref.artifact_type == "trial_video"
    assert not store.latest_ref("generated_video", trial["id"])
    assert video.video.relative_path == trial["media"]
    assert video.scene_id == first["scene"]
    old_path = original["included_scenes"][0]["clip_relative_path"]
    old_picture, old_sound = _streams(store.project_dir / old_path)
    new_picture, new_sound = _streams(store.project_dir / trial["media"])
    assert old_picture != new_picture
    assert old_sound == new_sound
    assert video.generation_params["filter"] == trial["plan"]["delivery"]["instructions"]
    assert store.latest_ref("track_manifest", "project") == track
    assert store.latest_ref("final_output", "project") == base
    assert _get(client, url + "/trials") == [{"candidate": trial, "review": None}]

    body = _approve(**{rose["id"]: "preserved"})
    accepted = _post(client, review, **body)
    assert accepted["cut_version"] == 2
    context = _get(client, url, 2)
    assert context["restore_version"] == 1
    changed, neighbor = context["slots"]
    published = store.latest_ref("generated_video", trial["id"])
    assert published and changed["source"] == published.model_dump(mode="json")
    assert store.load_artifact(published).data["video"] == video.video.model_dump(mode="json")
    assert neighbor == second
    current = {row["id"]: row for row in _get(client, notebook, 2)}[rose["id"]]
    assert current["status"] == "matched"
    assert current["resolved"] == _moment(0.5, 1.5, 2)
    assert current["choice"]["moment"] == _moment(0.5, 1.5, 1)
    assert current["media"] == original["video"]["relative_path"]
    locked = _post(client, f"{notebook}/{rose['id']}", action="lock", expected_version=1)
    assert locked["resolved"] == _moment(0.5, 1.5, 2)
    original_choice = store.load_artifact(store.latest_ref("decision", rose["id"]))
    evidence = original_choice.data["direction"]["evidence"]
    assert evidence["cut"] == base.model_dump(mode="json")
    assert evidence["spans"][0]["clip"] == first["source"]
    assert _get(client, url)["slots"] == [first, second]
    _denied(client, review, body)
    _denied(client, review, dict(body, accept=False))
    assert _get(client, url + "/trials")[0]["review"] == accepted
    assert store.latest_ref("final_output", "project").version == 2

    # A discovery made after acceptance points back to this take, even after undo.
    discovery = _post(client, notebook, **ROSE, moment=_moment(1, 2, 2))
    saved = store.load_artifact(store.latest_ref("decision", discovery["id"]))
    assert saved.data["direction"]["evidence"]["spans"][0]["clip"] == changed["source"]
    restore = {"cut_version": 2, "previous": 1}
    restored = _post(client, url + "/restore", **restore)
    assert restored["version"] == 3
    assert _get(client, url, 3)["slots"] == [first, second]
    assert _get(client, url, 2)["slots"] == [changed, second]
    _denied(client, url + "/restore", restore)
    assert movie.read_bytes() == before
    assert store.load_artifact(base).data == original


def test_review_is_durable_but_never_approves_unsupported_or_uncertain_changes(screening):
    client, url, notebook, store = screening
    rose = _post(client, notebook, **ROSE, moment=_moment(1, 2))
    _, review = _trial(client, url)
    body = _approve(**{rose["id"]: "preserved"})
    for verdict in ("shifted", "missing", "unsure"):
        unverified = dict(body, verdicts={rose["id"]: verdict})
        _denied(client, review, unverified)
        saved = _post(client, review, **dict(unverified, accept=False))
        assert saved["cut_version"] is None
        assert saved["review"]["verdicts"] == {rose["id"]: verdict}
        assert _get(client, url + "/trials")[0]["review"] == saved
    for change in (
        {"verdicts": {}},
        {"verdicts": {"unrelated": "preserved"}},
        {"improvement": "no"},
        {"continuity": "unsure"},
        {"continuity": "no"},
    ):
        _denied(client, review, {**body, **change})
    assert store.latest_ref("final_output", "project").version == 1


def test_locks_require_explicit_resolution_and_exact_media_blocks_reframing(screening):
    client, url, notebook, store = screening
    keys = []
    for intent in ("Keep the glance.", "Look away at this moment."):
        item = _post(client, notebook, **dict(ROSE, intent=intent), moment=_moment(1, 2))
        keys.append(item["id"])
        _post(client, f"{notebook}/{item['id']}", action="lock", expected_version=1)
    conflicts = _plan(client, url)
    assert conflicts["delivery"]["blockers"]
    _denied(client, url + "/generate", _generate(conflicts))
    resolved = _plan(client, url, compatible=keys)
    assert not resolved["delivery"]["blockers"]
    exact = _plan(client, url, compatible=keys, exact=keys[:1])
    assert exact["delivery"]["blockers"]
    _denied(client, url + "/generate", _generate(exact))
    assert _get(client, url + "/trials") == []
    assert store.latest_ref("final_output", "project").version == 1


def test_fingerprint_guards_changes_before_generation_and_before_acceptance(screening):
    client, url, notebook, store = screening
    plan = _plan(client, url)
    changed = dict(plan["request"], zoom=1.9)
    _denied(client, url + "/generate", dict(_generate(plan), request=changed))
    _post(client, notebook, **ROSE, moment=_moment(1, 2))
    _denied(client, url + "/generate", _generate(plan))
    assert not _get(client, url + "/trials")
    trial, review = _trial(client, url)
    choice = trial["plan"]["choices"][0]
    _post(client, f"{notebook}/{choice['id']}", action="lock", expected_version=1)
    _denied(client, review, _approve(**{choice["id"]: "preserved"}))
    assert store.latest_ref("final_output", "project").version == 1


@pytest.mark.parametrize("changed", ["trial", "neighbor"])
def test_media_changed_since_review_cannot_be_published(screening, changed):
    client, url, _, store = screening
    trial, review = _trial(client, url)
    # An appended byte changes identity but the MP4 still decodes normally.
    path = trial["media"]
    if changed == "neighbor":
        cut = store.load_artifact(store.latest_ref("final_output", "project"))
        path = cut.data["included_scenes"][1]["clip_relative_path"]
    with (store.project_dir / path).open("ab") as media:
        media.write(b"!")
    _denied(client, review, _approve())
    assert store.latest_ref("final_output", "project").version == 1


def test_live_generation_requires_explicit_consent(screening, monkeypatch):
    from cine_forge.services import revision_provider

    client, url, notebook, store = screening
    provider = Mock(side_effect=AssertionError("A plan cannot authorize a paid render"))
    monkeypatch.setattr(revision_provider, "generate", provider)
    _post(client, notebook, **ROSE, moment=_moment(1, 2))
    _post(client, notebook, **dict(ROSE, intent="Never look down.", strength="rejected"))
    plan = _plan(client, url, target="text", pack="xai_grok_imagine_video")
    instructions = plan["delivery"]["instructions"]
    assert REQUEST["change"] in instructions and ROSE["intent"] in instructions
    assert "Avoid" in instructions and "Never look down." in instructions
    assert plan["delivery"]["parameters"]["estimated_cost_usd"] > 0
    assert not plan["delivery"]["blockers"]
    _denied(client, url + "/generate", _generate(plan))
    provider.assert_not_called()
    assert not _get(client, url + "/trials")
    assert store.latest_ref("final_output", "project").version == 1


def test_candidate_cannot_be_accepted_in_a_different_project(screening):
    client, url, _, store = screening
    _, review = _trial(client, url)
    other = _post(client, "/api/projects/new", project_path=str(store.project_dir.parent / "other"))
    path = review.replace(url, f"/api/projects/{other['project_id']}/render-revisions")
    assert client.post(path, json=_approve()).status_code == 404
    assert store.latest_ref("final_output", "project").version == 1


def test_second_operator_cannot_replace_a_cut_with_a_stale_take(screening):
    client, url, _, store = screening
    _, first = _trial(client, url)
    _, stale = _trial(client, url)
    assert _post(client, first, **_approve())["cut_version"] == 2
    assert client.post(stale, json=_approve()).status_code == 409
    assert store.latest_ref("final_output", "project").version == 2


def test_generic_edit_cannot_bypass_the_review_workflow(screening):
    client, url, _, store = screening
    trial, review = _trial(client, url)
    _post(client, review, verdicts={}, improvement="unsure", continuity="unsure")
    endpoint = url.removesuffix("/render-revisions") + "/artifacts"
    for kind in ("trial_plan", "render_trial", "trial_video", "trial_review", "final_output"):
        entity = "project" if kind == "final_output" else trial["id"]
        before = store.latest_ref(kind, entity)
        assert before
        response = client.post(
            f"{endpoint}/{kind}/{entity}/edit",
            json={"data": {}, "source": "ai", "rationale": "Skip review."},
        )
        assert response.status_code == 422, response.text
        assert store.latest_ref(kind, entity) == before


def test_restore_respects_new_locks_and_scopes_unmatched_choices(screening):
    client, url, notebook, store = screening
    _, review = _trial(client, url)
    _post(client, review, **_approve())
    discovery = _post(client, notebook, **ROSE, moment=_moment(1, 2, 2))
    change = f"{notebook}/{discovery['id']}"
    _post(client, change, action="lock", expected_version=1)
    restore = {"cut_version": 2, "previous": 1}
    _denied(client, url + "/restore", restore)
    assert store.latest_ref("final_output", "project").version == 2
    _post(client, change, action="unlock", expected_version=2)
    _post(client, url + "/restore", **restore)
    _post(client, change, action="lock", expected_version=3)
    local = _plan(client, url, cut_version=3)
    assert local["choices"][0]["status"] == "unresolved"
    assert local["delivery"]["blockers"]
    other = _plan(client, url, cut_version=3, slot=1, target="text")
    assert not other["choices"]
    assert ROSE["intent"] not in other["delivery"]["instructions"]
    assert not other["delivery"]["blockers"]
