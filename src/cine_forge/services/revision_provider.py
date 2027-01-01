"""Preflight and submit isolated trials through the priced video transport."""

from dataclasses import replace
from pathlib import Path

import yaml

from cine_forge.ai.video import (
    VideoGenerationError,
    VideoGenerationRequest,
    VideoGenerationResult,
    _validate_priced_request,
    generate_video,
)
from cine_forge.ai.video_pricing import (
    VideoPricingError,
    resolve_video_price,
    validate_video_target,
)
from cine_forge.artifacts import ArtifactStore
from cine_forge.modules.generation.render_adapter_v1.accounting import (
    aggregate_receipts,
    record_media_receipts,
)
from cine_forge.modules.generation.render_adapter_v1.request_shaping import (
    _shape_generation_request,
)
from cine_forge.modules.generation.render_adapter_v1.resolved_inputs import _resolve_resolution
from cine_forge.modules.generation.render_adapter_v1.support import (
    ENGINE_PACK_DIR,
    load_engine_pack,
)
from cine_forge.schemas.media_cost import CostReceipt
from cine_forge.schemas.models import ArtifactMetadata, ArtifactRef, CostRecord
from cine_forge.schemas.preview import MediaFile
from cine_forge.schemas.render import (
    CompiledRenderPrompt,
    EnginePack,
    GeneratedVideoArtifact,
    RenderPromptSection,
    RenderResolvedInput,
)
from cine_forge.schemas.render_revision import Delivery, RevisionPlan, RevisionRequest


def packs() -> list[str]:
    """Exclude retired packs even when older cuts still have their prompts."""
    available = []
    for path in sorted(ENGINE_PACK_DIR.glob("*.yaml")):
        pack = EnginePack.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        try:
            validate_video_target(provider=pack.provider, model=pack.target_model)
        except VideoPricingError:
            continue
        available.append(pack.pack_id)
    return available


def _prompt(store: ArtifactStore, source: GeneratedVideoArtifact) -> CompiledRenderPrompt:
    ref = source.prompt_ref
    path = (store.project_dir / ref.path).resolve()
    if (
        ref.artifact_type != "render_prompt"
        or not path.is_relative_to(store.project_dir.resolve())
        or not path.is_file()
        or ref not in store.list_versions("render_prompt", ref.entity_id)
    ):
        raise ValueError("Original render prompt unavailable.")
    original = CompiledRenderPrompt.model_validate(store.load_artifact(ref).data)
    if original.scene_id != source.scene_id or original.render_clip_id != source.render_clip_id:
        raise ValueError("Original prompt belongs to a different clip.")
    return original


def _inputs(
    root: Path, source: GeneratedVideoArtifact, target: str, blockers: list[str]
) -> list[RenderResolvedInput]:
    inputs = []
    for item in source.resolved_inputs:
        required = item.required or item.lock_status == "hard_locked"
        path = (root / item.relative_path).resolve() if item.relative_path else None
        available = path and path.is_relative_to(root.resolve()) and path.is_file()
        if required and not available:
            blockers.append(f"Missing locked reference: {item.label}.")
        if required and target == "text":
            blockers.append(f"Text alone cannot supply the locked reference: {item.label}.")
        inputs.append(
            item.model_copy(
                update={
                    "used_as": "prompt_context"
                    if available and target == "references"
                    else "unsupported",
                    "required": required,
                    "relative_path": item.relative_path if available else None,
                }
            )
        )
    return inputs


