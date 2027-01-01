"""Explicitly submitted screenings are transcripts, never executable chat commands."""

import subprocess
from datetime import UTC, datetime
from uuid import uuid4

from cine_forge.ai import screening as assistant
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.conversation import ConversationTurn
from cine_forge.schemas.models import ArtifactMetadata
from cine_forge.schemas.screening import (
    Note,
    Proposal,
    RecordOfScreening,
    ScreeningRequest,
    ScreeningTranscript,
)
from cine_forge.services.decision_evidence import Cut, load_cut


def _check(store: ArtifactStore, body: ScreeningRequest) -> Cut:
    notes = body.notes
    if len({n.id for n in notes}) != len(notes):
        raise ValueError("Duplicate note IDs.")
    if sum(len(n.text) for n in notes) > 120000:
        raise ValueError("Split this screening into shorter discussions.")
    if not any(n.speaker == "director" for n in notes):
        raise ValueError("Add a director note first.")
    if body.purpose == "ask" and notes[-1].speaker != "director":
        raise ValueError("End with your question.")
    authors = {note.id for note in notes if note.speaker == "director"}
    if any(item.note_id not in authors for item in body.proposals):
        raise ValueError("A saved suggestion must refer to a director note in this draft.")
    cut = load_cut(store, notes[0].moment.cut_version)
    assert cut
    ref, output = cut
    last = max((scene.output_end_seconds for scene in output.included_scenes), default=0)
    limit = min(last, output.video.duration_seconds or last)
    for note in notes:
        if note.moment.cut_version != ref.version or note.moment.end > limit:
            raise ValueError("Every moment must belong to the same cut and fit its footage.")
        if (note.speaker == "assistant") != (note.source == "assistant"):
            raise ValueError("Check who made this note.")
    return cut


def _frames(store: ArtifactStore, cut: Cut, target: Note) -> list[bytes]:
    video = (store.project_dir / cut[1].video.relative_path).resolve()
    if not video.is_relative_to(store.project_dir.resolve()) or not video.is_file():
        raise LookupError("Cut video unavailable. Retry without frames.")
    point = (target.moment.start + target.moment.end) / 2
    frames = []
    for t in (max(0, point - 1), point):
        try:
            jpeg = subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-protocol_whitelist",
                    "file",
                    "-ss",
                    str(t),
                    "-i",
                    str(video),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=640:-2",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "mjpeg",
                    "-",
                ],
                capture_output=True,
                check=True,
                timeout=10,
            ).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("Cannot sample this cut. Retry without frames.") from exc
        if not jpeg:
            raise ValueError("Frame unavailable. Retry without frames.")
        frames.append(jpeg)
    return frames


def _merge(previous: list[Proposal], incoming: list[Proposal]) -> list[Proposal]:
    # A follow-up may address only one idea. Preserve the original wording
    # and notebook link for all other ideas, including explicit withdrawals.
    ideas: dict[tuple[str, str, str], Proposal] = {}
    for item in [*previous, *incoming]:
        key = item.note_id, item.subject.casefold(), item.intent.casefold()
        if key not in ideas or item.kind == "withdrawn" or ideas[key].kind == "question":
            ideas[key] = item
    return list(ideas.values())


def submit(store: ArtifactStore, body: ScreeningRequest) -> RecordOfScreening:
    cut = _check(store, body)
    notes = list(body.notes)
    target = next(n for n in reversed(notes) if n.speaker == "director")
    frames = _frames(store, cut, target) if body.include_frames and body.purpose != "save" else []
    advice = None if body.purpose == "save" else assistant.advise(body, frames)
    if advice:
        allowed = {n.id for n in notes if n.speaker == "director"}
        if any(p.note_id not in allowed for p in advice.proposals):
            raise ValueError("Some suggestions did not match your notes. Review manually.")
        notes.append(
            target.model_copy(
                update=dict(
                    id=uuid4().hex,
                    text=advice.reply,
                    source="assistant",
                    speaker="assistant",
                )
            )
        )
    proposals = _merge(body.proposals, advice.proposals) if advice else body.proposals
    record = RecordOfScreening(
        transcript_id="screening-" + uuid4().hex,
        created_at=datetime.now(UTC).isoformat(),
        notes=notes,
        proposals=proposals,
        model=assistant.MODEL if advice else None,
        frames=len(frames),
    )
    ref = cut[0]
    transcript = ScreeningTranscript(
        conversation_id=record.transcript_id,
        screening=record,
        topic=f"Screening · cut {ref.version}",
        related_artifacts=[ref],
        participants=list(dict.fromkeys(note.speaker for note in notes)),
        turns=[
            ConversationTurn(role_id=n.speaker, content=n.text, references=[ref]) for n in notes
        ],
    )
    store.save_artifact(
        artifact_type="conversation",
        entity_id=record.transcript_id,
        data=transcript.model_dump(mode="json"),
        metadata=ArtifactMetadata(
            lineage=[ref],
            intent=body.purpose,
            rationale="Director submitted screening notes",
            confidence=1,
            source="hybrid" if advice else "human",
            producing_module="screening",
        ),
    )
    return record


def history(store: ArtifactStore, version: int) -> list[RecordOfScreening]:
    records = []
    for key in store.list_entities("conversation"):
        if key.startswith("screening-") and (ref := store.latest_ref("conversation", key)):
            item = ScreeningTranscript.model_validate(store.load_artifact(ref).data)
            if item.related_artifacts[0].version == version:
                records.append(item.screening)
    return sorted(records, key=lambda row: row.created_at, reverse=True)
