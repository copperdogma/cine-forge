"""Transient transcript of a single browser-delimited utterance."""

from typing import Literal

from pydantic import BaseModel, Field


class SpeechSegment(BaseModel):
    """Seconds relative to the uploaded audio, independent of the film playhead."""

    start: float = 0.0
    end: float = Field(gt=0, allow_inf_nan=False)
    text: str = Field(min_length=1)


class UtteranceTranscript(BaseModel):
    timing: Literal["clip"] = "clip"
    segments: list[SpeechSegment]