def _shape(
    store: ArtifactStore,
    source: GeneratedVideoArtifact,
    request: RevisionRequest,
    instructions: str,
    duration: float,
    pack: EnginePack,
) -> tuple[Delivery, VideoGenerationRequest]:
    if request.target not in ("text", "references"):
        raise ValueError("Choose a provider trial.")
    blockers: list[str] = []
    limitations = [
        "Check movement, expression and lip sync after generation.",
        "The trial keeps the original soundtrack and discards generated audio.",
    ]
    if duration not in pack.limits.supported_durations_seconds:
        blockers.append(f"{pack.pack_id} cannot deliver the exact {duration:g}s slot.")
    if source.aspect_ratio not in pack.limits.supported_aspect_ratios:
        blockers.append(f"{pack.pack_id} cannot preserve the {source.aspect_ratio} aspect ratio.")
    limit = pack.request_defaults.get("max_prompt_chars")
    if limit and len(instructions) > int(limit):
        blockers.append(f"The combined instructions exceed {limit} characters. Shorten them.")
    resolution, note = _resolve_resolution(
        requested_resolution=source.resolution, engine_pack=pack, aspect_ratio=source.aspect_ratio
    )
    if note:
        limitations.append(note)
    inputs = _inputs(store.project_dir, source, request.target, blockers)
    outbound = VideoGenerationRequest(
        instructions, round(duration), resolution, source.aspect_ratio
    )
    if request.target == "references":
        try:
            shaped, inputs, notes = _shape_generation_request(
                engine_pack=pack,
                project_dir=store.project_dir,
                resolved_inputs=inputs,
                duration_seconds=outbound.duration_seconds,
                resolution=resolution,
                aspect_ratio=source.aspect_ratio,
            )
            outbound = replace(shaped, prompt=instructions)
            limitations.extend(notes)
        except ValueError as exc:
            blockers.append(str(exc))
        if not (outbound.first_frame or outbound.last_frame or outbound.reference_images):
            blockers.append("No media would be sent. This request would be text only.")
    for item in inputs:
        if item.used_as == "prompt_context":
            item.used_as = "unsupported"
    estimate = None
    try:
        price = resolve_video_price(
            provider=pack.provider, model=pack.target_model, resolution=resolution
        )
        _validate_priced_request(outbound)
        estimate = round(price.unit_price_usd * duration, 6)
    except VideoPricingError as exc:
        blockers.append(str(exc))
    return Delivery(
        renderer=pack.pack_id,
        instructions=instructions,
        inputs=inputs,
        limitations=limitations,
        blockers=blockers,
        parameters={
            "provider": pack.provider,
            "model": pack.target_model,
            "duration_seconds": duration,
            "resolution": resolution,
            "aspect_ratio": source.aspect_ratio,
            "estimated_cost_usd": estimate,
        },
    ), outbound


def prepare(
    store: ArtifactStore,
    source: GeneratedVideoArtifact,
    request: RevisionRequest,
    direction: str,
    duration: float,
) -> Delivery:
    available = packs()
    if not available:
        raise ValueError("No qualified renderer available.")
    pack = load_engine_pack(request.pack or available[0])
    try:
        original = _prompt(store, source)
    except ValueError as exc:
        return Delivery(
            renderer=pack.pack_id,
            instructions=direction,
            inputs=[],
            limitations=[],
            blockers=[str(exc)],
        )
    instructions = f"{original.prompt_text}\n\nDirector’s revision for this take:\n{direction}"
    return _shape(store, source, request, instructions, duration, pack)[0]


def _submit(
    store: ArtifactStore,
    pack: EnginePack,
    outbound: VideoGenerationRequest,
    trial: str,
    prompt_ref: ArtifactRef,
    scene_id: str,
) -> tuple[VideoGenerationResult, list[CostReceipt]]:
    receipts: list[CostReceipt] = []
    try:
        result = generate_video(request=outbound, engine_pack=pack)
        if not result.cost_receipts:
            raise VideoGenerationError(
                "Missing video receipt",
                submission_uncertain=True,
                provider_job_id=result.provider_job_id or result.request_id,
            )
        record_media_receipts(receipts, result.cost_receipts, scene_id=scene_id, entity_id=trial)
        return result, receipts
    except VideoGenerationError as exc:
        record_media_receipts(receipts, exc.cost_receipts, scene_id=scene_id, entity_id=trial)
        if exc.submission_uncertain and not receipts:
            receipts.append(
                CostReceipt(
                    receipt_id=f"unaccounted-video:{trial}",
                    component="video",
                    provider=pack.provider,
                    model=pack.target_model,
                    status="uncertain",
                    provider_job_id=exc.provider_job_id,
                    scene_id=scene_id,
                    entity_id=trial,
                    reason="Video submission could not be accounted for.",
                )
            )
        warning = " Check possible charges before retrying." if receipts else ""
        raise ValueError("The renderer could not complete the trial." + warning) from exc
    finally:
        # Preserve incurred or uncertain charges even if writing/validating the media fails.
        for index, receipt in enumerate(receipts):
            store.save_artifact(
                "trial_cost_receipt",
                f"{trial}-{index}",
                receipt.model_dump(mode="json"),
                ArtifactMetadata(
                    lineage=[prompt_ref],
                    intent="Record the trial submission",
                    rationale="Account for provider costs independently of cut acceptance.",
                    source="code",
                    confidence=1,
                    producing_module="render_revision",
                    cost_data=receipt.cost,
                ),
            )


