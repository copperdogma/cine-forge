"""Design Study router — AI image generation for entity concept art.

Endpoints:
  POST /projects/{project_id}/design-study/{entity_id}/generate
  GET  /projects/{project_id}/design-study/{entity_id}
  POST /projects/{project_id}/design-study/{entity_id}/decide
  GET  /projects/{project_id}/design-study/{entity_id}/images/{filename}
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from cine_forge.ai.image import (
    ImageGenerationError,
    generate_image,
)
from cine_forge.api.routers.design_study_support import (
    apply_image_decision,
    find_round_image,
    load_bible_data,
    load_prompt_context,
    validate_composition,
)
from cine_forge.artifacts.store import ArtifactStore
from cine_forge.schemas import ArtifactMetadata, ArtifactRef
from cine_forge.schemas.design_study import (
    DesignStudyImage,
    DesignStudyRound,
    DesignStudyState,
    ImageDecision,
)
from cine_forge.services import PreferenceService
from cine_forge.services.design_study_backfill_store import (
    bible_dir,
    read_design_study_state,
    study_writer,
    write_design_study_state,
)
from cine_forge.services.design_study_failures import design_study_failure_from_exception
from cine_forge.services.injected_assets import manifest_entity_id
from cine_forge.services.still_image_prompt_compiler import build_image_prompt

if TYPE_CHECKING:
    from cine_forge.api.service import OperatorConsoleService

log = logging.getLogger(__name__)

router = APIRouter(prefix="/projects/{project_id}/design-study", tags=["design-study"])

_service: OperatorConsoleService | None = None

_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def set_service(svc: OperatorConsoleService) -> None:
    """Called by create_app to inject the service instance."""
    global _service  # noqa: PLW0603
    _service = svc


def _get_project_path(project_id: str) -> Path:
    if _service is None:
        raise HTTPException(status_code=500, detail="Design study router not initialized")
    return _service.require_project_path(project_id)


def _load_prompt_context_refs(store: ArtifactStore) -> dict[str, ArtifactRef]:
    refs: dict[str, ArtifactRef] = {}
    project_config_ref = store.latest_ref("project_config", "project")
    if project_config_ref is not None:
        refs["project_config"] = project_config_ref
    look_and_feel_ref = store.latest_ref("look_and_feel", "project")
    if look_and_feel_ref is not None:
        refs["look_and_feel"] = look_and_feel_ref
    intent_mood_ref = store.latest_ref("intent_mood", "project")
    if intent_mood_ref is not None:
        refs["intent_mood"] = intent_mood_ref
    project_manifest_ref = store.latest_ref(
        "injected_asset_manifest",
        manifest_entity_id("project", "project"),
    )
    if project_manifest_ref is not None:
        refs["project_references"] = project_manifest_ref
    return refs


def _build_preference_signal_lineage(
    store: ArtifactStore,
    *,
    entity_id: str,
    round_: DesignStudyRound,
) -> list[ArtifactRef]:
    lineage: list[ArtifactRef] = []
    bible_ref = store.latest_ref("bible_manifest", entity_id)
    if bible_ref is not None:
        lineage.append(bible_ref)
    prompt_context_refs = _load_prompt_context_refs(store)
    for source_name in round_.sources_used:
        ref = prompt_context_refs.get(source_name)
        if ref is not None:
            lineage.append(ref)
    return lineage


def _persist_visual_reference_image(
    store: ArtifactStore,
    *,
    entity_id: str,
    visual_reference_image: str | None,
) -> None:
    refs = store.list_versions(artifact_type="bible_manifest", entity_id=entity_id)
    if not refs:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No bible found for entity '{entity_id}'."
                " Run the world-building pipeline first."
            ),
        )

    latest_ref = refs[-1]
    manifest, _ = store.load_bible_entry(latest_ref)
    metadata = ArtifactMetadata(
        lineage=[latest_ref],
        intent="Update canonical visual reference image.",
        rationale=(
            "User selected a design-study image as the canonical downstream reference."
            if visual_reference_image
            else "User cleared the canonical downstream design-study reference."
        ),
        confidence=1.0,
        source="human",
        producing_module="operator_console.design_study",
    )
    store.save_bible_entry(
        entity_type=manifest.entity_type,
        entity_id=manifest.entity_id,
        display_name=manifest.display_name,
        files=[entry.model_dump(mode="json") for entry in manifest.files],
        data_files={},
        metadata=metadata,
        visual_reference_image=visual_reference_image,
    )


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class GenerateRequest(BaseModel):
    entity_type: Literal["character", "location", "prop"]
    count: Literal[1, 2, 4, 8] = 1
    directive: str | None = None
    positive_refs: list[str] = Field(default_factory=list)
    negative_refs: list[str] = Field(default_factory=list)
    seed_image_filename: str | None = None
    model: str = "gemini-nano-banana-2.1"


class DecideRequest(BaseModel):
    filename: str
    decision: ImageDecision
    guidance: str | None = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/{entity_id}/generate")
def generate_design_study(
    project_id: str,
    entity_id: str,
    body: GenerateRequest,
) -> DesignStudyState:
    """Generate one or more concept art images for an entity.

    Reads the entity bible, synthesizes a visual prompt, calls the selected image model,
    stores images in the bible folder, and returns updated DesignStudyState.
    """
    project_path = _get_project_path(project_id)
    store = ArtifactStore(project_dir=project_path)
    bib_dir = bible_dir(project_path, entity_id)

    # Load bible data for prompt synthesis
    bible_data = load_bible_data(store, project_path, entity_id)
    if bible_data is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No bible found for entity '{entity_id}'."
                " Run the world-building pipeline first."
            ),
        )

    with study_writer(bib_dir) as acquired:
        if not acquired:
            raise HTTPException(409, "Design study busy. Wait for the current operation.")
        return _generate_round(project_path, entity_id, body, store, bible_data)


def _generate_round(
    project_path: Path,
    entity_id: str,
    body: GenerateRequest,
    store: ArtifactStore,
    bible_data: dict,
) -> DesignStudyState:
    bib_dir = bible_dir(project_path, entity_id)
    state = read_design_study_state(project_path, entity_id, writer_owned=True) or DesignStudyState(
        entity_id=entity_id,
        entity_type=body.entity_type,
    )
    round_number = len(state.rounds) + 1
    composition_context = validate_composition(
        state,
        directory=bib_dir,
        entity_id=entity_id,
        entity_type=body.entity_type,
        model=body.model,
        seed=body.seed_image_filename,
        positive_refs=body.positive_refs,
        negative_refs=body.negative_refs,
    )

    look_and_feel_data, creative_brief = load_prompt_context(
        store,
        project_path,
    )
    learned_preferences_used = PreferenceService(project_path).build_prompt_context_for_entity(
        entity_id=entity_id,
        entity_type=body.entity_type,
    )
    prompt, sources_used = build_image_prompt(
        body.entity_type,
        bible_data,
        directive=body.directive,
        positive_reference_lines=composition_context.positive_reference_lines,
        negative_reference_lines=composition_context.negative_reference_lines,
        seed_image_filename=body.seed_image_filename,
        learned_preferences_lines=learned_preferences_used,
        look_and_feel_data=look_and_feel_data,
        creative_brief_data=creative_brief.model_dump(mode="json") if creative_brief else None,
    )

    # Generate images — persist the round before provider calls so the UI can poll progress.
    model_used = body.model
    round_ = DesignStudyRound(
        round_number=round_number,
        prompt=prompt,
        model=model_used,
        entity_type=body.entity_type,
        entity_id=entity_id,
        directive=body.directive,
        positive_refs=composition_context.positive_refs,
        negative_refs=composition_context.negative_refs,
        seed_image_filename=body.seed_image_filename,
        sources_used=sources_used,
        learned_preferences_used=learned_preferences_used,
        creative_brief_preview=creative_brief,
        count=body.count,
        status="generating",
        images=[],
    )
    state.rounds.append(round_)
    state.last_updated = datetime.now()
    write_design_study_state(project_path, entity_id, state)

    for idx in range(body.count):
        try:
            image_bytes, model_used = generate_image(
                prompt=prompt,
                entity_type=body.entity_type,
                model=body.model,
            )
        except ImageGenerationError as exc:
            failure = design_study_failure_from_exception(
                exc,
                prompt=prompt,
                model=model_used,
                failed_image_index=idx + 1,
                requested_count=body.count,
            )
            round_.model = failure.model
            round_.status = "failed"
            round_.failure = failure
            state.last_updated = datetime.now()
            write_design_study_state(project_path, entity_id, state)
            log.error("Image generation failed for %s: %s", entity_id, failure.operator_message)
            return JSONResponse(
                status_code=502,
                content={
                    "code": "design_study_generation_failed",
                    "message": failure.operator_message,
                    "hint": (
                        "The failed round was saved in the design study state "
                        "with provider, model, request, and prompt context."
                    ),
                },
            )

        filename = f"design_study_r{round_number}_img{idx + 1}.jpg"
        image_path = bib_dir / filename
        image_path.write_bytes(image_bytes)

        round_.model = model_used
        round_.images.append(
            DesignStudyImage(
                filename=filename,
                decision="pending",
                prompt_used=prompt,
                model=model_used,
                round_number=round_number,
            )
        )
        state.last_updated = datetime.now()
        write_design_study_state(project_path, entity_id, state)
        log.info("Saved design study image: %s/%s", entity_id, filename)

    round_.status = "completed"
    round_.failure = None
    state.last_updated = datetime.now()
    write_design_study_state(project_path, entity_id, state)

    return state


@router.get("/{entity_id}")
async def get_design_study(project_id: str, entity_id: str) -> DesignStudyState:
    """Return the current design study state for an entity."""
    project_path = _get_project_path(project_id)
    state = read_design_study_state(project_path, entity_id)
    if state is None:
        raise HTTPException(
            status_code=404,
            detail=f"No design study found for entity '{entity_id}'.",
        )
    return state


@router.post("/{entity_id}/decide")
async def decide_design_study(
    project_id: str,
    entity_id: str,
    body: DecideRequest,
) -> dict[str, bool]:
    """Record a user decision on a specific image.

    Updates the image's decision field in the design study state.
    When decision is 'selected_final', sets selected_final_filename on the state.
    """
    project_path = _get_project_path(project_id)
    bib_dir = bible_dir(project_path, entity_id)
    if not bib_dir.is_dir():
        raise HTTPException(404, f"No design study found for '{entity_id}'.")
    with study_writer(bib_dir) as acquired:
        if not acquired:
            raise HTTPException(409, "Design study busy. Wait for the current operation.")
        return _record_decision(project_path, entity_id, body)


def _record_decision(project_path: Path, entity_id: str, body: DecideRequest) -> dict[str, bool]:
    state = read_design_study_state(project_path, entity_id, writer_owned=True)
    if state is None:
        raise HTTPException(status_code=404, detail=f"No design study found for '{entity_id}'.")

    previous_selected_final = state.selected_final_filename
    previous_selected_final_source = state.selected_final_source
    round_, image, auto_cleared_final_filename = apply_image_decision(
        state,
        filename=body.filename,
        decision=body.decision,
        guidance=body.guidance,
    )

    store = ArtifactStore(project_dir=project_path)
    if body.decision == "selected_final":
        state.selected_final_source = "human"
    elif state.selected_final_filename != previous_selected_final:
        state.selected_final_source = "human" if state.selected_final_filename else None

    if (
        state.selected_final_filename != previous_selected_final
        or state.selected_final_source != previous_selected_final_source
    ):
        _persist_visual_reference_image(
            store,
            entity_id=entity_id,
            visual_reference_image=state.selected_final_filename,
        )

    state.last_updated = datetime.now()
    write_design_study_state(project_path, entity_id, state)

    preference_service = PreferenceService(project_path)
    if preference_service.get_settings().enabled:
        preference_service.record_design_study_signal(
            entity_id=entity_id,
            entity_type=state.entity_type,
            round_number=round_.round_number,
            image_filename=image.filename,
            decision=image.decision,
            guidance=image.guidance,
            round_directive=round_.directive,
            prompt_used=image.prompt_used,
            prompt_sources_used=round_.sources_used,
            model=image.model,
            lineage_refs=_build_preference_signal_lineage(
                store,
                entity_id=entity_id,
                round_=round_,
            ),
        )
        if (
            auto_cleared_final_filename is not None
            and auto_cleared_final_filename != body.filename
        ):
            cleared_round, cleared_image = find_round_image(state, auto_cleared_final_filename)
            preference_service.record_design_study_signal(
                entity_id=entity_id,
                entity_type=state.entity_type,
                round_number=cleared_round.round_number,
                image_filename=cleared_image.filename,
                decision=cleared_image.decision,
                guidance=cleared_image.guidance,
                round_directive=cleared_round.directive,
                prompt_used=cleared_image.prompt_used,
                prompt_sources_used=cleared_round.sources_used,
                model=cleared_image.model,
                lineage_refs=_build_preference_signal_lineage(
                    store,
                    entity_id=entity_id,
                    round_=cleared_round,
                ),
            )
    return {"updated": True}


@router.get("/{entity_id}/images/{filename}")
async def get_design_study_image(
    project_id: str,
    entity_id: str,
    filename: str,
) -> FileResponse:
    """Serve a binary design study image from the bible folder."""
    project_path = _get_project_path(project_id)
    bib_dir = bible_dir(project_path, entity_id).resolve()

    # Validate extension
    suffix = Path(filename).suffix.lower()
    if suffix not in _IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported image extension: {suffix}")

    # Security: resolve and confirm within bible dir
    image_path = (bib_dir / filename).resolve()
    if not image_path.is_relative_to(bib_dir):
        raise HTTPException(status_code=400, detail="Invalid filename.")

    if not image_path.exists():
        raise HTTPException(status_code=404, detail=f"Image '{filename}' not found.")

    media_type = "image/jpeg" if suffix in {".jpg", ".jpeg"} else f"image/{suffix.lstrip('.')}"
    return FileResponse(path=str(image_path), media_type=media_type)
