"""Explicitly submitted commentary. No audio or transcript is stored here."""

from collections.abc import Callable

from fastapi import APIRouter, Response, UploadFile

from cine_forge.ai.screening_audio import MAX_BYTES, TranscriptionError, transcribe
from cine_forge.api.exceptions import ServiceError
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.screening_audio import UtteranceTranscript


def audio_router(get_store: Callable[[str], ArtifactStore]) -> APIRouter:
    router = APIRouter()

    @router.post("/screenings/transcribe")
    def transcribe_comment(
        project_id: str,
        audio: UploadFile,
        response: Response,
    ) -> UtteranceTranscript:
        get_store(project_id)
        response.headers["Cache-Control"] = "no-store"
        try:
            return transcribe(audio.file.read(MAX_BYTES + 1), audio.content_type or "")
        except TranscriptionError as exc:
            raise ServiceError("transcription_failed", str(exc), status_code=exc.status) from None

    return router
