"""Trial renders never become track entries. Acceptance publishes one pinned cut."""

from uuid import uuid4

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.models import ArtifactMetadata, ArtifactRef
from cine_forge.schemas.render import GeneratedVideoArtifact
from cine_forge.schemas.render_revision import (
    Candidate,
    Generate,
    Restore,
    Review,
    Reviewed,
    Trial,
)
from cine_forge.services import revision_assembly, revision_media
from cine_forge.services.directorial_intent import ChoiceConflict
from cine_forge.services.revision_plan import context, cut, digest, local, plan


def _metadata(intent: str, lineage: list[ArtifactRef], *, human: bool = False) -> ArtifactMetadata:
    return ArtifactMetadata(
        lineage=lineage,
        intent=intent,
        rationale="Director-requested single-clip trial",
        source="human" if human else "code",
        confidence=1,
        producing_module="render_revision",
    )


def generate(store: ArtifactStore, body: Generate) -> Candidate:
    spec = plan(store, body.request)
    if spec.fingerprint != body.fingerprint:
        raise ChoiceConflict("Your inputs changed. Check the plan again.")
    if spec.delivery.blockers:
        raise ValueError(" ".join(spec.delivery.blockers))
    if spec.request.target != "crop" and not body.allow_provider:
        raise ValueError("Confirm the paid request first.")
    key = "trial-" + uuid4().hex
    lineage = [spec.base, spec.slot.source]
    for row in spec.choices:
        ref = store.latest_ref("decision", row.id)
        if not ref or ref.version != row.version:
            raise ChoiceConflict("A choice changed. Check the plan again.")
        lineage.append(ref)
    planned = store.save_artifact(
        "trial_plan", key, spec.model_dump(mode="json"), _metadata(spec.request.change, lineage)
    )
    video = revision_media.render(store, spec, key)
    metadata = _metadata("Isolated trial", [planned, video.prompt_ref])
    metadata.cost_data = video.cost
    video_ref = store.save_artifact("trial_video", key, video.model_dump(mode="json"), metadata)
    media = video.video.relative_path
    known = spec.request.target == "crop" or video.cost_is_complete
    candidate = Candidate(
        id=key,
        plan=spec,
        video=video_ref,
        media=media,
        digest=digest(local(store, media)),
        cost_usd=video.cost.estimated_cost_usd if known else None,
        request_id=video.request_id,
    )
    store.save_artifact(
        "render_trial",
        key,
        candidate.model_dump(mode="json"),
        _metadata(spec.request.change, [planned, video_ref]),
    )
    return candidate


def _candidate(store: ArtifactStore, key: str) -> tuple[ArtifactRef, Candidate]:
    ref = store.latest_ref("render_trial", key)
    if not ref:
        raise LookupError("This trial is unavailable.")
    candidate = Candidate.model_validate(store.load_artifact(ref).data)
    if candidate.id != key:
        raise ValueError("Trial identity mismatch.")
    return ref, candidate


def trials(store: ArtifactStore, version: int) -> list[Trial]:
    cut(store, version)
    rows = []
    for key in store.list_entities("render_trial"):
        _, candidate = _candidate(store, key)
        if candidate.plan.base.version != version:
            continue
        ref = store.latest_ref("trial_review", key)
        review = Reviewed.model_validate(store.load_artifact(ref).data) if ref else None
        if review and review.review.accept:
            published = store.list_versions("final_output", "project")
            for output in published:
                info = store.load_artifact(output).metadata.annotations
                if info.get("accepted_review") == ref.model_dump(mode="json"):
                    review.cut_version = output.version
                    break
        rows.append(Trial(candidate=candidate, review=review))
    return rows


def _validate_review(candidate: Candidate, body: Review) -> None:
    expected = {row.id for row in candidate.plan.choices}
    if body.verdicts.keys() - expected:
        raise ValueError("Only assess choices in this trial.")
    if not body.accept:
        return
    if body.improvement != "yes" or body.continuity != "yes":
        raise ValueError("Confirm the change and neighboring cuts before accepting.")
    if set(body.verdicts) != expected or any(v != "preserved" for v in body.verdicts.values()):
        raise ValueError("Resolve all unverified, missing or shifted choices before accepting.")


def review(store: ArtifactStore, key: str, body: Review) -> Reviewed:
    ref, candidate = _candidate(store, key)
    spec = candidate.plan
    _validate_review(candidate, body)
    if not body.accept and context(store, spec.base.version).latest != spec.base.version:
        raise ChoiceConflict("Earlier cuts keep their original reviews.")
    if body.accept:
        current = plan(store, spec.request)
        if current.fingerprint != spec.fingerprint or current.delivery.blockers:
            raise ChoiceConflict("The source or direction changed. Create a fresh trial.")
        if digest(local(store, candidate.media)) != candidate.digest:
            raise ChoiceConflict("The trial media changed. Recreate it before accepting.")
    previous = store.latest_ref("trial_review", key)
    record = Reviewed(candidate=key, review=body, version=previous.version + 1 if previous else 1)
    saved = store.save_artifact(
        "trial_review",
        key,
        record.model_dump(mode="json"),
        _metadata("Review trial", [ref] + ([previous] if previous else []), human=True),
    )
    if body.accept:
        base = cut(store, spec.base.version)
        video = GeneratedVideoArtifact.model_validate(store.load_artifact(candidate.video).data)
        if video.video.relative_path != candidate.media:
            raise ValueError("The reviewed media does not match the trial.")
        metadata = _metadata("Selected trial", [saved, candidate.video], human=True)
        metadata.annotations["replaces"] = spec.slot.source.model_dump(mode="json")
        metadata.annotations["preserved"] = {
            row.id: row.version for row in spec.choices if row.resolved
        }
        selected = store.save_artifact(
            "generated_video", key, video.model_dump(mode="json"), metadata
        )
        record.cut_version = revision_assembly.publish(
            store, base, spec.slot.index, selected, saved
        ).version
    return record


def restore(store: ArtifactStore, body: Restore) -> ArtifactRef:
    info = context(store, body.cut_version)
    if info.latest != body.cut_version or body.previous != info.restore_version:
        raise ChoiceConflict("Restore is available only for the previous cut of the latest edit.")
    return revision_assembly.restore(store, cut(store, body.cut_version), cut(store, body.previous))
