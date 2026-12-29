"""Historical inputs must survive submission, or fail before any spend."""

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from cine_forge.api.app import create_app
from tests.integration.test_api_design_study import _FAKE_JPEG, _create_mock_bible


@pytest.mark.integration
def test_reuse_inputs_and_reject_stale_drafts(tmp_path: Path) -> None:
    client = TestClient(create_app(workspace_root=Path(__file__).resolve().parents[2]))
    project = tmp_path / "study"
    created = client.post("/api/projects/new", json={"project_path": str(project)})
    entity = "character_mariner"
    _create_mock_bible(project, entity)
    url = f"/api/projects/{created.json()['project_id']}/design-study/{entity}"
    base = {"entity_type": "character", "model": "gpt-image-1"}
    with patch(
        "cine_forge.api.routers.design_study.generate_image",
        return_value=(_FAKE_JPEG, base["model"]),
    ) as provider:
        first = client.post(f"{url}/generate", json={**base, "count": 4})
        a, b, c, d = [im["filename"] for im in first.json()["rounds"][0]["images"]]
        draft = dict(
            base,
            positive_refs=[b, a],
            negative_refs=[c],
            seed_image_filename=d,
            count=1,
            directive="Daylight",
        )
        assert client.post(f"{url}/generate", json=draft).is_success
        for name, decision in [(a, "favorite"), (b, "seed_for_variants")]:
            assert client.post(
                f"{url}/decide",
                json={
                    "filename": name,
                    "decision": decision,
                },
            ).is_success
        before = client.get(url).json()["rounds"]
        provider.reset_mock()
        edited = {**draft, "directive": "Moonlight"}
        assert client.post(f"{url}/generate", json=edited).is_success
        provider.assert_called_once()
        assert "reference_image_paths" not in provider.call_args.kwargs
        assert "Moonlight" in provider.call_args.kwargs["prompt"]
        saved = client.get(url).json()
        assert saved["rounds"][:-1] == before
        assert {k: saved["rounds"][-1][k] for k in edited} == edited

        provider.reset_mock()
        for invalid in [
            {"model": "retired"},
            {"count": 3},
            {"entity_type": "prop"},
            {"seed_image_filename": "other.jpg"},
            {"positive_refs": [c]},
        ]:
            assert client.post(f"{url}/generate", json={**draft, **invalid}).is_client_error
        for filename in [d, a, c]:
            path = project / "artifacts" / "bibles" / entity / filename
            path.unlink()
            failed = client.post(f"{url}/generate", json=draft)
            assert failed.status_code == 400 and filename in failed.text
            path.write_bytes(_FAKE_JPEG)
        assert client.get(url).json() == saved
        provider.assert_not_called()


@pytest.mark.integration
def test_interruption_preserves_progress_and_allows_one_retry(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    def open_client() -> TestClient:
        return TestClient(
            create_app(workspace_root=Path.cwd(), enable_startup_dependency_checks=False),
            raise_server_exceptions=False,
        )

    client = open_client()
    project = tmp_path / "restart"
    created = client.post("/api/projects/new", json={"project_path": str(project)})
    entity = "character_mariner"
    _create_mock_bible(project, entity)
    url = f"/api/projects/{created.json()['project_id']}/design-study/{entity}"
    body = {"entity_type": "character", "model": "gpt-image-1"}
    image = (_FAKE_JPEG, body["model"])
    started, release = Event(), Event()

    def delayed(**kwargs: object) -> tuple[bytes, str]:
        started.set()
        assert release.wait(10)
        return image

    with patch("cine_forge.api.routers.design_study.generate_image") as provider:
        provider.side_effect = [image, image, OSError("interrupted")]
        assert client.post(f"{url}/generate", json=body).status_code == 200
        assert client.post(f"{url}/generate", json={**body, "count": 2}).status_code == 500
        client = open_client()
        assert client.post("/api/projects/open", json={"project_path": str(project)}).is_success
        recovered = client.get(url).json()["rounds"]
        assert [r["status"] for r in recovered] == ["completed", "failed"]
        assert len(recovered[1]["images"]) == 1
        assert provider.call_count == 3

        provider.reset_mock()
        provider.side_effect = delayed
        with ThreadPoolExecutor(max_workers=1) as pool:
            request = pool.submit(client.post, f"{url}/generate", json=body)
            try:
                assert started.wait(5)
                live = client.get(url).json()["rounds"]
                assert live[:-1] == recovered
                assert live[-1]["status"] == "generating"
                assert client.post(f"{url}/generate", json=body).status_code == 409
                decision = {"filename": live[0]["images"][0]["filename"], "decision": "favorite"}
                assert client.post(f"{url}/decide", json=decision).status_code == 409
            finally:
                release.set()
            assert request.result().status_code == 200
        final = client.get(url).json()["rounds"]
        assert final[:-1] == recovered
        assert final[-1]["status"] == "completed"
        provider.assert_called_once()
