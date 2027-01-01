"""The discussion endpoint deliberately has no editing or generation tools."""

from collections.abc import Callable

from fastapi import APIRouter, Query

from cine_forge.ai.errors import LLMCallError
from cine_forge.api.exceptions import ServiceError
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.screening import RecordOfScreening, ScreeningRequest
from cine_forge.services import screening


def screening_router(get_store: Callable[[str], ArtifactStore]) -> APIRouter:
    router = APIRouter(prefix="/screenings")

    @router.get("")
    def history(project_id: str, cut_version: int = Query(gt=0)) -> list[RecordOfScreening]:
        return screening.history(get_store(project_id), cut_version)

    @router.post("")
    def submit(project_id: str, body: ScreeningRequest) -> RecordOfScreening:
        try:
            return screening.submit(get_store(project_id), body)
        except LLMCallError as exc:
            raise ServiceError(
                "screening_unavailable",
                "Assistant unavailable. Your draft is intact. Retry or save without AI.",
                status_code=503,
            ) from exc
        except LookupError as exc:
            raise ServiceError("cut_unavailable", str(exc), status_code=404) from exc
        except ValueError as exc:
            raise ServiceError("invalid_screening", str(exc), status_code=422) from exc

    return router
