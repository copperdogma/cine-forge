"""Artifact browsing and editing — extracted from OperatorConsoleService.

Story 118, Phase 7.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from cine_forge.api.artifact_editing import apply_artifact_edit
from cine_forge.api.artifact_health import live_health_payload
from cine_forge.api.exceptions import ServiceError
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas import (
    ArtifactHealth,
    ArtifactRef,
)
from cine_forge.services import ImpactAssessmentError, ImpactAssessmentService
from cine_forge.services.injected_assets import list_text_extensions

log = logging.getLogger(__name__)

_STAGE_CURRENT_ARTIFACT_TYPES = frozenset(
    {
        "bible_manifest",
        "character_bible",
        "continuity_index",
        "continuity_state",
        "entity_graph",
        "location_bible",
        "prop_bible",
    }
)


class ArtifactManager:
    """Browse, read, and edit versioned artifacts for a project.

    Dependencies are injected via constructor to avoid circular imports
    with ``OperatorConsoleService``.
    """

    def __init__(
        self,
        *,
        project_path_resolver: Callable[[str], Path],
        role_context_factory: Callable[[str], Any],
        role_catalog: Any,
    ) -> None:
        self._resolve_path = project_path_resolver
        self._role_context_factory = role_context_factory
        self._role_catalog = role_catalog

    # ------------------------------------------------------------------
    # Browsing
    # ------------------------------------------------------------------

    def list_artifact_groups(self, project_id: str) -> list[dict[str, Any]]:
        project_path = self._resolve_path(project_id)
        artifacts_root = project_path / "artifacts"
        if not artifacts_root.exists():
            return []
        store = ArtifactStore(project_dir=project_path)
        current_entities_by_type = _load_stage_current_entities(project_path)
        groups: list[dict[str, Any]] = []
        for artifact_type_dir in sorted(
            path for path in artifacts_root.iterdir() if path.is_dir()
        ):
            artifact_type = artifact_type_dir.name
            if artifact_type == "bibles":
                # Special handling for folder-based bibles
                bibles_iter = (
                    path for path in artifact_type_dir.iterdir() if path.is_dir()
                )
                for entity_type_dir in sorted(bibles_iter):
                    entity_id = entity_type_dir.name
                    if not _is_current_stage_group(
                        current_entities_by_type,
                        "bible_manifest",
                        entity_id,
                    ):
                        continue
                    refs = store.list_versions(
                        artifact_type="bible_manifest", entity_id=entity_id
                    )
                    if not refs:
                        continue
                    latest = refs[-1]
                    health_payload = live_health_payload(store, latest)
                    groups.append(
                        {
                            "artifact_type": "bible_manifest",
                            "entity_id": entity_id,
                            "latest_version": latest.version,
                            "health": health_payload["health"],
                            "health_details": health_payload["health_details"],
                        }
                    )
                continue

            for entity_dir in sorted(
                path for path in artifact_type_dir.iterdir() if path.is_dir()
            ):
                entity_id = (
                    None if entity_dir.name == "__project__" else entity_dir.name
                )
                if not _is_current_stage_group(
                    current_entities_by_type,
                    artifact_type,
                    entity_id,
                ):
                    continue
                refs = store.list_versions(
                    artifact_type=artifact_type, entity_id=entity_id
                )
                if not refs:
                    continue
                latest = refs[-1]
                health_payload = live_health_payload(store, latest)
                groups.append(
                    {
                        "artifact_type": artifact_type,
                        "entity_id": entity_id,
                        "latest_version": latest.version,
                        "health": health_payload["health"],
                        "health_details": health_payload["health_details"],
                    }
                )
        return groups

    def list_artifact_versions(
        self, project_id: str, artifact_type: str, entity_id: str
    ) -> list[dict[str, Any]]:
        project_path = self._resolve_path(project_id)
        normalized_entity = None if entity_id == "__project__" else entity_id
        store = ArtifactStore(project_dir=project_path)
        refs = store.list_versions(
            artifact_type=artifact_type, entity_id=normalized_entity
        )
        versions: list[dict[str, Any]] = []
        for ref in refs:
            artifact = store.load_artifact(ref)
            health_payload = live_health_payload(store, ref)
            versions.append(
                {
                    "artifact_type": artifact_type,
                    "entity_id": normalized_entity,
                    "version": ref.version,
                    "health": health_payload["health"],
                    "health_details": health_payload["health_details"],
                    "path": ref.path,
                    "created_at": artifact.metadata.created_at.isoformat(),
                    "intent": artifact.metadata.intent,
                    "producing_module": artifact.metadata.producing_module,
                }
            )
        return versions

    def read_artifact(
        self, project_id: str, artifact_type: str, entity_id: str, version: int
    ) -> dict[str, Any]:

        project_path = self._resolve_path(project_id)
        normalized_entity = None if entity_id == "__project__" else entity_id
        store = ArtifactStore(project_dir=project_path)

        refs = store.list_versions(
            artifact_type=artifact_type, entity_id=normalized_entity
        )
        ref = next((r for r in refs if r.version == version), None)

        if not ref:
            raise ServiceError(
                code="artifact_not_found",
                message=(
                    "Artifact version not found for "
                    f"{artifact_type}/{entity_id}/v{version}."
                ),
                hint="Check available versions via the artifact versions endpoint.",
                status_code=404,
            )

        artifact = store.load_artifact(ref)
        health_payload = live_health_payload(store, ref)
        artifact_payload = artifact.model_dump(mode="json")
        metadata = artifact_payload.get("metadata")
        if isinstance(metadata, dict) and health_payload["health"] is not None:
            metadata["health"] = health_payload["health"]
        response: dict[str, Any] = {
            "artifact_type": artifact_type,
            "entity_id": normalized_entity,
            "version": version,
            "health": health_payload["health"],
            "health_details": health_payload["health_details"],
            "payload": artifact_payload,
        }

        # If it's a bible manifest, load the contents of the files it references
        if artifact_type == "bible_manifest":
            bible_files: dict[str, Any] = {}
            bible_dir = (project_path / ref.path).parent

            manifest_data = artifact.data
            if not isinstance(manifest_data, dict):
                try:
                    manifest_data = manifest_data.model_dump()
                except AttributeError:
                    manifest_data = {}

            text_extensions = list_text_extensions()
            files_list = manifest_data.get("files") or []
            for file_entry in files_list:
                filename = file_entry.get("filename")
                if filename:
                    from pathlib import PurePosixPath
                    if PurePosixPath(filename).suffix.lower() not in text_extensions:
                        continue
                    file_path = (bible_dir / filename).resolve()
                    if not file_path.is_relative_to(bible_dir.resolve()):
                        log.warning("Skipping bible file outside directory: %s", filename)
                        continue
                    if file_path.exists():
                        try:
                            bible_files[filename] = json.loads(
                                file_path.read_text(encoding="utf-8")
                            )
                        except json.JSONDecodeError:
                            bible_files[filename] = file_path.read_text(
                                encoding="utf-8"
                            )
            response["bible_files"] = bible_files

        return response

    def preview_impact_scope(
        self,
        project_id: str,
        artifact_ref: ArtifactRef,
        model: str | None = None,
        selected_refs: list[ArtifactRef] | None = None,
        budget_cap_usd: float | None = None,
    ) -> dict[str, Any]:
        project_path = self._resolve_path(project_id)
        service = ImpactAssessmentService(
            project_dir=project_path,
            role_catalog=self._role_catalog,
        )
        try:
            preview = service.preview_scope(
                artifact_ref,
                selected_refs=selected_refs,
                model=model,
                budget_cap_usd=budget_cap_usd,
            )
        except ImpactAssessmentError as exc:
            raise ServiceError(
                code="impact_preview_failed",
                message=str(exc),
                hint="Open the latest stale artifact version and try again.",
                status_code=422,
            ) from exc
        return preview.model_dump(mode="json")

    def run_impact_assessment(
        self,
        project_id: str,
        artifact_ref: ArtifactRef,
        *,
        selected_refs: list[ArtifactRef] | None = None,
        model: str | None = None,
        role_id: str | None = None,
        budget_cap_usd: float | None = None,
    ) -> dict[str, Any]:
        project_path = self._resolve_path(project_id)
        service = ImpactAssessmentService(
            project_dir=project_path,
            role_catalog=self._role_catalog,
        )
        try:
            assessment_ref, assessment = service.run_assessment(
                artifact_ref,
                selected_refs=selected_refs,
                model=model,
                role_id=role_id,
                budget_cap_usd=budget_cap_usd,
            )
        except ImpactAssessmentError as exc:
            raise ServiceError(
                code="impact_assessment_failed",
                message=str(exc),
                hint="Preview the scope first or pick a currently stale artifact.",
                status_code=422,
            ) from exc
        return {
            "assessment_ref": assessment_ref.model_dump(mode="json"),
            "assessment": assessment.model_dump(mode="json"),
        }

    def override_artifact_health(
        self,
        project_id: str,
        artifact_ref: ArtifactRef,
        *,
        target_health: ArtifactHealth,
        rationale: str,
        decided_by: str = "human",
    ) -> dict[str, Any]:
        project_path = self._resolve_path(project_id)
        service = ImpactAssessmentService(
            project_dir=project_path,
            role_catalog=self._role_catalog,
        )
        try:
            decision_ref = service.manual_override(
                artifact_ref,
                target_health=target_health,
                rationale=rationale,
                decided_by=decided_by,
            )
        except ImpactAssessmentError as exc:
            raise ServiceError(
                code="impact_override_failed",
                message=str(exc),
                hint="Open the latest artifact version and try again.",
                status_code=422,
            ) from exc
        store = ArtifactStore(project_dir=project_path)
        health_payload = live_health_payload(store, artifact_ref)
        return {
            "decision_ref": decision_ref.model_dump(mode="json"),
            "artifact_ref": artifact_ref.model_dump(mode="json"),
            "health": health_payload["health"],
            "health_details": health_payload["health_details"],
        }

    # ------------------------------------------------------------------
    # Editing
    # ------------------------------------------------------------------

    def edit_artifact(
        self,
        project_id: str,
        artifact_type: str,
        entity_id: str,
        data: dict[str, Any],
        rationale: str,
        *,
        source: str = "human",
        producing_role: str | None = None,
        chat_message_id: str | None = None,
        bible_files: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create a new version of an artifact with human or AI provenance."""

        project_path = self._resolve_path(project_id)
        normalized_entity = None if entity_id == "__project__" else entity_id
        new_ref = apply_artifact_edit(
            project_path=project_path,
            artifact_type=artifact_type,
            entity_id=normalized_entity,
            data=data,
            rationale=rationale,
            source="ai" if source == "ai" else "human",
            producing_role=producing_role,
            chat_message_id=chat_message_id,
            bible_files=bible_files,
        )

        if source == "human":
            threading.Thread(
                target=self._notify_agents_of_edit,
                args=(project_id, artifact_type, normalized_entity, new_ref, rationale),
                daemon=True,
            ).start()

        return {
            "artifact_type": artifact_type,
            "entity_id": normalized_entity,
            "version": new_ref.version,
            "path": new_ref.path,
        }

    def _notify_agents_of_edit(
        self,
        project_id: str,
        artifact_type: str,
        entity_id: str | None,
        new_ref: ArtifactRef,
        rationale: str,
    ) -> None:
        """Invoke relevant roles to get commentary on a human edit."""
        try:
            role_context = self._role_context_factory(project_id)
            roles = self._role_catalog.list_roles()

            to_notify = ["director"]
            for role_id, role in roles.items():
                if artifact_type in role.permissions and role_id not in to_notify:
                    to_notify.append(role_id)

            for role_id in to_notify:
                prompt = (
                    f"A human has authoritatively edited the {artifact_type} artifact "
                    f"({entity_id or 'project'}).\n"
                    f"Rationale provided: {rationale}\n"
                    "Review the change and provide any creative commentary, warnings, or "
                    "suggestions if this edit creates inconsistencies or opportunities."
                )
                role_context.invoke(
                    role_id=role_id,
                    prompt=prompt,
                    inputs={
                        "artifact_ref": new_ref.model_dump(mode="json"),
                        "rationale": rationale,
                    },
                )
        except Exception:
            log.exception("Failed to notify agents of edit")

