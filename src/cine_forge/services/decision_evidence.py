"""Map output time to immutable clip-local spans, never estimated screenplay time."""

from itertools import pairwise
from math import isclose

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.directorial_intent import Evidence, Moment, Span
from cine_forge.schemas.final_output import FinalOutputArtifact, FinalOutputIncludedClip
from cine_forge.schemas.models import ArtifactRef
from cine_forge.schemas.suggestion import Decision

Cut = tuple[ArtifactRef, FinalOutputArtifact]


def load_cut(store: ArtifactStore, version: int | None) -> Cut | None:
    refs = store.list_versions("final_output", "project")
    if version is not None:
        refs = [r for r in refs if r.version == version]
        if not refs:
            raise LookupError("That cut is not available in this project.")
    if not refs:
        return None
    return refs[-1], FinalOutputArtifact.model_validate(store.load_artifact(refs[-1]).data)


def _clips(cut: FinalOutputArtifact) -> list[tuple[str, FinalOutputIncludedClip]]:
    return [
        (scene.scene_id, clip)
        for scene in cut.included_scenes
        for clip in scene.clips or [FinalOutputIncludedClip.model_validate(scene.model_dump())]
    ]


def capture(store: ArtifactStore, moment: Moment | None) -> Evidence | None:
    if moment is None:
        return None
    cut = load_cut(store, moment.cut_version)
    assert cut is not None
    ref, output = cut
    media = output.video.relative_path
    path = (store.project_dir / media).resolve()
    if not path.is_relative_to(store.project_dir.resolve()) or not path.is_file():
        raise LookupError("The original cut media is unavailable.")
    if output.video.duration_seconds is not None and moment.end > output.video.duration_seconds:
        raise ValueError("Selection exceeds the cut duration.")
    spans = []
    cursor = moment.start
    for scene_id, clip in _clips(output):
        start = max(moment.start, clip.output_start_seconds)
        end = min(moment.end, clip.output_end_seconds)
        if start >= end:
            continue
        if not isclose(start, cursor, abs_tol=1e-6):
            raise ValueError("The selection has a gap or overlapping clips.")
        spans.append(
            Span(
                clip=clip.generated_video_ref,
                scene_id=scene_id,
                offset=start - clip.output_start_seconds,
                length=end - start,
                duration=clip.output_end_seconds - clip.output_start_seconds,
            )
        )
        cursor = end
    if not spans or not isclose(cursor, moment.end, abs_tol=1e-6):
        raise ValueError("Select a range inside the assembled footage.")
    return Evidence(cut=ref, media=media, spans=spans)


def _same_choice(store: ArtifactStore, current: ArtifactRef, version: int | None) -> bool:
    if version is None:
        return False
    if version == current.version:
        return True
    # Locking or undoing a choice creates a version without changing its direction.
    approved = next(
        (
            ref
            for ref in store.list_versions("decision", current.entity_id)
            if ref.version == version
        ),
        None,
    )
    if not approved:
        return False
    before = Decision.model_validate(store.load_artifact(approved).data).direction
    after = Decision.model_validate(store.load_artifact(current).data).direction
    return bool(
        before and after and before.choice == after.choice and before.evidence == after.evidence
    )


def _reviewed_match(
    store: ArtifactStore, decision: ArtifactRef, current: ArtifactRef, original: ArtifactRef
) -> bool:
    """Follow only explicit approvals for this choice. Keep original evidence immutable."""
    seen = set()
    while current != original:
        if current.key() in seen or not (current.entity_id or "").startswith("trial-"):
            return False
        seen.add(current.key())
        if current not in store.list_versions("generated_video", current.entity_id):
            return False
        info = store.load_artifact(current).metadata.annotations
        if not _same_choice(store, decision, info.get("preserved", {}).get(decision.entity_id)):
            return False
        current = ArtifactRef.model_validate(info["replaces"])
    return True


def resolve(
    moment: Moment,
    evidence: Evidence,
    target: Cut | None,
    *,
    store: ArtifactStore | None = None,
    decision: ArtifactRef | None = None,
) -> Moment | None:
    if not target:
        return None
    ref, output = target
    if ref == evidence.cut:
        return moment
    clips = _clips(output)
    ranges = []
    for span in evidence.spans:
        found = [
            clip
            for scene, clip in clips
            if scene == span.scene_id
            and (
                clip.generated_video_ref == span.clip
                or (
                    store
                    and decision
                    and _reviewed_match(store, decision, clip.generated_video_ref, span.clip)
                )
            )
        ]
        if len(found) != 1:
            return None
        clip = found[0]
        if not isclose(
            clip.output_end_seconds - clip.output_start_seconds, span.duration, abs_tol=1e-6
        ):
            return None
        start = clip.output_start_seconds + span.offset
        ranges.append((start, start + span.length))
    if not ranges or any(not isclose(a[1], b[0], abs_tol=1e-6) for a, b in pairwise(ranges)):
        return None
    if (
        output.video.duration_seconds is not None
        and ranges[-1][1] > output.video.duration_seconds + 1e-6
    ):
        return None
    return Moment(cut_version=ref.version, start=ranges[0][0], end=ranges[-1][1])
