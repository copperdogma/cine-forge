"""Screening turns, local observations and uncommitted suggestions."""

from typing import Literal

from pydantic import Field

from .conversation import Conversation
from .directorial_intent import Moment, Strict, Text


class Note(Strict):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    text: Text
    moment: Moment
    visit: int = Field(ge=0)
    elapsed_ms: int = Field(ge=0)
    speaker: Literal["director", "assistant"] = "director"
    source: Literal["typed", "microphone", "assistant"] = "typed"


class Proposal(Strict):
    note_id: str
    kind: Literal["preserve", "change", "question", "withdrawn"]
    subject: Text
    intent: Text
    reason: Text


class Advice(Strict):
    reply: Text
    proposals: list[Proposal] = Field(max_length=40)


class ScreeningRequest(Strict):
    notes: list[Note] = Field(min_length=1, max_length=500)
    purpose: Literal["ask", "review", "save"]
    include_frames: bool = False
    proposals: list[Proposal] = Field(default_factory=list, max_length=500)


class RecordOfScreening(Strict):
    transcript_id: str
    created_at: str
    notes: list[Note]
    proposals: list[Proposal]
    model: str | None
    frames: int


class ScreeningTranscript(Conversation):
    screening: RecordOfScreening
