"""Bind a trial to its actual input bytes, cut, slot and notebook versions."""

import hashlib
import json
from pathlib import Path

from cine_forge.artifacts import ArtifactStore
from cine_forge.modules.timeline.final_output_v1.probe import _probe_media
from cine_forge.schemas.directorial_intent import ChoiceView
from cine_forge.schemas.final_output import FinalOutputArtifact
from cine_forge.schemas.render import GeneratedVideoArtifact
from cine_forge.schemas.render_revision import (
    Delivery,
    RevisionContext,
    RevisionPlan,
    RevisionRequest,
    Slot,
)
from cine_forge.services import revision_provider
from cine_forge.services.decision_evidence import Cut, _clips, load_cut
from cine_forge.services.directorial_intent import ChoiceConflict, list_choices


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def local(store: ArtifactStore, name: str) -> Path:
    path = (store.project_dir / name).resolve()
    if not path.is_relative_to(store.project_dir.resolve()) or not path.is_file():
        raise LookupError("Required project media is unavailable.")
    return path


def cut(store: ArtifactStore, version: int) -> Cut:
    result = load_cut(store, version)
    if not result:
        raise LookupError("Cut unavailable.")
    return result


def context(store: ArtifactStore, version: int) -> RevisionContext:
    ref, output = cut(store, version)
    latest = store.latest_ref("final_output", "project")
    assert latest
    slots = [
        Slot(
            index=i,
            scene=scene,
            clip=clip.render_clip_id,
            source=clip.generated_video_ref,
            start=clip.output_start_seconds,
            end=clip.output_end_seconds,
        )
        for i, (scene, clip) in enumerate(_clips(output))
    ]
    info = store.load_artifact(ref).metadata.annotations
    return RevisionContext(
        latest=latest.version,
        slots=slots,
        packs=revision_provider.packs(),
        restore_version=info.get("previous_cut_version")
        if latest == ref and info.get("previous_media")
        else None,
    )


def source_video(store: ArtifactStore, slot: Slot) -> GeneratedVideoArtifact:
    ref = slot.source
    if ref.artifact_type != "generated_video" or ref not in store.list_versions(
        "generated_video", ref.entity_id
    ):
        raise LookupError("The source take is no longer available.")
    source = GeneratedVideoArtifact.model_validate(store.load_artifact(ref).data)
    if source.scene_id != slot.scene or source.render_clip_id != slot.clip:
        raise ValueError("This take does not match the selected clip.")
    return source


def _applies(store: ArtifactStore, row: ChoiceView, slot: Slot) -> bool:
    if row.resolved:
        return row.resolved.start < slot.end and row.resolved.end > slot.start
    moment = row.choice.moment
    if not moment:
        return True
    # A lost performance belongs to the original slot, never the entire film.
    _, original = cut(store, moment.cut_version)
    return any(
        scene == slot.scene
        and (not slot.clip or not clip.render_clip_id or clip.render_clip_id == slot.clip)
        and clip.output_start_seconds < moment.end
        and clip.output_end_seconds > moment.start
        for scene, clip in _clips(original)
    )


def _choices(store: ArtifactStore, version: int, slot: Slot) -> list[ChoiceView]:
    return [
        row for row in list_choices(store, version) if row.active and _applies(store, row, slot)
    ]


def _instructions(body: RevisionRequest, choices: list[ChoiceView]) -> str:
    lines = [f"Requested change: {body.change}"]
    for row in choices:
        c = row.choice
        action = "Avoid" if c.strength == "rejected" else "Preserve"
        lines.append(f"{action} ({c.strength}): {c.subject} — {c.intent}. Reason: {c.reason}")
    return "\n".join(lines)