def generate(
    store: ArtifactStore,
    source: GeneratedVideoArtifact,
    plan: RevisionPlan,
    trial_id: str,
    output: Path,
) -> GeneratedVideoArtifact:
    if plan.delivery.blockers:
        raise ValueError("Resolve trial blockers before rendering.")
    if not output.resolve().is_relative_to(store.project_dir.resolve()) or output.exists():
        raise ValueError("Trial requires a new project-local file.")
    pack = load_engine_pack(plan.delivery.renderer)
    duration = plan.slot.end - plan.slot.start
    planned, outbound = _shape(
        store,
        source,
        plan.request,
        plan.delivery.instructions,
        duration,
        pack,
    )
    # The project adds human review cautions beyond the renderer's own limitations.
    if (
        planned != plan.delivery.model_copy(update={"limitations": planned.limitations})
        or planned.blockers
    ):
        raise ValueError("The renderer request changed. Review the plan again.")
    original = _prompt(store, source)
    section = RenderPromptSection(
        section_id="render_revision",
        title="Director’s revision",
        body=outbound.prompt.removeprefix(original.prompt_text).strip(),
    )
    prompt = CompiledRenderPrompt.model_validate(
        {
            **original.model_dump(),
            "prompt_text": outbound.prompt,
            "target_provider": pack.provider,
            "target_model": pack.target_model,
            "engine_pack_id": pack.pack_id,
            "compiler_model": "code",
            "requested_duration_seconds": duration,
            "resolved_duration_seconds": duration,
            "resolution": outbound.resolution,
            "provider_params": outbound.provider_params,
            "resolved_inputs": planned.inputs,
            "preview_provenance": None,
            "sections": [*original.sections, section],
            "completeness": original.completeness.model_copy(update={"notes": planned.limitations}),
        }
    )
    lineage = [plan.base, plan.slot.source, source.prompt_ref]
    if trial_plan := store.latest_ref("trial_plan", trial_id):
        lineage.append(trial_plan)
    output.parent.mkdir(parents=True, exist_ok=True)
    prompt_ref = store.save_artifact(
        "render_prompt",
        trial_id,
        prompt.model_dump(mode="json"),
        ArtifactMetadata(
            lineage=lineage,
            intent=plan.request.change,
            rationale="Isolated renderer submission",
            source="hybrid",
            confidence=1,
            producing_module="render_revision",
            annotations={"fingerprint": plan.fingerprint},
        ),
    )
    result, receipts = _submit(store, pack, outbound, trial_id, prompt_ref, source.scene_id)
    with output.open("xb") as stream:
        stream.write(result.video_bytes)
    job = result.request_id or result.provider_job_id
    cost = aggregate_receipts(receipts, model=result.model_used)
    return GeneratedVideoArtifact.model_validate(
        {
            **source.model_dump(),
            "prompt_ref": prompt_ref,
            "video": MediaFile(
                relative_path=str(output.relative_to(store.project_dir)),
                media_type=result.media_type,
                duration_seconds=duration,
            ),
            "duration_seconds": duration,
            "resolution": outbound.resolution,
            "target_provider": pack.provider,
            "target_model": result.model_used,
            "engine_pack_id": pack.pack_id,
            "generation_params": planned.parameters,
            "request_id": job,
            "resolved_inputs": planned.inputs,
            "preview_provenance": None,
            "cost": CostRecord.model_validate({**cost, "request_id": job}),
            "cost_is_complete": any(r.component == "video" for r in receipts)
            and all(r.status == "estimated" for r in receipts),
            "cost_receipts": receipts,
            "notes": planned.limitations,
        }
    )
