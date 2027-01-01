"""Inspect stream compatibility and timing before cut assembly."""

import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Any


def _probe_media(ffprobe_path: str, clip_path: Path) -> dict[str, Any]:
    result = subprocess.run(
        [
            ffprobe_path,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(clip_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(result.stdout)
    format_data = payload.get("format") if isinstance(payload, dict) else {}
    streams = payload.get("streams") if isinstance(payload, dict) else []

    duration_seconds = _float_or_none(
        format_data.get("duration") if isinstance(format_data, dict) else None
    )
    stream_duration: float | None = None
    width: int | None = None
    height: int | None = None
    frame_rate: float | None = None
    has_audio = False

    for stream in streams if isinstance(streams, list) else []:
        if not isinstance(stream, dict):
            continue
        codec_type = stream.get("codec_type")
        if codec_type == "video" and width is None:
            width = _int_or_none(stream.get("width"))
            height = _int_or_none(stream.get("height"))
            frame_rate = _frame_rate_value(
                stream.get("avg_frame_rate") or stream.get("r_frame_rate")
            )
            stream_duration = _float_or_none(stream.get("duration"))
            if duration_seconds is None and stream_duration is not None:
                duration_seconds = stream_duration
        elif codec_type == "audio":
            has_audio = True

    return {
        "duration_seconds": duration_seconds,
        "video_duration_seconds": stream_duration,
        "width": width,
        "height": height,
        "frame_rate": frame_rate,
        "has_audio": has_audio,
        "stream_signature": tuple(
            tuple(
                stream.get(k)
                for k in (
                    "codec_type",
                    "codec_name",
                    "time_base",
                    "width",
                    "height",
                    "pix_fmt",
                    "sample_rate",
                    "channels",
                )
            )
            for stream in streams
            if isinstance(stream, dict)
        ),
    }


def _probe_duration_seconds(path: Path) -> float | None:
    ffprobe_path = shutil.which("ffprobe")
    if ffprobe_path is None:
        return None
    try:
        probe = _probe_media(ffprobe_path, path)
    except Exception:
        return None
    duration = probe.get("duration_seconds")
    if isinstance(duration, float) and duration > 0:
        return round(duration, 3)
    return None


def _frame_rate_value(raw: Any) -> float | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text in {"0/0", "N/A"}:
        return None
    try:
        return float(Fraction(text))
    except (ValueError, ZeroDivisionError):
        return None


def _float_or_none(value: Any) -> float | None:
    if value in (None, "", "N/A"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int_or_none(value: Any) -> int | None:
    if value in (None, "", "N/A"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def needs_normalization(ffprobe: str, paths: list[Path]) -> bool:
    """Check concat demuxer compatibility when replaying a reviewed selection."""
    return len({_probe_media(ffprobe, p)["stream_signature"] for p in paths}) > 1
