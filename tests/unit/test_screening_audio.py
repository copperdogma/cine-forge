"""Synthetic audio only. Provider calls are stubbed."""

import io
import shutil
import subprocess
import urllib.error
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cine_forge.ai import screening_audio as speech
from cine_forge.api.app import create_app

pytestmark = pytest.mark.unit


@pytest.fixture
def project(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(speech, "resolve_env", lambda _: "test-token")
    monkeypatch.setattr(
        speech.urllib.request, "urlopen", lambda *_a, **_k: pytest.fail("Unexpected upload")
    )
    client = TestClient(create_app(workspace_root=tmp_path))
    directory = tmp_path / "screening"
    result = client.post("/api/projects/new", json={"project_path": str(directory)})
    result.raise_for_status()
    path = f"/api/projects/{result.json()['project_id']}/screenings/transcribe"
    return client, path, directory


def _submit(client, path, content, mime="audio/webm;codecs=opus"):
    return client.post(path, files={"audio": ("private-name.webm", content, mime)})


@pytest.mark.parametrize(
    "muxer,codec,mime",
    [("webm", "libopus", "audio/webm;codecs=opus"), ("mp4", "aac", "audio/mp4")],
)
def test_audio_only_duration_and_no_project_retention(project, monkeypatch, muxer, codec, mime):
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg not installed")
    client, path, directory = project
    original = {p for p in directory.rglob("*") if p.is_file()}
    marker = ["-movflags", "frag_keyframe+empty_moov"] if muxer == "mp4" else []
    clip = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-c:a",
            codec,
            *marker,
            "-f",
            muxer,
            "pipe:1",
        ]
    )

    def send(request, timeout):
        assert request.full_url == "https://api.openai.com/v1/audio/transcriptions"
        assert request.get_header("Authorization") == "Bearer test-token"
        assert b"private-name" not in request.data
        assert b"RIFF" in request.data and b"gpt-transcribe" in request.data
        assert timeout > 0
        return io.BytesIO(b'{"text":" Keep this glance. "}')

    monkeypatch.setattr(speech.urllib.request, "urlopen", send)
    result = _submit(client, path, clip, mime)
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["timing"] == "clip"
    (segment,) = result.json()["segments"]
    assert segment == {"text": "Keep this glance.", "start": 0, "end": pytest.approx(1, abs=0.1)}
    assert original == {p for p in directory.rglob("*") if p.is_file()}


def test_unusable_audio_never_reaches_provider(project, monkeypatch):
    client, path, _ = project
    assert (
        _submit(client, "/api/projects/unknown/screenings/transcribe", b"audio").status_code == 404
    )
    assert _submit(client, path, b"ignored", "video/webm").status_code == 415
    assert _submit(client, path, b"").status_code == 422
    assert _submit(client, path, bytes(speech.MAX_BYTES + 1)).status_code == 413
    if shutil.which("ffmpeg"):
        assert _submit(client, path, b"malformed").status_code == 422
    decoded = subprocess.CompletedProcess([], 0, stdout=bytes(121 * 16000 * 2))
    monkeypatch.setattr(speech.subprocess, "run", lambda *_a, **_k: decoded)
    assert _submit(client, path, b"long").status_code == 413
    decoded.stdout = bytes(16000)
    assert _submit(client, path, b"silent").json()["segments"] == []


def test_unavailable_provider_never_exposes_content_or_retries(project, monkeypatch):
    client, path, _ = project
    monkeypatch.setattr(speech, "_decode", lambda *_a: b"test audio")
    calls = []

    def offline(request, timeout):
        calls.append(timeout)
        raise urllib.error.HTTPError(request.full_url, 429, "private detail", {}, None)

    monkeypatch.setattr(speech.urllib.request, "urlopen", offline)
    result = _submit(client, path, b"private note")
    assert result.status_code == 502
    assert "private" not in result.text and "test-token" not in result.text
    assert len(calls) == 1
    monkeypatch.setattr(speech, "resolve_env", lambda _: None)
    assert _submit(client, path, b"private note").status_code == 503
    assert len(calls) == 1
