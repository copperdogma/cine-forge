"""Offline assertions at the trial / priced transport boundary."""

import json
from unittest.mock import Mock

import pytest

from cine_forge.ai import video
from cine_forge.schemas.media_cost import CostReceipt
from cine_forge.schemas.render import CompiledRenderPrompt, RenderResolvedInput
from cine_forge.schemas.render_revision import RevisionPlan, RevisionRequest, Slot
from cine_forge.services import revision_provider as provider
from tests.render_fixtures import seed_generated_video_project

pytestmark = pytest.mark.unit
TRIAL = "trial-" + "b" * 32


@pytest.fixture
def sample(tmp_path, monkeypatch):
    seeded = seed_generated_video_project(tmp_path)
    store, source = seeded["store"], seeded["generated_video"]
    source_ref = seeded["generated_video_ref"]
    request = RevisionRequest(cut_version=1, slot=0, change="Move closer", target="text")
    delivery = provider.prepare(store, source, request, "Move closer. Keep her glance.", 4)
    delivery.limitations.append("Check continuity.")
    plan = RevisionPlan(
        request=request,
        base=source_ref,
        delivery=delivery,
        choices=[],
        shots=[],
        fingerprint="id",
        slot=Slot(index=0, scene=source.scene_id, clip=None, start=0, end=4, source=source_ref),
    )
    monkeypatch.setattr(video, "require_env", lambda name: "offline")
    monkeypatch.setattr(video, "_request_json", Mock(side_effect=AssertionError("unexpected job")))
    monkeypatch.setattr(video, "_request_bytes", Mock(return_value=b"new trial media"))
    return store, source, plan, store.project_dir / "trials" / "take.mp4"


def test_trial_matches_planned_payload_and_records_job_without_selecting_it(sample, monkeypatch):
    store, source, plan, output = sample
    assert "xai_grok_imagine_video" in provider.packs()
    assert "google_veo31" not in provider.packs()
    assert plan.delivery.instructions.startswith("Keep the scene coherent")
    assert plan.delivery.instructions.endswith("Keep her glance.")
    assert not plan.delivery.blockers
    submit = Mock(
        side_effect=[
            {"request_id": "paid-job"},
            {"status": "done", "video": {"url": "https://example.org/video", "duration": 4}},
        ]
    )
    monkeypatch.setattr(video, "_request_json", submit)
    track = store.latest_ref("track_manifest", "project")
    trial = provider.generate(store, source, plan, TRIAL, output)
    assert output.read_bytes() == b"new trial media"
    assert submit.call_count == 2
    payload = json.loads(submit.call_args_list[0].kwargs["body"])
    params = plan.delivery.parameters
    assert payload == {
        "duration": 4,
        "resolution": params["resolution"],
        "aspect_ratio": source.aspect_ratio,
        "model": params["model"],
        "prompt": plan.delivery.instructions,
    }
    assert trial.cost_is_complete and trial.request_id == "paid-job"
    assert trial.cost.estimated_cost_usd == params["estimated_cost_usd"] > 0
    assert trial.cost_receipts[0].entity_id == TRIAL
    assert trial.prompt_ref.entity_id == TRIAL
    assert store.latest_ref("render_prompt", source.scene_id) == source.prompt_ref
    saved = store.load_artifact(trial.prompt_ref)
    assert source.prompt_ref in saved.metadata.lineage
    assert CompiledRenderPrompt.model_validate(saved.data).prompt_text == payload["prompt"]
    assert store.latest_ref("track_manifest", "project") == track
    assert store.latest_ref("generated_video", TRIAL) is None


def test_uncertain_submission_persists_attributed_charge_without_media(sample, monkeypatch):
    store, source, plan, output = sample
    submit = Mock(side_effect=video.VideoGenerationError("Timeout"))
    monkeypatch.setattr(video, "_request_json", submit)
    with pytest.raises(ValueError, match="charges"):
        provider.generate(store, source, plan, TRIAL, output)
    submit.assert_called_once()
    assert not output.exists()
    receipt = store.latest_ref("trial_cost_receipt", TRIAL + "-0")
    data = CostReceipt.model_validate(store.load_artifact(receipt).data)
    assert data.entity_id == TRIAL and data.scene_id == source.scene_id
    assert data.status == "uncertain" and data.cost is None and data.quantity == 4


def test_reference_request_never_falls_back_silently(sample):
    store, source, plan, output = sample
    plan.request.target = "references"
    plan.delivery = provider.prepare(store, source, plan.request, "Hold", 4)
    assert any("text only" in reason for reason in plan.delivery.blockers)
    with pytest.raises(ValueError, match="blockers"):
        provider.generate(store, source, plan, TRIAL, output)
    assert store.latest_ref("render_prompt", TRIAL) is None


