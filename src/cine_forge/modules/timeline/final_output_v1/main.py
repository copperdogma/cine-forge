"""Project-level final-output assembly from generated scene renders."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from cine_forge.artifacts import ArtifactStore
from cine_forge.modules.timeline.final_output_v1.probe import (
    _probe_duration_seconds,
    _probe_media,
    needs_normalization,
)
from cine_forge.modules.timeline.final_output_v1.selection import (
    ClipInput,
    _flatten_clip_inputs,
    _resolve_scene_clips,
    selected_entries,
)
from cine_forge.schemas import (
    ArtifactRef,
    FinalOutputArtifact,
    MediaFile,
    Timeline,
    TrackManifest,
)


def run_module(
    inputs: dict[str, Any], params: dict[str, Any], context: dict[str, Any]
) -> dict[str, Any]:
    """Assemble the latest generated scene clips into a project-level playable cut."""
    del inputs, params

    project_dir = _project_dir(context)
    store = ArtifactStore(project_dir=project_dir)

    timeline_ref, timeline = _load_project_timeline(store)
    track_manifest_ref, track_manifest = _load_project_track_manifest(store)
    if track_manifest.timeline_ref.key() != timeline_ref.key():
        raise ValueError(
            "final_output_v1 requires the latest track_manifest to align with the latest timeline."
        )

    entries, previous_selection = selected_entries(store, track_manifest)
    included_scenes, omitted_scenes = _resolve_scene_clips(
        store=store,
        project_dir=project_dir,
        timeline=timeline,
        clip_entries=entries,
        probe_duration=_probe_duration_seconds,
    )
    if not included_scenes:
        raise ValueError(
            "final_output_v1 requires at least one scene with generated video media to assemble."
        )

    included_clips = _flatten_clip_inputs(included_scenes)
    artifact_ref = _anticipated_project_ref(store, "final_output")
    output_path = _final_output_media_path(project_dir, version=artifact_ref.version)
    assembled_duration, normalization_applied, normalization_notes = _assemble_output(
        clips=included_clips,
        output_path=output_path,
        normalize=previous_selection is not None
        and needs_normalization(_require_binary("ffprobe"), [c.clip_path for c in included_clips]),
    )

    final_output = FinalOutputArtifact(
        timeline_ref=timeline_ref,
        track_manifest_ref=track_manifest_ref,
        video=MediaFile(
            relative_path=_relative_path(project_dir, output_path),
            media_type="video/mp4",
            duration_seconds=assembled_duration,
        ),
        coverage_state="complete" if not omitted_scenes else "partial",
        total_scene_count=len(timeline.entries),
        included_scene_ids=[scene.included_scene.scene_id for scene in included_scenes],
        omitted_scene_ids=[scene.scene_id for scene in omitted_scenes],
        included_scenes=[scene.included_scene for scene in included_scenes],
        omitted_scenes=omitted_scenes,
        normalization_applied=normalization_applied,
        normalization_notes=normalization_notes,
    )

    lineage = [timeline_ref, track_manifest_ref]
    if previous_selection:
        lineage.append(previous_selection)
    lineage.extend(clip.generated_video_ref for clip in included_clips)

    return {
        "artifacts": [
            {
                "artifact_type": "final_output",
                "entity_id": "project",
                "data": final_output.model_dump(mode="json"),
                "metadata": {
                    "lineage": [ref.model_dump(mode="json") for ref in _dedupe_refs(lineage)],
                    "intent": (
                        "Project-level playable cut assembled only from generated scene videos."
                    ),
                    "rationale": (
                        "Final output stays honest by assembling only rendered scene clips in "
                        "timeline order and recording any omitted scenes explicitly."
                    ),
                    "confidence": 0.9 if not omitted_scenes else 0.82,
                    "source": "code",
                    "annotations": {
                        **({"reviewed_selection": True} if previous_selection else {}),
                        "coverage_state": final_output.coverage_state,
                        "included_scene_count": len(final_output.included_scenes),
                        "omitted_scene_count": len(final_output.omitted_scenes),
                        "normalization_applied": final_output.normalization_applied,
                    },
                },
            }
        ],
        "cost": {
            "model": "code+ffmpeg",
            "input_tokens": 0,
            "output_tokens": 0,
            "estimated_cost_usd": 0.0,
        },
    }


def _project_dir(context: dict[str, Any]) -> Path:
    project_dir_raw = context.get("project_dir")
    if not isinstance(project_dir_raw, str) or not project_dir_raw:
        raise ValueError("final_output_v1 requires context.project_dir")
    return Path(project_dir_raw)


def _load_project_timeline(store: ArtifactStore) -> tuple[ArtifactRef, Timeline]:
    timeline_ref = store.latest_ref("timeline", "project")
    if timeline_ref is None:
        raise ValueError("final_output_v1 could not resolve latest project timeline artifact")
    artifact = store.load_artifact(timeline_ref)
    return timeline_ref, Timeline.model_validate(artifact.data)


def _load_project_track_manifest(store: ArtifactStore) -> tuple[ArtifactRef, TrackManifest]:
    track_manifest_ref = store.latest_ref("track_manifest", "project")
    if track_manifest_ref is None:
        raise ValueError("final_output_v1 could not resolve latest project track_manifest artifact")
    artifact = store.load_artifact(track_manifest_ref)
    return track_manifest_ref, TrackManifest.model_validate(artifact.data)


def _assemble_output(
    *,
    clips: list[ClipInput],
    output_path: Path,
    normalize: bool = False,
) -> tuple[float, bool, list[str]]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    expected_duration = round(
        sum(clip.included_clip.duration_seconds for clip in clips),
        3,
    )

    if len(clips) == 1:
        shutil.copyfile(clips[0].clip_path, output_path)
        return expected_duration, False, []

    concat_error = (
        "Clip streams differ"
        if normalize
        else _concat_copy([clip.clip_path for clip in clips], output_path)
    )
    if concat_error is None:
        copied_duration = _probe_duration_seconds(output_path)
        if copied_duration is None or _duration_matches_expected(
            actual=copied_duration, expected=expected_duration
        ):
            return copied_duration or expected_duration, False, []
        if output_path.exists():
            output_path.unlink()
        concat_error = (
            "stream-copy concat produced "
            f"{copied_duration:.3f}s, expected about {expected_duration:.3f}s"
        )

    normalization_notes = [
        "Different clip streams required normalization before assembly."
        if normalize
        else "Direct stream-copy concat failed, so CineForge normalized the project cut.",
        f"Concat detail: {concat_error}",
    ]
    normalization_notes.extend(_concat_normalized([clip.clip_path for clip in clips], output_path))
    normalized_duration = _probe_duration_seconds(output_path)
    if normalized_duration is not None and not _duration_matches_expected(
        actual=normalized_duration, expected=expected_duration
    ):
        raise ValueError(
            "Normalized ffmpeg assembly produced "
            f"{normalized_duration:.3f}s, expected about {expected_duration:.3f}s"
        )
    return normalized_duration or expected_duration, True, normalization_notes


def _duration_matches_expected(*, actual: float, expected: float) -> bool:
    tolerance_seconds = max(0.25, expected * 0.05)
    return actual >= expected - tolerance_seconds


def _concat_copy(clip_paths: list[Path], output_path: Path) -> str | None:
    ffmpeg_path = _require_binary("ffmpeg")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    list_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".txt",
            encoding="utf-8",
            delete=False,
        ) as handle:
            list_path = Path(handle.name)
            for clip_path in clip_paths:
                escaped = str(clip_path).replace("'", "'\\''")
                handle.write(f"file '{escaped}'\n")

        result = subprocess.run(
            [
                ffmpeg_path,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_path),
                "-c",
                "copy",
                str(output_path),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    finally:
        if list_path is not None and list_path.exists():
            list_path.unlink()

    if result.returncode == 0 and output_path.exists():
        return None
    if output_path.exists():
        output_path.unlink()
    return _compact_process_detail(result.stderr)


def _concat_normalized(clip_paths: list[Path], output_path: Path) -> list[str]:
    ffmpeg_path = _require_binary("ffmpeg")
    ffprobe_path = _require_binary("ffprobe")
    if output_path.exists():
        output_path.unlink()

    probes = [_probe_media(ffprobe_path, clip_path) for clip_path in clip_paths]
    first_probe = probes[0]
    target_width = first_probe["width"] or 1280
    target_height = first_probe["height"] or 720
    target_fps = first_probe["frame_rate"] or 24.0
    all_have_audio = all(probe["has_audio"] for probe in probes)

    filter_parts: list[str] = []
    concat_inputs: list[str] = []
    for index, _clip_path in enumerate(clip_paths):
        filter_parts.append(
            f"[{index}:v]setpts=PTS-STARTPTS,"
            f"scale={target_width}:{target_height}:"
            "force_original_aspect_ratio=decrease,"
            f"pad={target_width}:{target_height}:(ow-iw)/2:(oh-ih)/2:black,"
            f"fps={target_fps:.3f},format=yuv420p[v{index}]"
        )
        concat_inputs.append(f"[v{index}]")
        if all_have_audio:
            filter_parts.append(f"[{index}:a]asetpts=PTS-STARTPTS,aresample=48000[a{index}]")
            concat_inputs.append(f"[a{index}]")

    if all_have_audio:
        filter_parts.append(
            "".join(concat_inputs) + f"concat=n={len(clip_paths)}:v=1:a=1[outv][outa]"
        )
    else:
        filter_parts.append("".join(concat_inputs) + f"concat=n={len(clip_paths)}:v=1:a=0[outv]")

    command = [ffmpeg_path, "-y"]
    for clip_path in clip_paths:
        command.extend(["-i", str(clip_path)])
    command.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[outv]",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
        ]
    )
    if all_have_audio:
        command.extend(["-map", "[outa]", "-c:a", "aac"])
    command.extend(["-movflags", "+faststart", str(output_path)])

    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not output_path.exists():
        if output_path.exists():
            output_path.unlink()
        raise ValueError(
            f"Normalized ffmpeg assembly failed: {_compact_process_detail(result.stderr)}"
        )

    notes = [
        (
            "Normalized clip streams to "
            f"{target_width}x{target_height} at {target_fps:.2f} fps before assembly."
        )
    ]
    if not all_have_audio:
        if any(probe["has_audio"] for probe in probes):
            notes.append(
                "Source clips had inconsistent audio streams, so the assembled output omits audio."
            )
        else:
            notes.append("Source clips were video-only, so the assembled output is video-only.")
    return notes


def _require_binary(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise ValueError(f"final_output_v1 requires '{name}' to be installed")
    return path


def _anticipated_project_ref(store: ArtifactStore, artifact_type: str) -> ArtifactRef:
    versions = store.list_versions(artifact_type, "project")
    next_version = versions[-1].version + 1 if versions else 1
    return ArtifactRef(
        artifact_type=artifact_type,
        entity_id="project",
        version=next_version,
        path=f"artifacts/{artifact_type}/project/v{next_version}.json",
    )


def _final_output_media_path(project_dir: Path, *, version: int) -> Path:
    return (
        project_dir
        / "artifacts"
        / "final_output_media"
        / "project"
        / f"v{version}"
        / "final_output.mp4"
    )


def _relative_path(project_dir: Path, path: Path) -> str:
    return str(path.relative_to(project_dir))


def _compact_process_detail(stderr: str | None) -> str:
    text = (stderr or "").strip()
    if not text:
        return "unknown ffmpeg error"
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "unknown ffmpeg error"
    return lines[-1][:240]


def _dedupe_refs(refs: list[ArtifactRef]) -> list[ArtifactRef]:
    seen: set[tuple[str, str | None, int, str]] = set()
    deduped: list[ArtifactRef] = []
    for ref in refs:
        key = (ref.artifact_type, ref.entity_id, ref.version, ref.path)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(ref)
    return deduped
