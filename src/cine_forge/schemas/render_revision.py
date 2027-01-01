"""Director-reviewed trials against one immutable slot of a cut."""

from typing import Annotated, Literal

from pydantic import Field

from .directorial_intent import ChoiceView, Strict, Text
from .models import ArtifactRef
from .render import RenderResolvedInput

TrialId = Annotated[str, Field(pattern=r"^trial-[a-f0-9]{32}$")]
Verdict = Literal["preserved", "shifted", "missing", "unsure"]


class RevisionRequest(Strict):
    cut_version: int = Field(gt=0)
    slot: int = Field(ge=0)
    change: Text
    target: Literal["crop", "references", "text"] = "crop"
    pack: str | None = Field(default=None, max_length=120, pattern=r"^[a-zA-Z0-9_.-]+$")
    zoom: float = Field(default=1.25, gt=1, le=2)
    center: float = Field(default=0.5, ge=0, le=1)
    exact: list[str] = Field(default_factory=list)
    compatible: list[str] = Field(default_factory=list)


class Delivery(Strict):
    renderer: str
    instructions: str
    inputs: list[RenderResolvedInput]
    limitations: list[str]
    blockers: list[str]
    parameters: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class Slot(Strict):
    index: int
    scene: str
    clip: str | None
    start: float
    end: float
    source: ArtifactRef


class RevisionContext(Strict):
    latest: int
    slots: list[Slot]
    packs: list[str]
    restore_version: int | None


class RevisionPlan(Strict):
    request: RevisionRequest
    base: ArtifactRef
    slot: Slot
    shots: list[str]
    choices: list[ChoiceView]
    delivery: Delivery
    fingerprint: str


class Generate(Strict):
    request: RevisionRequest
    fingerprint: str
    allow_provider: bool = False


class Candidate(Strict):
    id: TrialId
    plan: RevisionPlan
    video: ArtifactRef
    media: str
    digest: str
    cost_usd: float | None
    request_id: str | None


class Review(Strict):
    verdicts: dict[str, Verdict]
    improvement: Literal["yes", "no", "unsure"]
    continuity: Literal["yes", "no", "unsure"]
    accept: bool = False


class Reviewed(Strict):
    candidate: TrialId
    review: Review
    version: int
    cut_version: int | None = None


class Trial(Strict):
    candidate: Candidate
    review: Reviewed | None = None


class Restore(Strict):
    cut_version: int = Field(gt=0)
    previous: int = Field(gt=0)