@pytest.mark.parametrize("target", ["text", "references"])
def test_locked_reference_cannot_be_dropped_even_if_file_disappeared(sample, target):
    store, source, plan, _ = sample
    source.resolved_inputs = [
        RenderResolvedInput(
            input_id="rose",
            kind="character_injected_image",
            label="Rose",
            relative_path="missing.jpg",
            lock_status="hard_locked",
            used_as="input_reference",
        )
    ]
    plan.request.target = target
    delivery = provider.prepare(store, source, plan.request, "Hold", 4)
    assert delivery.inputs[0].used_as == "unsupported"
    assert delivery.inputs[0].relative_path is None
    assert any("Missing locked reference: Rose" in reason for reason in delivery.blockers)


def test_no_truncation_normalization_or_unpriced_submission(sample):
    store, source, plan, output = sample
    delivery = provider.prepare(store, source, plan.request, "x" * 4097, 4.3)
    assert any("characters" in message for message in delivery.blockers)
    assert any("4.3s" in message for message in delivery.blockers)
    plan.request.pack = "google_veo31"
    assert provider.prepare(store, source, plan.request, "Hold", 4).blockers
    plan.delivery.parameters["estimated_cost_usd"] = 0
    with pytest.raises(ValueError, match="request changed"):
        provider.generate(store, source, plan, TRIAL, output)


@pytest.mark.parametrize("short_picture", [False, True], ids=["full-picture", "short-picture"])
def test_trial_service_checks_picture_before_restoring_sound(tmp_path, monkeypatch, short_picture):
    """The HTTP mock stands in for a new picture. Cut assembly and sound mux are real."""
    import subprocess

    from cine_forge.modules.timeline.final_output_v1.main import run_module
    from cine_forge.schemas.models import ArtifactMetadata
    from cine_forge.schemas.render_revision import Generate
    from cine_forge.services import render_revision, revision_plan
    from tests.render_fixtures import seed_final_output_project

    store = seed_final_output_project(tmp_path)["store"]
    output = run_module(inputs={}, params={}, context={"project_dir": str(store.project_dir)})
    cut = output["artifacts"][0]
    base = store.save_artifact(
        "final_output", "project", cut["data"], ArtifactMetadata.model_validate(cut["metadata"])
    )
    request = RevisionRequest(cut_version=1, slot=0, change="Move closer", target="text")
    plan = revision_plan.plan(store, request)
    assert not plan.delivery.blockers
    original = revision_plan.source_video(store, plan.slot)
    path = store.project_dir / original.video.relative_path
    media = tmp_path / "provider.mp4"
    if short_picture:
        # The container still spans four seconds because its audio is intact.
        streams = [
            "-vf",
            "trim=duration=2",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-c:a",
            "copy",
        ]
    else:
        streams = ["-an", "-c:v", "copy"]
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), *streams, str(media)], check=True)
    monkeypatch.setattr(video, "require_env", lambda name: "offline")
    monkeypatch.setattr(
        video,
        "_request_json",
        Mock(
            side_effect=[
                {"request_id": "trial-job"},
                {"status": "done", "video": {"url": "https://example.org/video", "duration": 4}},
            ]
        ),
    )
    monkeypatch.setattr(video, "_request_bytes", Mock(return_value=media.read_bytes()))
    body = Generate(request=request, fingerprint=plan.fingerprint, allow_provider=True)
    if short_picture:
        with pytest.raises(ValueError, match="timing"):
            render_revision.generate(store, body)
        assert not list((store.project_dir / "artifacts/trial_media").glob("*/take.mp4"))
        assert store.list_entities("trial_cost_receipt")
        assert not store.list_entities("render_trial")
        assert store.latest_ref("final_output", "project") == base
        return
    trial = render_revision.generate(store, body)
    assert trial.request_id == "trial-job"
    assert trial.cost_usd == plan.delivery.parameters["estimated_cost_usd"]
    prompt = store.latest_ref("render_prompt", trial.id)
    assert store.latest_ref("trial_plan", trial.id) in store.load_artifact(prompt).metadata.lineage
    assert store.latest_ref("final_output", "project") == base

    def audio(file):
        return subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(file),
                "-map",
                "0:a:0",
                "-c:a",
                "copy",
                "-f",
                "hash",
                "-hash",
                "sha256",
                "-",
            ]
        )

    assert audio(store.project_dir / trial.media) == audio(path)
