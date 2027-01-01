"""Select available timeline clips, retaining reviewed takes on unchanged tracks."""

from collections.abc import Callable
from pathlib import Path

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas import (
    ArtifactRef,
    FinalOutputArtifact,
    FinalOutputIncludedClip,
    FinalOutputIncludedScene,
    FinalOutputOmittedScene,
    GeneratedVideoArtifact,
    Scene,
    Timeline,
    TrackEntry,
    TrackManifest,
)


class ClipInput:
    """Internal carrier for one physical generated-video clip."""

    def __init__(
        self,
        *,
        included_clip: FinalOutputIncludedClip,
        clip_path: Path,
        generated_video_ref: ArtifactRef,
    ) -> None:
        self.included_clip = included_clip
        self.clip_path = clip_path
        self.generated_video_ref = generated_video_ref


class SceneClipInput:
    """Internal carrier for one timeline scene and its generated-video clips."""

    def __init__(
        self,
        *,
        included_scene: FinalOutputIncludedScene,
        clips: list[ClipInput],
    ) -> None:
        self.included_scene = included_scene
        self.clips = clips


def _resolve_scene_clips(
    *,
    store: ArtifactStore,
    project_dir: Path,
    timeline: Timeline,
    clip_entries: dict[str, list[TrackEntry]],
    probe_duration: Callable[[Path], float | None],
) -> tuple[list[SceneClipInput], list[FinalOutputOmittedScene]]:
    ordered_entries = sorted(timeline.entries, key=lambda entry: entry.edit_position)
    included: list[SceneClipInput] = []
    omitted: list[FinalOutputOmittedScene] = []
    cumulative_seconds = 0.0

    for timeline_entry in ordered_entries:
        scene = _load_scene(store, timeline_entry.scene_ref)
        generated_entries = clip_entries.get(timeline_entry.scene_id, [])
        if not generated_entries:
            omitted.append(
                FinalOutputOmittedScene(
                    scene_id=scene.scene_id,
                    scene_number=scene.scene_number,
                    scene_heading=scene.heading,
                    reason="missing_generated_video_track",
                    detail=(
                        "No generated_video track exists for this scene in the latest "
                        "track manifest."
                    ),
                )
            )
            continue

        scene_start_seconds = cumulative_seconds
        scene_clips: list[ClipInput] = []
        omit_detail: str | None = None
        for generated_entry in generated_entries:
            generated_video = _load_generated_video(store, generated_entry.artifact_ref)
            if generated_video is None:
                omit_detail = (
                    "A generated_video artifact referenced by the track manifest "
                    "is missing or invalid."
                )
                break

            clip_path = project_dir / generated_video.video.relative_path
            if not clip_path.exists():
                omit_detail = (
                    "A generated-video media file is missing at "
                    f"{generated_video.video.relative_path}."
                )
                break

            included_clip = _describe_clip(
                generated_video, generated_entry, clip_path, cumulative_seconds, probe_duration
            )
            cumulative_seconds += included_clip.duration_seconds
            scene_clips.append(
                ClipInput(
                    included_clip=included_clip,
                    clip_path=clip_path,
                    generated_video_ref=generated_entry.artifact_ref,
                )
            )

        if omit_detail is not None or not scene_clips:
            cumulative_seconds = scene_start_seconds
            omitted.append(
                FinalOutputOmittedScene(
                    scene_id=scene.scene_id,
                    scene_number=scene.scene_number,
                    scene_heading=scene.heading,
                    reason="missing_generated_video_artifact",
                    detail=omit_detail or "No usable generated-video clip remained.",
                )
            )
            continue

        included_scene = FinalOutputIncludedScene(
            scene_id=scene.scene_id,
            scene_number=scene.scene_number,
            scene_heading=scene.heading,
            generated_video_ref=scene_clips[0].generated_video_ref,
            clip_relative_path=scene_clips[0].included_clip.clip_relative_path,
            duration_seconds=round(cumulative_seconds - scene_start_seconds, 3),
            output_start_seconds=round(scene_start_seconds, 3),
            output_end_seconds=round(cumulative_seconds, 3),
            clips=[clip.included_clip for clip in scene_clips],
        )
        included.append(
            SceneClipInput(
                included_scene=included_scene,
                clips=scene_clips,
            )
        )

    return included, omitted


def _flatten_clip_inputs(included_scenes: list[SceneClipInput]) -> list[ClipInput]:
    return [clip for scene in included_scenes for clip in scene.clips]


