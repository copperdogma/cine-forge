"""Assemble actual media while keeping unaccepted renders out of the selected tracks."""

import subprocess
from pathlib import Path

import pytest

from cine_forge.modules.timeline.final_output_v1.main import run_module
from cine_forge.schemas import ArtifactMetadata, GeneratedVideoArtifact
from cine_forge.services import revision_assembly as assembly
from cine_forge.services.decision_evidence import load_cut
from tests.render_fixtures import seed_final_output_project

pytestmark = pytest.mark.unit


def _assemble(store):
    entry = run_module({}, {}, {"project_dir": str(store.project_dir)})["artifacts"][0]
    return store.save_artifact(
        "final_output", "project", entry["data"], ArtifactMetadata.model_validate(entry["metadata"])
    )


@pytest.fixture
def cut(tmp_path: Path):
    store = seed_final_output_project(tmp_path)["store"]
    _assemble(store)
    base = load_cut(store, None)
    ref = base[1].included_scenes[1].generated_video_ref
    video = GeneratedVideoArtifact.model_validate(store.load_artifact(ref).data)
    source = store.project_dir / video.video.relative_path
    destination = store.project_dir / "reframed.mp4"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", source, "-vf", "hflip", "-c:a", "copy", destination],
        check=True,
    )
    video.video.relative_path = destination.name
    metadata = ArtifactMetadata(
        intent="test", rationale="review source", confidence=1, source="human"
    )
    trial = store.save_artifact(
        "generated_video", "isolated", video.model_dump(mode="json"), metadata
    )
    review = store.save_artifact("render_review", "isolated", {}, metadata)
    return store, base, trial, review


def _frame(path: Path, t: float) -> bytes:
    return subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-ss",
            str(t),
            "-i",
            path,
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout


def test_review_replaces_only_one_slot_and_restore_reuses_exact_media(cut):
    store, base, trial, review = cut
    original = store.project_dir / base[1].video.relative_path
    old_bytes = original.read_bytes()
    accepted = assembly.publish(store, base, 1, trial, review)
    current = load_cut(store, None)
    assert current[0] == accepted
    assert current[1].included_scenes[0] == base[1].included_scenes[0]
    assert current[1].included_scenes[1].generated_video_ref == trial
    assert current[1].included_scenes[1].clips[0].generated_video_ref == trial
    meta = store.load_artifact(accepted).metadata
    assert meta.annotations["previous_cut_version"] == 1
    assert meta.annotations["accepted_review"] == review.model_dump(mode="json")
    assert all(ref in meta.lineage for ref in (trial, review, base[0]))
    new = store.project_dir / current[1].video.relative_path
    assert new != original and original.read_bytes() == old_bytes
    assert _frame(original, 1.0) == _frame(new, 1.0)
    assert _frame(original, 5.0) != _frame(new, 5.0)
    with pytest.raises(ValueError, match="changed"):
        assembly.publish(store, base, 1, trial, review)
    restored = assembly.restore(store, current, base)
    assert restored.version == 3
    assert load_cut(store, None)[1] == base[1]
    assert original.read_bytes() == old_bytes
    assert store.latest_ref("track_manifest", "project") == base[1].track_manifest_ref


def test_new_driver_assemblies_retain_reviewed_replacement_on_unchanged_tracks(cut):
    store, base, trial, review = cut
    assembled = run_module({}, {}, {"project_dir": str(store.project_dir)})
    assert (
        assembled["artifacts"][0]["data"]["included_scenes"]
        == (base[1].model_dump(mode="json")["included_scenes"])
    )
    assembly.publish(store, base, 1, trial, review)
    for _ in range(2):
        _assemble(store)
        assert load_cut(store, None)[1].included_scenes[1].generated_video_ref == trial


