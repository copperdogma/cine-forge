"""Publish only a reviewed slot. The accepted cut is an ordered source list."""

from pathlib import Path
from subprocess import CalledProcessError
from uuid import uuid4

from cine_forge.artifacts import ArtifactStore
from cine_forge.modules.timeline.final_output_v1.main import (
    _assemble_output,
    _dedupe_refs,
    _final_output_media_path,
    _require_binary,
)
from cine_forge.modules.timeline.final_output_v1.probe import _probe_media
from cine_forge.modules.timeline.final_output_v1.selection import ClipInput
from cine_forge.schemas import (
    ArtifactMetadata,
    ArtifactRef,
    FinalOutputArtifact,
    FinalOutputIncludedClip,
    GeneratedVideoArtifact,
    MediaFile,
)
from cine_forge.services.decision_evidence import Cut, _clips, load_cut
from cine_forge.services.directorial_intent import list_choices
from cine_forge.services.revision_plan import media_snapshot


def _check_head(store: ArtifactStore, base: Cut) -> None:
    if load_cut(store, None) != base:
        raise ValueError("The accepted cut changed. Reopen the latest cut before publishing.")


def _media(store: ArtifactStore, relative_path: str) -> Path:
    path = (store.project_dir / relative_path).resolve()
    if (
        not path.is_relative_to(store.project_dir.resolve())
        or not path.is_file()
        or "\n" in str(path)
        or "\r" in str(path)
    ):
        raise LookupError("A required clip is unavailable in this project.")
    return path


def _probe(path: Path, duration: float | None) -> dict:
    try:
        info = _probe_media(_require_binary("ffprobe"), path)
    except (CalledProcessError, OSError) as exc:
        raise ValueError("Could not verify the clip media.") from exc
    actual = info["duration_seconds"]
    # Container timestamps can differ by an AAC packet or a frame.
    if not actual or not duration or not info["width"] or abs(actual - duration) > 0.05:
        raise ValueError("A clip has a different duration. Keep the original timing.")
    return info


def _replace(
    store: ArtifactStore, output: FinalOutputArtifact, slot: int, replacement: ArtifactRef
) -> None:
    if replacement.artifact_type != "generated_video" or replacement not in store.list_versions(
        "generated_video", replacement.entity_id
    ):
        raise LookupError("The reviewed video is unavailable in this project.")
    video = GeneratedVideoArtifact.model_validate(store.load_artifact(replacement).data)
    for scene in output.included_scenes:
        if not scene.clips:
            scene.clips = [FinalOutputIncludedClip.model_validate(scene.model_dump())]
        if not 0 <= slot < len(scene.clips):
            slot -= len(scene.clips)
            continue
        clip = scene.clips[slot]
        original = GeneratedVideoArtifact.model_validate(
            store.load_artifact(clip.generated_video_ref).data
        )
        if (
            scene.scene_id != video.scene_id
            or clip.render_clip_id != video.render_clip_id
            or original.scene_ref != video.scene_ref
            or original.render_clip_start_time_seconds != video.render_clip_start_time_seconds
            or original.render_clip_end_time_seconds != video.render_clip_end_time_seconds
        ):
            raise ValueError("The reviewed video belongs to a different slot.")
        before = _probe(_media(store, clip.clip_relative_path), clip.duration_seconds)
        after = _probe(_media(store, video.video.relative_path), clip.duration_seconds)
        if before["has_audio"] != after["has_audio"]:
            raise ValueError("The reviewed clip changes soundtrack coverage.")
        clip.generated_video_ref = replacement
        clip.clip_relative_path = video.video.relative_path
        if slot == 0:
            scene.generated_video_ref = replacement
            scene.clip_relative_path = clip.clip_relative_path
        return
    raise ValueError("No such clip in the accepted cut.")


