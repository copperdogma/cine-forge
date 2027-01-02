"""Voice identity and isolated performances, independent of visual casting."""

from typing import Annotated, Literal

from pydantic import Field

from .audition_review import AuditionReview
from .directorial_intent import Strict, Text
from .models import ArtifactRef

TakeId = Annotated[str, Field(pattern=r"^take-[a-f0-9]{32}$")]


class ReadLine(Strict):
    id: str
    scene: ArtifactRef
    index: int
    speaker: str
    text: str
    original: str
    hint: str
    status: Literal["spoken", "review", "action"]


class ReadScene(Strict):
    id: str
    heading: str
    ref: ArtifactRef
    lines: list[ReadLine]


class Recording(Strict):
    id: str
    label: str
    media: str
    source: ArtifactRef
    duration: float | None


class Correction(Strict):
    speaker: Text
    text: Text
    action: bool = False


class Cast(Strict):
    version: int = 0
    voices: dict[str, str] = Field(default_factory=dict)
    selected: dict[str, TakeId] = Field(default_factory=dict)
    corrections: dict[str, Correction] = Field(default_factory=dict)


class CastingEdit(Strict):
    expected_version: int = Field(ge=0)
    action: Literal["cast", "select", "correct", "restore", "clear"]
    speaker: str | None = None
    voice: str | None = None
    line_id: str | None = None
    take_id: TakeId | None = None
    correction: Correction | None = None
    restore_version: int | None = Field(default=None, ge=1)


class Speech(Strict):
    audio: bytes = Field(exclude=True)
    model: str
    request_id: str | None
    cost_usd: float | None
    usage: dict[str, object]
    prompt: str


class Audition(Strict):
    line_id: str
    expected_version: int = Field(ge=0)
    voice: Text
    direction: str = Field(default="", max_length=1000)
    recording_id: str | None = None
    rights: str = Field(default="", max_length=500)
    allow_provider: bool = False
    allow_retry: bool = False
    temporary: bool = False


class Take(Strict):
    id: TakeId
    line: ReadLine
    voice: str
    direction: str
    media: str
    duration: float
    digest: str
    model: str
    rights: str
    temporary: bool
    cost_usd: float | None
    request_id: str | None
    prompt: str = ""
    usage: dict[str, object] = Field(default_factory=dict)
    source: ArtifactRef | None = None
    review: AuditionReview | None = None


class ReadBook(Strict):
    timeline: ArtifactRef | None
    scenes: list[ReadScene]
    cast: Cast
    takes: list[Take]
    recordings: list[Recording]
    voices: list[str]
    model: str
    configured: bool
    price_per_minute: float
    price_per_million_text: float
    stale: list[str]
