"""Explicit director actions for casting and table reads."""

import subprocess
import wave
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from fastapi import APIRouter

from cine_forge.api.exceptions import ServiceError
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.casting import Audition, CastingEdit, ReadBook, Take
from cine_forge.services import casting


@contextmanager
def audio_errors() -> Iterator[None]:
    try:
        yield
    except casting.StaleRead as exc:
        raise ServiceError("stale_read", str(exc), status_code=409) from exc
    except LookupError as exc:
        raise ServiceError("audio_unavailable", str(exc), status_code=404) from exc
    except ValueError as exc:
        raise ServiceError("invalid_read", str(exc), status_code=422) from exc
    except (OSError, wave.Error, subprocess.SubprocessError) as exc:
        raise ServiceError(
            "audio_failed", "Could not process the audio. Check the source file.", status_code=422
        ) from exc


def casting_router(get_store: Callable[[str], ArtifactStore]) -> APIRouter:
    router = APIRouter(prefix="/casting")

    @router.get("")
    def book(project_id: str) -> ReadBook:
        with audio_errors():
            return casting.book(get_store(project_id))

    @router.post("/edit")
    def edit(project_id: str, body: CastingEdit) -> ReadBook:
        with audio_errors():
            return casting.edit(get_store(project_id), body)

    @router.post("/takes")
    def audition(project_id: str, body: Audition) -> Take:
        with audio_errors():
            return casting.audition(get_store(project_id), body)

    return router