def test_wrong_slot_bad_media_or_failed_assembly_does_not_replace_cut(cut, monkeypatch):
    store, base, trial, review = cut
    with pytest.raises(ValueError, match="different slot"):
        assembly.publish(store, base, 0, trial, review)
    with pytest.raises(ValueError, match="No such clip"):
        assembly.publish(store, base, 2, trial, review)

    def fail(**kwargs):
        kwargs["output_path"].parent.mkdir(parents=True, exist_ok=True)
        kwargs["output_path"].write_bytes(b"partial file")
        raise ValueError("Assembly interrupted")

    monkeypatch.setattr(assembly, "_assemble_output", fail)
    with pytest.raises(ValueError, match="interrupted"):
        assembly.publish(store, base, 1, trial, review)
    assert not list(store.project_dir.rglob("accepted-*.mp4"))
    (store.project_dir / "reframed.mp4").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="verify"):
        assembly.publish(store, base, 1, trial, review)
    assert load_cut(store, None) == base


@pytest.mark.parametrize(("flags", "problem"), [(["-an"], "soundtrack"), (["-t", "2"], "duration")])
def test_incompatible_stream_rejected_before_publication(cut, flags, problem):
    store, base, trial, review = cut
    clip = base[1].included_scenes[1]
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            store.project_dir / clip.clip_relative_path,
            "-c",
            "copy",
            *flags,
            store.project_dir / "reframed.mp4",
        ],
        check=True,
    )
    with pytest.raises(ValueError, match=problem):
        assembly.publish(store, base, 1, trial, review)
    assert load_cut(store, None) == base


def test_multiple_slots_in_one_scene_retain_first_and_last_source(cut):
    store, base, trial, review = cut
    original = base[1].included_scenes[1]
    metadata = ArtifactMetadata(
        intent="test", rationale="multi-clip scene", confidence=1, source="code"
    )
    track = store.load_artifact(base[1].track_manifest_ref).data
    trial_clip = None
    for i in range(3):
        unit = f"scene_002_clip_{i}"
        times = dict(
            render_unit="render_clip",
            render_clip_id=unit,
            render_clip_start_time_seconds=i * 4,
            render_clip_end_time_seconds=i * 4 + 4,
        )
        payload = store.load_artifact(original.generated_video_ref).data
        ref = store.save_artifact("generated_video", unit, {**payload, **times}, metadata)
        track["entries"].append(
            dict(
                track_type="generated_video",
                scene_id="scene_002",
                render_clip_id=unit,
                start_time_seconds=i * 4,
                end_time_seconds=i * 4 + 4,
                artifact_ref=ref.model_dump(mode="json"),
            )
        )
        if i == 1:
            trial_clip = store.save_artifact(
                "generated_video",
                "changed_slot",
                {**store.load_artifact(trial).data, **times},
                metadata,
            )
    store.save_artifact("track_manifest", "project", track, metadata)
    _assemble(store)
    before = load_cut(store, None)
    assembly.publish(store, before, 2, trial_clip, review)
    after = load_cut(store, None)[1].included_scenes[1]
    assert after.generated_video_ref == before[1].included_scenes[1].generated_video_ref
    assert after.clips[0] == before[1].included_scenes[1].clips[0]
    assert after.clips[1].generated_video_ref == trial_clip
    assert after.clips[2] == before[1].included_scenes[1].clips[2]
    _assemble(store)
    assert load_cut(store, None)[1].included_scenes[1] == after


def test_changed_clip_dimensions_are_normalized_on_accept_and_rebuild(cut):
    store, base, trial, review = cut
    source = store.project_dir / base[1].included_scenes[1].clip_relative_path
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            source,
            "-vf",
            "scale=320:180",
            "-c:a",
            "copy",
            store.project_dir / "reframed.mp4",
        ],
        check=True,
    )
    assembly.publish(store, base, 1, trial, review)
    assert load_cut(store, None)[1].normalization_applied
    _assemble(store)
    assert load_cut(store, None)[1].normalization_applied


@pytest.mark.parametrize("file", ["movie", "source"])
def test_restore_refuses_modified_prior_media(cut, file):
    store, base, trial, review = cut
    assembly.publish(store, base, 1, trial, review)
    head = load_cut(store, None)
    path = (
        base[1].video.relative_path
        if file == "movie"
        else base[1].included_scenes[1].clip_relative_path
    )
    with (store.project_dir / path).open("ab") as media:
        media.write(b"changed")
    with pytest.raises(ValueError, match="changed"):
        assembly.restore(store, head, base)
    assert load_cut(store, None) == head