def _protections(body: RevisionRequest, rows: list[ChoiceView], delivery: Delivery) -> None:
    ids = {row.id for row in rows}
    if (set(body.compatible) | set(body.exact)) - ids:
        raise ChoiceConflict("The choices changed. Refresh the plan.")
    for row in rows:
        subject = row.choice.subject
        if row.id in body.exact:
            delivery.blockers.append(f"{subject}: keep the original clip for exact footage.")
        if row.locked and row.overlaps and ids.intersection(row.overlaps):
            if row.id not in body.compatible:
                delivery.blockers.append(f"{subject}: resolve the overlapping lock first.")
        if row.status == "unresolved":
            message = f"{subject}: the original moment cannot be located in this cut."
            if row.locked:
                delivery.blockers.append(message + " Re-anchor it in the notebook.")
            else:
                delivery.limitations.append(message)
    delivery.limitations.append("Performance, timing and continuity need your review.")


def _crop(body: RevisionRequest, source: GeneratedVideoArtifact, path: Path) -> Delivery:
    info = _probe_media("ffprobe", path)
    if not info["width"] or not info["height"]:
        raise ValueError("Source has no readable picture.")
    return Delivery(
        renderer="FFmpeg · local reframe",
        instructions=crop_filter(body, info["width"], info["height"]),
        inputs=[
            item.model_copy(
                update={
                    "used_as": "unsupported",
                    "notes": "Already in the source take. No separate upload.",
                }
            )
            for item in source.resolved_inputs
        ],
        limitations=[
            "Only the crop changes. The change note guides review. The soundtrack stays intact.",
            "Cropping can hide gestures and props. No exact picture match.",
        ],
        parameters={"zoom": body.zoom, "center": body.center, "estimated_cost_usd": 0},
        blockers=[],
    )


def crop_filter(body: RevisionRequest, width: int, height: int) -> str:
    # Even crop dimensions allow 4:2:0 output. Retain the input raster.
    return (
        f"crop=trunc(iw/{body.zoom}/2)*2:trunc(ih/{body.zoom}/2)*2:"
        f"(iw-ow)*{body.center}:(ih-oh)/2,scale={width}:{height},setsar=1"
    )


def media_snapshot(store: ArtifactStore, output: FinalOutputArtifact) -> dict[str, str]:
    files = {clip.clip_relative_path for _, clip in _clips(output)}
    files.add(output.video.relative_path)
    return {name: digest(local(store, name)) for name in sorted(files)}


def plan(store: ArtifactStore, body: RevisionRequest) -> RevisionPlan:
    info = context(store, body.cut_version)
    if info.latest != body.cut_version:
        raise ChoiceConflict("Open the latest cut before starting a new trial.")
    if body.slot >= len(info.slots):
        raise ValueError("Select an existing clip.")
    slot = info.slots[body.slot]
    base, output = cut(store, body.cut_version)
    source = source_video(store, slot)
    path = local(store, source.video.relative_path)
    if path != local(store, _clips(output)[body.slot][1].clip_relative_path):
        raise ValueError("The source media does not match the cut.")
    rows = _choices(store, base.version, slot)
    delivery = (
        _crop(body, source, path)
        if body.target == "crop"
        else revision_provider.prepare(
            store, source, body, _instructions(body, rows), slot.end - slot.start
        )
    )
    _protections(body, rows, delivery)
    result = RevisionPlan(
        request=body,
        base=base,
        slot=slot,
        shots=source.source_shot_ids,
        choices=rows,
        delivery=delivery,
        fingerprint="",
    )
    identity = json.dumps(result.model_dump(mode="json"), sort_keys=True)
    hashes = media_snapshot(store, output)
    for item in delivery.inputs:
        if item.relative_path and item.used_as in {
            "input_reference",
            "last_frame",
            "reference_image",
        }:
            hashes[item.relative_path] = digest(local(store, item.relative_path))
    signed = [str(store.project_dir.resolve()), identity, json.dumps(hashes, sort_keys=True)]
    result.fingerprint = hashlib.sha256("\0".join(signed).encode()).hexdigest()
    return result
