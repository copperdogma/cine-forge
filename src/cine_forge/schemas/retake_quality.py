"""Audible evidence and non-binding checks for a single dialogue take."""

from typing import Literal

from pydantic import Field

from .directorial_intent import Strict, Text


class ListeningOpinion(Strict):
    model: Text
    decision: Literal["accept", "reject", "unsure"]
    evidence: Text


class RetakeMetrics(Strict):
    """Whole-take RMS levels in dBFS. Pitch is the median over voiced windows."""

    duration_seconds: float | None = Field(default=None, gt=0)
    reference_duration_seconds: float | None = Field(default=None, gt=0)
    duration_ratio: float | None = Field(default=None, gt=0)
    level_dbfs: float | None = None
    reference_level_dbfs: float | None = None
    level_delta_db: float | None = None
    pitch_hz: float | None = Field(default=None, gt=0)
    reference_pitch_hz: float | None = Field(default=None, gt=0)
    pitch_delta_semitones: float | None = None
    requested_semitones: float | None = None


class RetakeReview(Strict):
    """A pass clears these checks only. No action approves or buys a take."""

    action: Literal["pass", "review", "retry"]
    reasons: list[str]
    metrics: RetakeMetrics
    judgments: list[ListeningOpinion]
