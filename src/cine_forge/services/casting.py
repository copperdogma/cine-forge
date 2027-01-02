"""Read isolated takes, then explicitly change the cast or selected line."""

import fcntl
import hashlib
import subprocess
import wave
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from cine_forge.ai import audition_listener, speech
from cine_forge.ai.speech_quality import validate_generated_wav
from cine_forge.artifacts import ArtifactStore
from cine_forge.schemas.audition_review import AuditionReview
from cine_forge.schemas.casting import Audition, Cast, CastingEdit, ReadBook, ReadLine, Speech, Take
from cine_forge.schemas.models import ArtifactMetadata, ArtifactRef
from cine_forge.services.read_book import read_script, recordings

RATE = 24000


class StaleRead(ValueError):
    pass


@contextmanager
def project_lock(store: ArtifactStore) -> Iterator[None]:
    with (store.project_dir / ".radio-play.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def cast_ref(store: ArtifactStore, version: int | None = None) -> ArtifactRef | None:
    if version is None:
        return store.latest_ref("voice_cast", "project")
    for ref in store.list_versions("voice_cast", "project"):
        if ref.version == version:
            return ref
    raise LookupError("Cast version unavailable.")


def current_cast(store: ArtifactStore, version: int | None = None) -> Cast:
    ref = cast_ref(store, version)
    return Cast.model_validate(store.load_artifact(ref).data) if ref else Cast()


def local_media(store: ArtifactStore, name: str) -> Path:
    path = (store.project_dir / name).resolve()
    if not path.is_relative_to(store.project_dir.resolve()) or not path.is_file():
        raise LookupError("Audio unavailable in this project.")
    return path


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def lines(book: ReadBook) -> dict[str, ReadLine]:
    return {line.id: line for scene in book.scenes for line in scene.lines}


def _valid(store: ArtifactStore, line: ReadLine | None, take: Take | None) -> bool:
    if not line or line != (take.line if take else None) or line.status != "spoken":
        return False
    assert take
    try:
        return digest(local_media(store, take.media)) == take.digest
    except (LookupError, OSError):
        return False


def book(store: ArtifactStore) -> ReadBook:
    cast = current_cast(store)
    timeline, scenes = read_script(store, cast)
    takes = {}
    for key in store.list_entities("voice_take"):
        if ref := store.latest_ref("voice_take", key):
            takes[key] = Take.model_validate(store.load_artifact(ref).data)
    active = {line.id: line for scene in scenes for line in scene.lines}
    stale = [
        key
        for key, val in cast.selected.items()
        if not _valid(store, active.get(key), takes.get(val))
    ]
    return ReadBook(
        timeline=timeline,
        scenes=scenes,
        cast=cast,
        takes=list(takes.values()),
        voices=speech.VOICES,
        model=speech.MODEL,
        configured=speech.configured(),
        price_per_minute=speech.PRICE_PER_MINUTE,
        price_per_million_text=speech.PRICE_PER_MILLION_TEXT,
        recordings=recordings(store),
        stale=stale,
    )


def _version(cast: Cast, expected: int) -> None:
    if cast.version != expected:
        raise StaleRead("The casting choices changed. Reopen the read before continuing.")


def _change(store: ArtifactStore, view: ReadBook, body: CastingEdit) -> Cast:
    cast = view.cast.model_copy(deep=True)
    active = lines(view)
    if body.action == "restore":
        if not body.restore_version or body.restore_version >= cast.version:
            raise ValueError("Choose an earlier cast.")
        return current_cast(store, body.restore_version)
    if body.action == "cast":
        if not body.speaker or body.speaker not in {line.speaker for line in active.values()}:
            raise ValueError("Choose a character in this script.")
        allowed = set(view.voices) | {
            t.voice for t in view.takes if t.source and t.line.speaker == body.speaker
        }
        if not body.voice or body.voice not in allowed:
            raise ValueError("Choose an available voice.")
        cast.voices[body.speaker] = body.voice
        return cast
    key = body.line_id
    if not key and body.take_id and body.action == "select":
        key = next((t.line.id for t in view.takes if t.id == body.take_id), None)
    if not key or key not in active:
        if body.action == "clear" and key and key in cast.selected:
            del cast.selected[key]
            return cast
        raise ValueError("Choose a current script line.")
    if body.action == "select":
        take = next((t for t in view.takes if t.id == body.take_id), None)
        if not take or not _valid(store, active[key], take):
            raise ValueError("Choose a matching, intact performance.")
        cast.selected[key] = take.id
    else:
        if body.action == "correct":
            if not body.correction:
                raise ValueError("Specify the corrected line.")
            cast.corrections[key] = body.correction
        cast.selected.pop(key, None)
    return cast


def edit(store: ArtifactStore, body: CastingEdit) -> ReadBook:
    with project_lock(store):
        view = book(store)
        _version(view.cast, body.expected_version)
        updated = _change(store, view, body)
        updated.version = view.cast.version + 1
        parents = [ref for ref in (view.timeline, cast_ref(store)) if ref]
        if body.action == "restore" and body.restore_version:
            parents.append(cast_ref(store, body.restore_version))
        parents.extend(scene.ref for scene in view.scenes)
        parents.extend(
            ref for key in updated.selected.values() if (ref := store.latest_ref("voice_take", key))
        )
        store.save_artifact(
            "voice_cast",
            "project",
            updated.model_dump(mode="json"),
            ArtifactMetadata(
                lineage=parents,
                source="human",
                confidence=1,
                intent=body.action,
                rationale="Director selected a cast or individual reading.",
                producing_module="casting",
            ),
        )
        return book(store)


def normalize_audio(data: bytes, path: Path) -> float:
    # Decode only standalone audio files. Never follow playlists or external references.
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "pipe",
            "-format_whitelist",
            "wav,mp3,flac,ogg,aiff,aac,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm",
            "-i",
            "pipe:0",
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-c:a",
            "pcm_s16le",
            "-t",
            "301",
            str(path),
        ],
        check=True,
        input=data,
        capture_output=True,
        timeout=45,
    )
    with wave.open(str(path)) as audio:
        duration = audio.getnframes() / audio.getframerate()
    if not 0 < duration <= 300:
        raise ValueError("Choose a nonempty performance up to five minutes.")
    return duration