def _load_stage_current_entities(project_path: Path) -> dict[str, set[str | None]]:
    """Return current stage-owned artifact groups from the project stage cache."""
    stage_cache_path = project_path / "stage_cache.json"
    if not stage_cache_path.exists():
        return {}

    try:
        with stage_cache_path.open("r", encoding="utf-8") as file:
            raw_cache = json.load(file)
    except (OSError, json.JSONDecodeError):
        log.warning("Could not read stage cache at %s", stage_cache_path, exc_info=True)
        return {}

    if not isinstance(raw_cache, dict):
        return {}

    current_entities: dict[str, set[str | None]] = {}
    for recipe_cache in raw_cache.values():
        if not isinstance(recipe_cache, dict):
            continue
        for stage_entry in recipe_cache.values():
            ref_payloads: Any = stage_entry
            if isinstance(stage_entry, dict):
                ref_payloads = stage_entry.get("artifact_refs", [])
            if not isinstance(ref_payloads, list):
                continue
            for payload in ref_payloads:
                if not isinstance(payload, dict):
                    continue
                artifact_type = payload.get("artifact_type")
                if artifact_type not in _STAGE_CURRENT_ARTIFACT_TYPES:
                    continue
                path_value = payload.get("path")
                if not isinstance(path_value, str):
                    continue
                if not (project_path / path_value).exists():
                    continue
                entity_id = payload.get("entity_id")
                if entity_id == "__project__":
                    entity_id = None
                if entity_id is not None and not isinstance(entity_id, str):
                    continue
                current_entities.setdefault(artifact_type, set()).add(entity_id)
    return current_entities


def _is_current_stage_group(
    current_entities_by_type: dict[str, set[str | None]],
    artifact_type: str,
    entity_id: str | None,
) -> bool:
    current_entities = current_entities_by_type.get(artifact_type)
    if not current_entities:
        return True
    if artifact_type == "bible_manifest":
        entity_namespace = _bible_manifest_namespace(entity_id)
        current_entities = {
            current_entity
            for current_entity in current_entities
            if _bible_manifest_namespace(current_entity) == entity_namespace
        }
        if not current_entities:
            return True
    return entity_id in current_entities


def _bible_manifest_namespace(entity_id: str | None) -> str | None:
    if not entity_id or "_" not in entity_id:
        return None
    return entity_id.split("_", 1)[0]