def _generated_video_entries(entries: list[TrackEntry]) -> dict[str, list[TrackEntry]]:
    generated_entries = [
        entry
        for entry in entries
        if entry.track_type == "generated_video" and entry.status == "available"
    ]
    latest_scene_entries: dict[str, TrackEntry] = {}
    latest_clip_entries: dict[tuple[str, str], TrackEntry] = {}
    for entry in generated_entries:
        if entry.render_clip_id:
            key = (entry.scene_id, entry.render_clip_id)
            existing = latest_clip_entries.get(key)
            if existing is None or _newer_track_entry(entry, existing):
                latest_clip_entries[key] = entry
            continue
        existing = latest_scene_entries.get(entry.scene_id)
        if existing is None or _newer_track_entry(entry, existing):
            latest_scene_entries[entry.scene_id] = entry

    grouped_clip_entries: dict[str, list[TrackEntry]] = {}
    for entry in latest_clip_entries.values():
        grouped_clip_entries.setdefault(entry.scene_id, []).append(entry)

    resolved: dict[str, list[TrackEntry]] = {}
    for scene_id, clip_list in grouped_clip_entries.items():
        resolved[scene_id] = sorted(clip_list, key=_clip_entry_sort_key)
    for scene_id, entry in latest_scene_entries.items():
        if scene_id not in resolved:
            resolved[scene_id] = [entry]
    return resolved


def _newer_track_entry(candidate: TrackEntry, existing: TrackEntry) -> bool:
    return (
        candidate.priority <= existing.priority
        and candidate.artifact_ref.version >= existing.artifact_ref.version
    )


def _clip_entry_sort_key(entry: TrackEntry) -> tuple[float, float, int, str]:
    return (
        entry.start_time_seconds if entry.start_time_seconds is not None else 0.0,
        entry.end_time_seconds if entry.end_time_seconds is not None else 0.0,
        entry.artifact_ref.version,
        entry.render_clip_id or "",
    )


def _load_scene(store: ArtifactStore, scene_ref: ArtifactRef) -> Scene:
    return Scene.model_validate(store.load_artifact(scene_ref).data)


def _load_generated_video(
    store: ArtifactStore,
    artifact_ref: ArtifactRef,
) -> GeneratedVideoArtifact | None:
    try:
        artifact = store.load_artifact(artifact_ref)
    except FileNotFoundError:
        return None
    try:
        return GeneratedVideoArtifact.model_validate(artifact.data)
    except Exception:
        return None


def _clip_duration_seconds(
    *,
    generated_video: GeneratedVideoArtifact,
    clip_path: Path,
    probe_duration: Callable[[Path], float | None],
) -> float:
    probed = probe_duration(clip_path)
    if probed is not None:
        return float(probed)
    if generated_video.video.duration_seconds is not None:
        return float(generated_video.video.duration_seconds)
    if generated_video.duration_seconds:
        return float(generated_video.duration_seconds)
    raise ValueError(f"Could not determine clip duration for {clip_path}")


def _describe_clip(
    generated_video: GeneratedVideoArtifact,
    generated_entry: TrackEntry,
    clip_path: Path,
    cumulative_seconds: float,
    probe_duration: Callable[[Path], float | None],
) -> FinalOutputIncludedClip:
    duration_seconds = _clip_duration_seconds(
        generated_video=generated_video, clip_path=clip_path, probe_duration=probe_duration
    )
    return FinalOutputIncludedClip(
        render_clip_id=generated_video.render_clip_id or generated_entry.render_clip_id,
        generated_video_ref=generated_entry.artifact_ref,
        clip_relative_path=generated_video.video.relative_path,
        duration_seconds=duration_seconds,
        scene_start_seconds=generated_video.render_clip_start_time_seconds
        if generated_video.render_clip_start_time_seconds is not None
        else generated_entry.start_time_seconds,
        scene_end_seconds=generated_video.render_clip_end_time_seconds
        if generated_video.render_clip_end_time_seconds is not None
        else generated_entry.end_time_seconds,
        output_start_seconds=round(cumulative_seconds, 3),
        output_end_seconds=round(cumulative_seconds + duration_seconds, 3),
    )


def selected_entries(
    store: ArtifactStore, manifest: TrackManifest
) -> tuple[dict[str, list[TrackEntry]], ArtifactRef | None]:
    """Overlay approved clips only where the underlying track hasn't changed."""
    entries = _generated_video_entries(manifest.entries)
    head = store.latest_ref("final_output", "project")
    if not head:
        return entries, None
    artifact = store.load_artifact(head)
    if not artifact.metadata.annotations.get("reviewed_selection"):
        return entries, None

    cut = FinalOutputArtifact.model_validate(artifact.data)
    original = TrackManifest.model_validate(store.load_artifact(cut.track_manifest_ref).data)
    previous = _generated_video_entries(original.entries)
    carried = False
    for scene in cut.included_scenes:
        before = {item.render_clip_id: item for item in previous.get(scene.scene_id, [])}
        accepted = {clip.render_clip_id: clip.generated_video_ref for clip in scene.clips}
        if not scene.clips:
            accepted[None] = scene.generated_video_ref
        current = entries.get(scene.scene_id, [])
        for i, track in enumerate(current):
            old = before.get(track.render_clip_id)
            ref = accepted.get(track.render_clip_id)
            if not old or not ref or old.artifact_ref != track.artifact_ref:
                continue
            if ref != track.artifact_ref:
                current[i] = track.model_copy(update={"artifact_ref": ref})
                carried = True
    return entries, head if carried else None
