"""Mechanical cut fixtures for versioning and playback mapping, not visual acceptance."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cine_forge.api.app import create_app
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas import (
    ArtifactMetadata,
    ArtifactRef,
    FinalOutputArtifact,
    MemoryQueryRequest,
)
from cine_forge.schemas.suggestion import Decision
from cine_forge.services.memory import MemoryService

pytestmark = pytest.mark.unit

ROSE = {
    "screening_note_id": None,
    "screening_proposal_id": None,
    "subject": "Rose",
    "intent": "Keep the glance. The pause can go.",
    "reason": "Irritation with affection underneath.",
    "strength": "cherished",
    "alternatives": ["A half smile"],
    "source_turn": "I love how she looks at him.",
}
META = ArtifactMetadata(intent="Test", rationale="Test cut", confidence=1, source="code")


def _ref(kind: str, entity: str, version: int = 1) -> ArtifactRef:
    return ArtifactRef(
        artifact_type=kind,
        entity_id=entity,
        version=version,
        path=f"artifacts/{kind}/{entity}/v{version}.json",
    )


def _cut(store: ArtifactStore, *takes: str) -> str:
    """A four-second take can cover seven seconds of screenplay time."""
    version = len(store.list_versions("final_output", "project")) + 1
    media = f"artifacts/final_output_media/project/v{version}/final_output.mp4"
    target = store.project_dir / media
    target.parent.mkdir(parents=True)
    target.write_bytes(b"unit test media")
    clips = []
    for index, take in enumerate(takes):
        entity, _, revision = take.partition(":")
        ref = _ref("generated_video", entity, int(revision or 1))
        path = f"artifacts/generated_video_media/{entity}/v{ref.version}/a.mp4"
        clips.append(
            {
                "render_clip_id": entity,
                "generated_video_ref": ref,
                "clip_relative_path": path,
                "duration_seconds": 4,
                "scene_start_seconds": 7 * index,
                "scene_end_seconds": 7 * index + 7,
                "output_start_seconds": 4 * index,
                "output_end_seconds": 4 * index + 4,
            }
        )
    duration = len(takes) * 4
    cut = FinalOutputArtifact.model_validate(
        {
            "timeline_ref": _ref("timeline", "project", version),
            "track_manifest_ref": _ref("track_manifest", "project", version),
            "video": {
                "relative_path": media,
                "duration_seconds": duration,
                "media_type": "video/mp4",
            },
            "coverage_state": "complete",
            "total_scene_count": 1,
            "included_scene_ids": ["scene_001"],
            "included_scenes": [
                {
                    "scene_id": "scene_001",
                    "scene_number": 1,
                    "scene_heading": "INT. ELEVATOR",
                    "generated_video_ref": clips[0]["generated_video_ref"],
                    "clip_relative_path": clips[0]["clip_relative_path"],
                    "duration_seconds": duration,
                    "output_start_seconds": 0,
                    "output_end_seconds": duration,
                    "clips": clips,
                }
            ],
        }
    )
    store.save_artifact("final_output", "project", cut.model_dump(mode="json"), META)
    return media


@pytest.fixture
def project(tmp_path: Path) -> tuple[TestClient, str, ArtifactStore]:
    client = TestClient(create_app(workspace_root=tmp_path))
    directory = tmp_path / "mariner"
    response = client.post("/api/projects/new", json={"project_path": str(directory)})
    assert response.status_code == 200, response.text
    project_id = response.json()["project_id"]
    return client, f"/api/projects/{project_id}/directorial-intent", ArtifactStore(directory)


def _post(client, path, **body):
    response = client.post(path, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def _moment(start, end, version=1):
    return {"cut_version": version, "start": start, "end": end}


def test_recut_replays_original_and_uses_output_offsets(project):
    client, url, store = project
    media = _cut(store, "door", "glance")
    choice = dict(ROSE, moment=_moment(4.5, 5.75))
    saved = _post(client, url, **choice)
    assert saved["choice"] == choice
    assert saved["speaker"] == "human"
    assert not saved["locked"]
    ref = store.latest_ref("decision", saved["id"])
    artifact = store.load_artifact(ref)
    decision = Decision.model_validate(artifact.data)
    assert decision.direction.evidence.cut in artifact.metadata.lineage
    assert decision.direction.evidence.spans[0].offset == 0.5
    _cut(store, "glance", "door")
    (current,) = client.get(url).json()
    assert current["status"] == "matched"
    assert current["resolved"] == _moment(0.5, 1.75, 2)
    assert current["media"] == media
    assert current["choice"] == choice
    (original,) = client.get(url, params={"cut_version": 1}).json()
    assert original["resolved"] == choice["moment"]
    assert store.list_versions("decision", saved["id"]) == [ref]


@pytest.mark.parametrize("takes", [("door",), ("glance", "glance"), ("glance:2",)])
def test_removed_duplicated_or_regenerated_take_is_unresolved(project, takes):
    client, url, store = project
    media = _cut(store, "glance")
    _post(client, url, **ROSE, moment=_moment(0, 1.25))
    _cut(store, *takes)
    (record,) = client.get(url).json()
    assert record["status"] == "unresolved"
    assert record["resolved"] is None
    assert record["media"] == media
    assert record["choice"]["moment"] == _moment(0, 1.25)


def test_boundary_spanning_moment_requires_contiguous_spans(project):
    client, url, store = project
    _cut(store, "glance", "reply")
    _post(client, url, **ROSE, moment=_moment(3.5, 5))
    _cut(store, "door", "glance", "reply")
    assert client.get(url).json()[0]["resolved"] == _moment(7.5, 9, 2)
    _cut(store, "glance", "door", "reply")
    assert client.get(url).json()[0]["status"] == "unresolved"


def test_project_direction_and_local_rejection_stay_distinct(project):
    client, url, store = project
    general = _post(client, url, **ROSE)
    assert general["status"] == "project"
    assert general["media"] is None
    _cut(store, "glance")
    reject = dict(ROSE, strength="rejected", moment=_moment(0, 1))
    local = _post(client, url, **reject)
    later = _post(client, url, **ROSE, moment=_moment(1, 3))
    by_id = {item["id"]: item for item in client.get(url).json()}
    assert by_id[local["id"]]["choice"] == reject
    assert general["id"] in by_id[local["id"]]["overlaps"]
    assert later["id"] not in by_id[local["id"]]["overlaps"]
    assert by_id[general["id"]]["choice"]["strength"] == "cherished"


def test_locked_edits_stale_revisions_and_undo_keep_original_history(project):
    client, url, store = project
    item = _post(client, url, **ROSE)
    path = f"{url}/{item['id']}"
    locked = _post(client, path, action="lock", expected_version=1)
    assert locked["locked"] and locked["choice"]["strength"] == "cherished"
    edit = {"action": "edit", "choice": dict(ROSE, intent="Hold the pause.")}
    for action in (edit, {"action": "restore", "restore_version": 1}):
        assert client.post(path, json=dict(action, expected_version=2)).status_code == 409
    released = _post(client, path, action="unlock", expected_version=2)
    assert not released["locked"]
    assert client.post(path, json=dict(edit, expected_version=1)).status_code == 409
    revised = _post(client, path, **edit, expected_version=3)
    assert revised["choice"]["intent"] == "Hold the pause."
    restored = _post(client, path, action="restore", expected_version=4, restore_version=2)
    assert restored["choice"] == item["choice"]
    assert not restored["locked"], "Only an explicit lock action may re-lock"
    history = client.get(path).json()
    assert [entry["version"] for entry in history] == [5, 4, 3, 2, 1]
    assert history[-1]["choice"] == item["choice"]
    assert history[1]["choice"] == revised["choice"]
    assert len(store.list_versions("decision", item["id"])) == 5


def test_branch_starts_inactive_and_never_overwrites_source(project):
    client, url, _ = project
    source = _post(client, url, **ROSE)
    branch = _post(client, f"{url}/{source['id']}", action="branch", expected_version=1)
    assert branch["id"] != source["id"] and branch["branch_of"] == source["id"]
    assert not branch["active"]
    path = f"{url}/{branch['id']}"
    edit = dict(ROSE, strength="preferred", intent="Try a longer pause")
    _post(client, path, action="edit", choice=edit, expected_version=1)
    assert _post(client, path, action="activate", expected_version=2)["active"]
    records = {record["id"]: record for record in client.get(url).json()}
    assert records[source["id"]]["choice"] == source["choice"]
    assert records[branch["id"]]["choice"]["intent"] == edit["intent"]


def test_invalid_requests_never_create_a_decision(project):
    client, url, store = project
    _cut(store, "glance")
    for invalid in (
        {"locked": True},
        {"speaker": "human"},
        {"media": "unrelated.mp4"},
        {"moment": _moment(1, 1)},
        {"strength": "locked"},
        {"subject": "   "},
    ):
        assert client.post(url, json={**ROSE, **invalid}).status_code == 422
    missing = dict(ROSE, moment=_moment(0, 1, 8))
    assert client.post(url, json=missing).status_code == 404
    outside = dict(ROSE, moment=_moment(3, 5))
    assert client.post(url, json=outside).status_code in {400, 422}
    assert not store.list_entities("decision")


def test_only_choices_from_this_project_appear_in_director_history(project):
    client, url, store = project
    prior = Decision(
        decision_id="dec-1234", decided_by="human", summary="Keep hat", rationale="Continuity"
    )
    store.save_artifact("decision", prior.decision_id, prior.model_dump(mode="json"), META)
    assert client.get(url).json() == []
    saved = _post(client, url, **ROSE)
    other = client.post(
        "/api/projects/new", json={"project_path": str(store.project_dir.parent / "other")}
    ).json()["project_id"]
    elsewhere = f"/api/projects/{other}/directorial-intent"
    assert client.get(elsewhere).json() == []
    foreign = f"{elsewhere}/{saved['id']}"
    assert client.get(foreign).status_code == 404
    assert client.post(foreign, json={"action": "lock", "expected_version": 1}).status_code == 404
    assert not client.get(url).json()[0]["locked"]


def test_missing_or_foreign_cut_media_cannot_be_selected(project):
    client, url, store = project
    media = store.project_dir / _cut(store, "glance")
    media.unlink()
    selection = dict(ROSE, moment=_moment(0, 1))
    assert client.post(url, json=selection).status_code == 404
    outside = store.project_dir.parent / "foreign.mp4"
    outside.write_bytes(b"foreign media")
    media.symlink_to(outside)
    assert client.post(url, json=selection).status_code == 404
    assert not store.list_entities("decision")


def test_generic_artifact_edit_cannot_change_or_inject_directorial_choice(project):
    client, url, store = project
    saved = _post(client, url, **ROSE)
    _post(client, f"{url}/{saved['id']}", action="lock", expected_version=1)
    ordinary = Decision(decision_id="dec-101", decided_by="human", summary="Hat", rationale="Rain")
    original = store.save_artifact("decision", "dec-101", ordinary.model_dump(mode="json"), META)
    locked = store.latest_ref("decision", saved["id"])
    payload = store.load_artifact(locked).data
    payload["direction"]["locked"] = False
    endpoint = url.removesuffix("/directorial-intent") + "/artifacts/decision"
    for ref, data in [(locked, {"summary": "Remove glance"}), (original, payload)]:
        result = client.post(
            f"{endpoint}/{ref.entity_id}/edit",
            json={"data": data, "rationale": "Replace choice", "source": "ai"},
        )
        assert result.status_code == 422, result.text
        assert store.latest_ref("decision", ref.entity_id) == ref
    assert client.get(url).json()[0]["locked"]


def test_canonical_memory_omits_unselected_branch_until_activated(project):
    client, url, store = project
    source = _post(client, url, **ROSE)
    branch = _post(client, f"{url}/{source['id']}", action="branch", expected_version=1)
    path = f"{url}/{branch['id']}"
    alternative = dict(ROSE, intent="Hold the pause longer")
    _post(client, path, action="edit", expected_version=1, choice=alternative)
    memory = MemoryService(store.project_dir)
    query = MemoryQueryRequest(question="What decisions have been made?")
    before = memory.query_memory(query)
    assert ROSE["intent"] in before.answer
    assert alternative["intent"] not in before.answer
    assert [e.artifact_ref.entity_id for e in before.evidences] == [source["id"]]
    _post(client, path, action="activate", expected_version=2)
    after = memory.query_memory(query)
    assert {e.artifact_ref.entity_id for e in after.evidences} == {source["id"], branch["id"]}
    assert alternative["intent"] in after.answer


def test_memory_keeps_rejected_take_scoped(project):
    client, url, store = project
    _cut(store, "rose")
    _post(client, url, **dict(ROSE, strength="rejected", moment=_moment(1, 2)))
    answer = MemoryService(store.project_dir).query_memory(
        MemoryQueryRequest(question="What decisions have been made?")
    ).answer
    assert "Rose [rejected, cut v1, 1–2s]" in answer


def test_two_tabs_cannot_overwrite_the_same_head(project):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    client, url, store = project
    item = _post(client, url, **ROSE)
    ready = Barrier(2)

    def submit(intent):
        ready.wait(timeout=5)
        return client.post(
            f"{url}/{item['id']}",
            json={"action": "edit", "expected_version": 1, "choice": dict(ROSE, intent=intent)},
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(submit, ["Hold the pause", "Cut away immediately"]))
    assert sorted(results) == [200, 409]
    assert len(store.list_versions("decision", item["id"])) == 2