def _save(
    store: ArtifactStore,
    base: Cut,
    output: FinalOutputArtifact,
    source: ArtifactRef,
    *,
    restoring: bool,
) -> ArtifactRef:
    _check_head(store, base)
    lineage = [base[0], source, output.timeline_ref, output.track_manifest_ref]
    lineage.extend(clip.generated_video_ref for _, clip in _clips(output))
    annotations = {
        "coverage_state": output.coverage_state,
        "included_scene_count": len(output.included_scenes),
        "omitted_scene_count": len(output.omitted_scenes),
        "normalization_applied": output.normalization_applied,
        "reviewed_selection": True,
        "previous_cut_version": base[0].version,
        "previous_media": media_snapshot(store, base[1]),
        "restored_cut" if restoring else "accepted_review": source.model_dump(mode="json"),
    }
    metadata = ArtifactMetadata(
        lineage=_dedupe_refs(lineage),
        intent="Restore a prior cut" if restoring else "Accept a reviewed clip",
        rationale="The director explicitly selected these sources in timeline order.",
        confidence=1,
        source="human",
        producing_module="revision_assembly",
        annotations=annotations,
    )
    return store.save_artifact("final_output", "project", output.model_dump(mode="json"), metadata)


def publish(
    store: ArtifactStore,
    base: Cut,
    slot: int,
    replacement: ArtifactRef,
    review: ArtifactRef,
) -> ArtifactRef:
    """Called under the project revision lock. Never overwrite an existing media file."""
    _check_head(store, base)
    output = base[1].model_copy(deep=True)
    _replace(store, output, slot, replacement)
    clips = [
        ClipInput(
            included_clip=clip,
            clip_path=_media(store, clip.clip_relative_path),
            generated_video_ref=clip.generated_video_ref,
        )
        for _, clip in _clips(output)
    ]
    probes = [_probe(c.clip_path, c.included_clip.duration_seconds) for c in clips]
    normalize = len({p["stream_signature"] for p in probes}) > 1
    original = _probe(_media(store, output.video.relative_path), output.video.duration_seconds)
    # A concurrent ordinary driver run can reserve the same version directory.
    # Each candidate gets its own path until a new immutable cut references it.
    path = _final_output_media_path(store.project_dir, version=base[0].version + 1)
    path = path.with_name(f"accepted-{uuid4().hex}.mp4")
    try:
        _, output.normalization_applied, output.normalization_notes = _assemble_output(
            clips=clips, output_path=path, normalize=normalize
        )
        revised = _probe(path, output.video.duration_seconds)
        if revised["has_audio"] != original["has_audio"]:
            raise ValueError("The new cut changes soundtrack coverage.")
        output.video = MediaFile(
            relative_path=str(path.relative_to(store.project_dir)),
            media_type="video/mp4",
            duration_seconds=revised["duration_seconds"],
        )
        return _save(store, base, output, review, restoring=False)
    except Exception:
        if store.latest_ref("final_output", "project") == base[0]:
            path.unlink(missing_ok=True)
        raise


def restore(store: ArtifactStore, base: Cut, previous: Cut) -> ArtifactRef:
    """Reuse the exact bytes and slot list selected by the director."""
    _check_head(store, base)
    if previous[0].version >= base[0].version or load_cut(store, previous[0].version) != previous:
        raise ValueError("Select an earlier version of this cut.")
    output = previous[1]
    info = store.load_artifact(base[0]).metadata.annotations
    if info.get("previous_cut_version") != previous[0].version or info.get(
        "previous_media"
    ) != media_snapshot(store, output):
        raise ValueError("Previous media changed. The current cut is unchanged.")
    still_matched = {row.id for row in list_choices(store, previous[0].version) if row.resolved}
    for row in list_choices(store, base[0].version):
        if row.active and row.locked and row.resolved and row.id not in still_matched:
            raise ValueError(
                f"Restore would lose the locked moment for {row.choice.subject}. "
                "Review the lock in the notebook first."
            )
    _probe(_media(store, output.video.relative_path), output.video.duration_seconds)
    return _save(store, base, output, previous[0], restoring=True)
