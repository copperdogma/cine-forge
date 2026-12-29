"""Helper utilities for design-study router state mutation and composition context."""

from __future__ import annotations

import json
from pathlib import Path
from textwrap import shorten
from typing import Any, NamedTuple

from fastapi import HTTPException

from cine_forge.ai.image import GEMINI_IMAGE_MODEL, is_google_imagen_model, is_openai_image_model
from cine_forge.artifacts.store import ArtifactStore
from cine_forge.schemas.design_study import (
    DesignStudyImage,
    DesignStudyRound,
    DesignStudyState,
    ImageDecision,
)
from cine_forge.services.creative_brief import build_visual_creative_brief
from cine_forge.services.injected_assets import InjectedAssetService

_PROMPT_EXCERPT_WIDTH = 180


class CompositionContext(NamedTuple):
    positive_refs: list[str]
    negative_refs: list[str]
    positive_reference_lines: list[str]
    negative_reference_lines: list[str]


def find_round_image(
    state: DesignStudyState,
    filename: str,
) -> tuple[DesignStudyRound, DesignStudyImage]:
    for round_ in state.rounds:
        for image in round_.images:
            if image.filename == filename:
                return round_, image
    raise HTTPException(
        status_code=404,
        detail=f"Image '{filename}' not found in design study state.",
    )


def resolve_composition_context(
    state: DesignStudyState,
    *,
    positive_refs: list[str] | None,
    negative_refs: list[str] | None,
) -> CompositionContext:
    normalized_positive = _normalize_reference_filenames(positive_refs)
    normalized_negative = _normalize_reference_filenames(negative_refs)
    overlap = sorted(set(normalized_positive).intersection(normalized_negative))
    if overlap:
        joined = ", ".join(overlap)
        raise HTTPException(
            status_code=400,
            detail=f"Composition references cannot be both positive and negative: {joined}",
        )

    return CompositionContext(
        positive_refs=normalized_positive,
        negative_refs=normalized_negative,
        positive_reference_lines=_reference_prompt_lines(state, normalized_positive),
        negative_reference_lines=_reference_prompt_lines(state, normalized_negative),
    )


def apply_image_decision(
    state: DesignStudyState,
    *,
    filename: str,
    decision: ImageDecision,
    guidance: str | None,
) -> tuple[DesignStudyRound, DesignStudyImage, str | None]:
    auto_cleared_final_filename: str | None = None
    if decision == "selected_final":
        for round_ in state.rounds:
            for image in round_.images:
                if image.filename != filename and image.decision == "selected_final":
                    image.decision = "pending"
                    image.guidance = None
                    auto_cleared_final_filename = image.filename

    round_, image = find_round_image(state, filename)
    image.decision = decision
    if decision == "pending":
        image.guidance = None
    elif guidance is not None:
        image.guidance = guidance

    if decision == "selected_final":
        state.selected_final_filename = filename
    elif state.selected_final_filename == filename:
        state.selected_final_filename = None

    return round_, image, auto_cleared_final_filename


def _normalize_reference_filenames(filenames: list[str] | None) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for filename in filenames or []:
        cleaned = filename.strip()
        if not cleaned or cleaned in seen:
            continue
        normalized.append(cleaned)
        seen.add(cleaned)
    return normalized


def _reference_prompt_lines(
    state: DesignStudyState,
    filenames: list[str],
) -> list[str]:
    lines: list[str] = []
    seen: set[str] = set()
    for filename in filenames:
        round_, image = find_round_image(state, filename)
        line = _reference_context_line(round_, image)
        if line in seen:
            continue
        lines.append(line)
        seen.add(line)
    return lines


def _reference_context_line(
    round_: DesignStudyRound,
    image: DesignStudyImage,
) -> str:
    parts: list[str] = []
    if round_.directive:
        parts.append(f"Round directive: {_ensure_sentence(round_.directive)}")
    if image.guidance:
        parts.append(f"Image note: {_ensure_sentence(image.guidance)}")
    prompt_excerpt = _prompt_excerpt(image.prompt_used)
    if prompt_excerpt:
        parts.append(f"Prompt anchor: {_ensure_sentence(prompt_excerpt)}")
    return " ".join(_dedupe(parts))


