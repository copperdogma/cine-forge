"""Render one trial outside the accepted track and retain original sound."""

import subprocess
from math import isclose
from pathlib import Path

from cine_forge.artifacts import ArtifactStore
from cine_forge.modules.timeline.final_output_v1.probe import _probe_media
from cine_forge.schemas.models import CostRecord
from cine_forge.schemas.preview import MediaFile
from cine_forge.schemas.render import GeneratedVideoArtifact
from cine_forge.schemas.render_revision import RevisionPlan
from cine_forge.services import revision_provider
from cine_forge.services.revision_plan import local, source_video


def _check_picture(path: Path, duration: float) -> tuple[int, int, float | None]:
    info = _probe_media("ffprobe", path)
    # Container duration can be set by a longer soundtrack even with a frozen last frame.
    picture = info["video_duration_seconds"]
    if (
        not info["width"]
        or not info["height"]
        or not isclose(picture or 0, duration, rel_tol=0, abs_tol=0.05)
    ):
        raise ValueError("The picture does not fit the existing timing. The cut is unchanged.")
    return info["width"], info["height"], info["duration_seconds"]


def render(store: ArtifactStore, plan: RevisionPlan, key: str) -> GeneratedVideoArtifact:
    source = source_video(store, plan.slot)
    original = local(store, source.video.relative_path)
    duration = plan.slot.end - plan.slot.start
    root = store.project_dir / "artifacts" / "trial_media" / key
    if not root.resolve().is_relative_to(store.project_dir.resolve()):
        raise ValueError("Invalid media directory.")
    root.mkdir(parents=True)
    output = root / "take.mp4"
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-protocol_whitelist",
        "file",
        "-i",
        str(original),
    ]
    if plan.request.target == "crop":
        command.extend(
            [
                "-map",
                "0:v:0",
                "-vf",
                plan.delivery.instructions,
                "-c:v",
                "libx264",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
            ]
        )
        # The original model and prompt identify the underlying generated take.
        # The new operation, cost and actual FFmpeg instructions belong to this revision.
        video = source.model_copy(deep=True)
        video.cost = CostRecord(
            model="ffmpeg", input_tokens=0, output_tokens=0, estimated_cost_usd=0
        )
        video.cost_receipts = []
        video.cost_is_complete = False
        video.request_id = None
        video.notes = ["Local crop of " + plan.slot.source.key()]
        video.generation_params = {"filter": plan.delivery.instructions, "trial": key}
    else:
        raw = root / "provider.mp4"
        video = revision_provider.generate(store, source, plan, key, raw)
        _check_picture(raw, duration)
        command.extend(
            ["-protocol_whitelist", "file", "-i", str(raw), "-map", "1:v:0", "-c:v", "copy"]
        )
    command.extend(["-map", "0:a?", "-c:a", "copy", "-movflags", "+faststart", str(output)])
    subprocess.run(command, timeout=180, check=True, capture_output=True)
    width, height, container = _check_picture(output, duration)
    if not isclose(container or 0, duration, rel_tol=0, abs_tol=0.05):
        raise ValueError("This take does not fit the existing timing. The cut is unchanged.")
    video.video = MediaFile(
        relative_path=str(output.relative_to(store.project_dir)),
        media_type="video/mp4",
        duration_seconds=duration,
    )
    video.duration_seconds = duration
    video.resolution = f"{width}x{height}"
    return GeneratedVideoArtifact.model_validate(video.model_dump())
