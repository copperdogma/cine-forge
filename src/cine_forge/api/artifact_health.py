"""Read-only health projections for artifact browsing."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas import ArtifactHealth, ArtifactRef, MediaValidationArtifact


def live_health_payload(
    store: ArtifactStore,
    artifact_ref: ArtifactRef,
) -> dict[str, Any]:
    validation_artifact_payload = _media_validation_artifact_payload(store, artifact_ref)
    if validation_artifact_payload is not None:
        return validation_artifact_payload
    health = store.graph.get_health(artifact_ref)
    health_info = store.graph.get_health_info(artifact_ref)
    validation_overlay = _validation_health_payload(store, artifact_ref)
    if _should_apply_validation_overlay(
        health=health,
        health_info=health_info,
        validation_overlay=validation_overlay,
    ):
        return validation_overlay
    if not health and not health_info:
        return {"health": None, "health_details": None}

    details = None
    if health_info:
        details = {
            "health": health_info["health"],
            "source_kind": health_info.get("source_kind"),
            "reason": health_info.get("reason"),
            "trigger_ref": health_info.get("trigger_ref"),
            "source_artifact_ref": health_info.get("source_artifact_ref"),
            "upstream_change_summary": health_info.get("upstream_change_summary"),
            "suggested_revision": health_info.get("suggested_revision"),
            "confidence": health_info.get("confidence"),
            "assessing_role": health_info.get("assessing_role"),
            "decided_by": health_info.get("decided_by"),
            "updated_at": health_info.get("updated_at"),
        }
    return {
        "health": health.value if health else (health_info["health"] if health_info else None),
        "health_details": details,
    }


def _media_validation_artifact_payload(
    store: ArtifactStore,
    artifact_ref: ArtifactRef,
) -> dict[str, Any] | None:
    if artifact_ref.artifact_type != "media_validation":
        return None

    artifact = store.load_artifact(artifact_ref)
    try:
        validation = MediaValidationArtifact.model_validate(artifact.data)
    except ValidationError as error:
        return _invalid_validation_payload(artifact_ref, error)
    return {
        "health": validation.recommended_health.value,
        "health_details": {
            "health": validation.recommended_health.value,
            "source_kind": "media_validation",
            "reason": validation.summary,
            "trigger_ref": validation.target_ref.model_dump(mode="json"),
            "source_artifact_ref": artifact_ref.model_dump(mode="json"),
            "upstream_change_summary": None,
            "suggested_revision": _validation_suggested_revision(validation),
            "confidence": artifact.metadata.confidence,
            "assessing_role": validation.validator_id,
            "decided_by": None,
            "updated_at": artifact.metadata.created_at.isoformat(),
        },
    }


def _should_apply_validation_overlay(
    *,
    health: ArtifactHealth | None,
    health_info: dict[str, Any] | None,
    validation_overlay: dict[str, Any] | None,
) -> bool:
    if validation_overlay is None:
        return False
    if health is None:
        return True
    if health != ArtifactHealth.VALID:
        return False
    source_kind = health_info.get("source_kind") if isinstance(health_info, dict) else None
    return not source_kind


def _validation_health_payload(
    store: ArtifactStore,
    artifact_ref: ArtifactRef,
) -> dict[str, Any] | None:
    if (
        artifact_ref.artifact_type not in {"generated_video", "ai_previz_video", "final_output"}
        or not artifact_ref.entity_id
    ):
        return None

    validation_refs = store.list_versions("media_validation", artifact_ref.entity_id)
    latest_nonmatching_ref: ArtifactRef | None = None
    latest_nonmatching_validation: MediaValidationArtifact | None = None
    latest_nonmatching_updated_at: str | None = None
    for validation_ref in reversed(validation_refs):
        artifact = store.load_artifact(validation_ref)
        try:
            validation = MediaValidationArtifact.model_validate(artifact.data)
        except ValidationError as error:
            # Use only envelope lineage to scope the warning. Never infer a
            # verdict from malformed data or fall back to an older approval.
            targets = [
                ref
                for ref in artifact.metadata.lineage
                if ref.artifact_type in {"generated_video", "ai_previz_video", "final_output"}
            ]
            if targets and all(ref.key() != artifact_ref.key() for ref in targets):
                continue
            return _invalid_validation_payload(validation_ref, error)
        if validation.target_ref.key() != artifact_ref.key():
            if (
                artifact_ref.artifact_type in {"ai_previz_video", "final_output"}
                and validation.target_ref.artifact_type == artifact_ref.artifact_type
                and latest_nonmatching_ref is None
            ):
                latest_nonmatching_ref = validation_ref
                latest_nonmatching_validation = validation
                latest_nonmatching_updated_at = artifact.metadata.created_at.isoformat()
            continue
        validation_health = store.graph.get_health(validation_ref)
        if validation_health == ArtifactHealth.STALE:
            continue
        return {
            "health": validation.recommended_health.value,
            "health_details": {
                "health": validation.recommended_health.value,
                "source_kind": "media_validation",
                "reason": validation.summary,
                "trigger_ref": None,
                "source_artifact_ref": validation_ref.model_dump(mode="json"),
                "upstream_change_summary": None,
                "suggested_revision": _validation_suggested_revision(validation),
                "confidence": artifact.metadata.confidence,
                "assessing_role": validation.validator_id,
                "decided_by": None,
                "updated_at": artifact.metadata.created_at.isoformat(),
            },
        }
    if artifact_ref.artifact_type not in {"ai_previz_video", "final_output"}:
        return None
    if latest_nonmatching_ref is not None and latest_nonmatching_validation is not None:
        return _pending_validation_payload(
            artifact_ref=artifact_ref,
            source_kind="media_validation_stale",
            reason=_stale_validation_reason(artifact_ref.artifact_type),
            trigger_ref=latest_nonmatching_validation.target_ref,
            source_artifact_ref=latest_nonmatching_ref,
            suggested_revision=_pending_validation_suggested_revision(artifact_ref.artifact_type),
            assessing_role=latest_nonmatching_validation.validator_id,
            updated_at=latest_nonmatching_updated_at,
        )
    return _pending_validation_payload(
        artifact_ref=artifact_ref,
        source_kind="media_validation_missing",
        reason=_missing_validation_reason(artifact_ref.artifact_type),
        trigger_ref=artifact_ref,
        source_artifact_ref=None,
        suggested_revision=_pending_validation_suggested_revision(artifact_ref.artifact_type),
        assessing_role="media_validation_v1",
        updated_at=None,
    )


def _validation_suggested_revision(validation: MediaValidationArtifact) -> str | None:
    for finding in validation.semantic_review.findings:
        if finding.severity in {"warning", "error"}:
            return finding.message
    for finding in validation.deterministic_probe.findings:
        if finding.severity in {"warning", "error"}:
            return finding.message
    return None


def _pending_validation_payload(
    *,
    artifact_ref: ArtifactRef,
    source_kind: str,
    reason: str,
    trigger_ref: ArtifactRef,
    source_artifact_ref: ArtifactRef | None,
    suggested_revision: str,
    assessing_role: str,
    updated_at: str | None,
) -> dict[str, Any]:
    return {
        "health": ArtifactHealth.NEEDS_REVIEW.value,
        "health_details": {
            "health": ArtifactHealth.NEEDS_REVIEW.value,
            "source_kind": source_kind,
            "reason": reason,
            "trigger_ref": trigger_ref.model_dump(mode="json"),
            "source_artifact_ref": (
                source_artifact_ref.model_dump(mode="json")
                if source_artifact_ref is not None
                else None
            ),
            "upstream_change_summary": None,
            "suggested_revision": suggested_revision,
            "confidence": None,
            "assessing_role": assessing_role,
            "decided_by": None,
            "updated_at": updated_at,
        },
    }


def _missing_validation_reason(artifact_type: str) -> str:
    if artifact_type == "ai_previz_video":
        return (
            "This AI previz clip is playable, but validation for the latest clip "
            "has not completed yet."
        )
    return "The current final output has not been validated yet."


def _stale_validation_reason(artifact_type: str) -> str:
    if artifact_type == "ai_previz_video":
        return (
            "This AI previz clip is playable, but validation for the latest clip "
            "is still pending. The latest validation artifact still points at an "
            "older clip."
        )
    return (
        "The current final output has no matching validation yet. The latest "
        "validation artifact still points at an older assembled cut."
    )


def _pending_validation_suggested_revision(artifact_type: str) -> str:
    if artifact_type == "ai_previz_video":
        return "Run media validation for the latest AI previz clip."
    return "Run media validation for the latest final output."


def _invalid_validation_payload(ref: ArtifactRef, error: ValidationError) -> dict[str, Any]:
    issue = error.errors(include_input=False, include_context=False)[0]
    field = ".".join(map(str, issue["loc"])) or "record"
    return _pending_validation_payload(
        artifact_ref=ref,
        source_kind="media_validation_invalid",
        reason=f"Invalid media validation at {field} ({issue['type']}).",
        trigger_ref=ref,
        source_artifact_ref=ref,
        suggested_revision="Run media validation again for this clip.",
        assessing_role="media_validation_v1",
        updated_at=None,
    )
