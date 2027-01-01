"""Human direction, stored on a decision and projected against a selected cut."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .models import ArtifactRef

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Strength = Literal["unspecified", "preferred", "approved", "cherished", "rejected"]
ChoiceId = Annotated[str, Field(pattern=r"^direction-[a-f0-9]{32}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Moment(Strict):
    cut_version: int = Field(gt=0)
    start: float = Field(ge=0)
    end: float = Field(gt=0)

    @model_validator(mode="after")
    def ordered(self) -> "Moment":
        if self.end <= self.start:
            raise ValueError("End must follow start")
        return self


class ChoiceInput(Strict):
    subject: Text
    intent: Text
    reason: Text
    strength: Strength
    alternatives: list[Text] = Field(default_factory=list)
    screening_note_id: Text | None = None
    screening_proposal_id: Text | None = None
    source_turn: Text | None = None
    moment: Moment | None = None


class Span(Strict):
    clip: ArtifactRef
    scene_id: str
    offset: float
    length: float
    duration: float


class Evidence(Strict):
    cut: ArtifactRef
    media: str
    spans: list[Span]


class Direction(Strict):
    choice: ChoiceInput
    evidence: Evidence | None
    locked: bool = False
    branch_of: ArtifactRef | None = None
    active: bool = True
    action: str = "create"


class Revision(Strict):
    action: Literal["edit", "lock", "unlock", "restore", "branch", "activate", "deactivate"]
    expected_version: int = Field(gt=0)
    choice: ChoiceInput | None = None
    restore_version: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check_action(self) -> "Revision":
        if (self.action == "edit") != (self.choice is not None):
            raise ValueError("Only edits require choice")
        if (self.action == "restore") != (self.restore_version is not None):
            raise ValueError("Only restore requires restore_version")
        return self


class ChoiceView(Strict):
    id: ChoiceId
    version: int
    choice: ChoiceInput
    locked: bool
    active: bool
    branch_of: str | None
    action: str
    media: str | None
    resolved: Moment | None
    status: Literal["project", "matched", "unresolved"]
    overlaps: list[str] = Field(default_factory=list)
    speaker: str
    created_at: str
