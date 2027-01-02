"""Provider evidence and director-facing state for one generated performance."""

from typing import Literal

from pydantic import Field

from .directorial_intent import Strict, Text

Verdict = Literal["accept", "reject", "unsure"]


class ListenerReceipt(Strict):
    model: Text
    request_id: Text
    usage: dict[str, object]
    cost_usd: float = Field(ge=0)


class AuditionReview(Strict):
    transcript: str
    words: Verdict
    technical: Verdict
    plausible: Verdict
    evidence: Text
    receipts: list[ListenerReceipt] = Field(min_length=2, max_length=2)
    reference_take_id: str | None = None
    warnings: list[str] = Field(default_factory=list)
    retry_reason: str | None = None
    prior_cost_usd: float | None = None