def _prompt_excerpt(prompt_used: str) -> str:
    normalized = " ".join(prompt_used.split())
    if not normalized:
        return ""
    return shorten(normalized, width=_PROMPT_EXCERPT_WIDTH, placeholder="…")


def _ensure_sentence(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        return ""
    if cleaned.endswith((".", "!", "?")):
        return cleaned
    return f"{cleaned}."


def _dedupe(values: list[str]) -> list[str]:
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = " ".join(value.strip().lower().split())
        if not normalized or normalized in seen:
            continue
        deduped.append(value)
        seen.add(normalized)
    return deduped


def validate_composition(
    state: DesignStudyState,
    *,
    directory: Path,
    entity_id: str,
    entity_type: str,
    model: str,
    seed: str | None,
    positive_refs: list[str],
    negative_refs: list[str],
) -> CompositionContext:
    """Reject stale choices before appending a round or contacting the provider."""
    if state.entity_id != entity_id or state.entity_type != entity_type:
        raise HTTPException(400, "This study belongs to a different entity.")
    if model not in {"mock", GEMINI_IMAGE_MODEL} and not (
        is_google_imagen_model(model) or is_openai_image_model(model)
    ):
        raise HTTPException(400, f"Unsupported Design Study model: {model}. Choose another.")
    context = resolve_composition_context(
        state, positive_refs=positive_refs, negative_refs=negative_refs
    )
    names = [*context.positive_refs, *context.negative_refs]
    if seed is not None:
        find_round_image(state, seed)
        names.append(seed)
    for name in names:
        path = (directory / name).resolve()
        if path.parent != directory.resolve() or not path.is_file():
            raise HTTPException(400, f"Missing image: {name}. Remove or replace it.")
    return context


def _artifact_data_as_dict(data: Any) -> dict[str, Any]:
    if hasattr(data, "model_dump"):
        return data.model_dump()
    if isinstance(data, dict):
        return dict(data)
    return dict(data)


def _load_latest_artifact_data(
    store: ArtifactStore,
    *,
    artifact_type: str,
    entity_id: str,
) -> dict[str, Any] | None:
    refs = store.list_versions(artifact_type=artifact_type, entity_id=entity_id)
    if not refs:
        return None
    artifact = store.load_artifact(refs[-1])
    return _artifact_data_as_dict(artifact.data)


def load_bible_data(
    store: ArtifactStore,
    project_path: Path,
    entity_id: str,
) -> dict[str, Any] | None:
    """Load the latest bible data for an entity.

    entity_id is the full prefixed form: 'character_mariner'.
    Returns the bible data dict, or None if no bible or master_definition exists.
    """
    refs = store.list_versions(artifact_type="bible_manifest", entity_id=entity_id)
    if not refs:
        return None
    latest = max(refs, key=lambda r: r.version)
    manifest, _ = store.load_bible_entry(latest)

    # Find and load the master_definition file
    dir_path = (project_path / latest.path).parent
    for entry in manifest.files:
        if entry.purpose == "master_definition":
            filename = entry.filename
            master_path = dir_path / filename
            if master_path.exists():
                return json.loads(master_path.read_text(encoding="utf-8"))

    return None


def _load_project_config_data(store: ArtifactStore, project_path: Path) -> dict[str, Any]:
    """Load the latest project-level config data used for image prompt context."""
    data = _load_latest_artifact_data(
        store,
        artifact_type="project_config",
        entity_id="project",
    )
    if data is not None:
        return data

    project_json_path = project_path / "project.json"
    if project_json_path.exists():
        try:
            project_json = json.loads(project_json_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        return {
            "production_format": project_json.get("production_format"),
        }

    return {}


def load_prompt_context(
    store: ArtifactStore,
    project_path: Path,
) -> tuple[dict[str, Any] | None, Any]:
    look_and_feel_data = _load_latest_artifact_data(
        store,
        artifact_type="look_and_feel",
        entity_id="project",
    )
    intent_mood_data = _load_latest_artifact_data(
        store,
        artifact_type="intent_mood",
        entity_id="project",
    )
    creative_brief = build_visual_creative_brief(
        project_config_data=_load_project_config_data(store, project_path),
        intent_mood_data=intent_mood_data,
        project_manifest=InjectedAssetService(project_path).get_manifest(
            target_kind="project",
            target_id="project",
        ),
    )
    return look_and_feel_data, creative_brief