def _reference(store: ArtifactStore, view: ReadBook, line: ReadLine, voice: str) -> Take | None:
    selected = view.cast.selected.get(line.id)
    return next(
        (
            t
            for t in view.takes
            if t.id == selected
            and t.voice == voice
            and t.source is None
            and t.model == speech.MODEL
            and t.media == f"artifacts/voice_take_media/{t.id}/line.wav"
            and _valid(store, line, t)
        ),
        None,
    )


def _checked_generation(
    store: ArtifactStore, view: ReadBook, line: ReadLine, body: Audition, path: Path
) -> tuple[float, Speech, AuditionReview, float | None]:
    # Keep unverified media outside the project file server. Provider/transport
    # failures are never retried because billing and response state are unknown.
    ref = _reference(store, view, line, body.voice)
    reference = local_media(store, ref.media) if ref else None
    prior = 0.0
    reason = None
    for attempt in range(1 + int(body.allow_retry)):
        if attempt:
            with project_lock(store):
                _version(current_cast(store), body.expected_version)
        reply = speech.synthesize(line.text, body.voice, body.direction)
        price = reply.cost_usd
        if price is not None and not 0 <= price <= 0.31:
            raise ValueError("Unexpected generation cost. Check provider charges before retrying.")
        path.unlink(missing_ok=True)
        retry = body.allow_retry and attempt == 0 and price is not None
        try:
            duration = normalize_audio(reply.audio, path)
            validate_generated_wav(path)
        except ValueError as exc:
            if not retry:
                raise
            prior = price or 0
            reason = str(exc)
            continue
        review = audition_listener.review(path, line, body.direction, reference)
        review.reference_take_id = ref.id if ref else None
        review.retry_reason = reason
        review.prior_cost_usd = prior if reason else None
        charge = sum(r.cost_usd for r in review.receipts)
        if charge > audition_listener.MAX_REVIEW_USD:
            raise ValueError("Unexpected listening cost. Check provider charges before retrying.")
        hard_fault = "reject" in (review.words, review.technical)
        if retry and (hard_fault or review.plausible == "reject"):
            prior = (price or 0) + charge
            reason = review.evidence
            continue
        if hard_fault:
            raise ValueError("Take withheld after dialogue or signal check. " + review.evidence)
        total = None if price is None else prior + price + charge
        return duration, reply, review, total
    raise ValueError("No usable performance.")


def audition(store: ArtifactStore, body: Audition) -> Take:
    with project_lock(store):
        view = book(store)
        _version(view.cast, body.expected_version)
        line = lines(view).get(body.line_id)
        if not line or line.status != "spoken" or not line.speaker:
            raise ValueError("Review the speaker and spoken text before auditioning.")
        parents = [line.scene]
        if cast := cast_ref(store):
            parents.append(cast)
    key = "take-" + uuid4().hex
    root = store.project_dir / "artifacts" / "voice_take_media" / key
    if not root.resolve().is_relative_to(store.project_dir.resolve()):
        raise ValueError("Invalid media directory.")
    path = root / "line.wav"
    source = None
    reply = None
    review = None
    cost = 0.0
    if body.recording_id:
        if body.voice.casefold() in {v.casefold() for v in view.voices}:
            raise ValueError("Give the recording a name distinct from a stock voice.")
        item = next((r for r in view.recordings if r.id == body.recording_id), None)
        if not item or not body.rights.strip():
            raise ValueError("Choose a recording and confirm your permission to use it.")
        source = item.source
        parents.append(source)
        original = local_media(store, item.media)
        if original.stat().st_size > 64 * 1024 * 1024:
            raise ValueError("Use an individual performance up to 64 MiB.")
    elif not body.allow_provider or body.voice not in view.voices:
        raise ValueError("Choose a stock voice and explicitly authorize generation.")
    with TemporaryDirectory(dir=store.project_dir.parent) as temp:
        pending = Path(temp) / "line.wav"
        if source:
            duration = normalize_audio(original.read_bytes(), pending)
        else:
            duration, reply, review, cost = _checked_generation(store, view, line, body, pending)
            if review.reference_take_id:
                ref = store.latest_ref("voice_take", review.reference_take_id)
                if ref:
                    parents.append(ref)
        root.mkdir(parents=True)
        pending.replace(path)
    take = Take(
        id=key,
        line=line,
        voice=body.voice,
        direction=body.direction,
        media=str(path.relative_to(store.project_dir)),
        duration=duration,
        digest=digest(path),
        model=reply.model if reply else "recording",
        request_id=reply.request_id if reply else None,
        cost_usd=cost,
        review=review,
        temporary=body.temporary,
        source=source,
        rights="AI-generated stock voice · Google Gemini terms" if reply else body.rights.strip(),
        prompt=reply.prompt if reply else "",
        usage=reply.usage if reply else {},
    )
    with project_lock(store):
        store.save_artifact(
            "voice_take",
            key,
            take.model_dump(mode="json"),
            ArtifactMetadata(
                lineage=parents,
                source="ai" if reply else "human",
                confidence=1,
                intent="Audition " + body.voice,
                rationale=body.direction or "Compare a line reading",
                producing_module="casting",
            ),
        )
    return take
