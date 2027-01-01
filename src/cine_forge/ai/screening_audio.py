"""Transcribe a bounded microphone utterance. No project files or recording logs."""

import http.client
import io
import json
import subprocess
import urllib.request
import uuid
import wave

from cine_forge.env import resolve_env
from cine_forge.schemas.screening_audio import SpeechSegment, UtteranceTranscript

MAX_BYTES = 8 * 1024 * 1024
MAX_SECONDS = 120
_SAMPLE_RATE = 16000
_FORMATS = {"audio/webm": "matroska", "audio/mp4": "mov"}


class TranscriptionError(Exception):
    """Only operator-safe messages may cross the API boundary."""

    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


def _decode(data: bytes, content_type: str) -> bytes:
    """Strip metadata and non-audio streams. Cap decoded size as well as upload size."""
    fmt = _FORMATS.get(content_type.partition(";")[0].strip().lower())
    if not fmt:
        raise TranscriptionError("Use WebM or MP4 microphone audio.", 415)
    if len(data) > MAX_BYTES:
        raise TranscriptionError("The recording exceeds 8 MiB.", 413)
    if not data:
        raise TranscriptionError("The recording is empty.", 422)
    try:
        decoded = subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-protocol_whitelist",
                "pipe",
                "-f",
                fmt,
                "-i",
                "pipe:0",
                "-map",
                "0:a:0",
                "-ac",
                "1",
                "-ar",
                str(_SAMPLE_RATE),
                "-t",
                str(MAX_SECONDS + 1),
                "-f",
                "s16le",
                "pipe:1",
            ],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )
    except OSError:
        raise TranscriptionError("Microphone transcription requires FFmpeg.", 503) from None
    except subprocess.TimeoutExpired:
        raise TranscriptionError("The recording took too long to decode.", 422) from None
    if decoded.returncode or not decoded.stdout:
        raise TranscriptionError("Cannot read the recording. You can still type a note.", 422)
    if len(decoded.stdout) > MAX_SECONDS * _SAMPLE_RATE * 2:
        raise TranscriptionError("The recording exceeds two minutes.", 413)
    return decoded.stdout


def _transcript(pcm: bytes) -> str:
    key = resolve_env("OPENAI_API_KEY")
    if not key:
        raise TranscriptionError("OpenAI transcription is not configured. Try typing.", 503)
    wav = io.BytesIO()
    with wave.open(wav, "wb") as audio:
        audio.setparams((1, 2, _SAMPLE_RATE, 0, "NONE", "not compressed"))
        audio.writeframes(pcm)

    boundary = f"----CineForge{uuid.uuid4().hex}"
    body = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n'
            f"gpt-transcribe\r\n--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="comment.wav"\r\n'
            "Content-Type: audio/wav\r\n\r\n"
        ).encode()
        + wav.getvalue()
        + f"\r\n--{boundary}--\r\n".encode()
    )
    request = urllib.request.Request(
        "https://api.openai.com/v1/audio/transcriptions",
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.load(response)
        if isinstance(payload, dict) and isinstance(payload.get("text"), str):
            return payload["text"].strip()
    except (OSError, http.client.HTTPException, ValueError):
        # Never relay provider payloads or automatically re-send an utterance.
        pass
    raise TranscriptionError("OpenAI transcription failed. Retry or type a note.", 502)


def transcribe(data: bytes, content_type: str) -> UtteranceTranscript:
    pcm = _decode(data, content_type)
    text = _transcript(pcm) if pcm.strip(b"\0") else ""
    # gpt-transcribe returns text, not word offsets. The browser supplies utterance onset.
    if not text:
        return UtteranceTranscript(segments=[])
    segment = SpeechSegment(end=len(pcm) / (2 * _SAMPLE_RATE), text=text)
    return UtteranceTranscript(segments=[segment])
