"""Mechanical checks for listening probes using tones, without a provider."""

import json
import math
import shutil
import struct
import wave
from collections import Counter
from pathlib import Path

import pytest
from benchmarks.scripts.audio_cases import RATE, cases

pytestmark = pytest.mark.unit


@pytest.fixture
def recordings(tmp_path: Path) -> Path:
    manifest = []
    for i, label in enumerate(("fear", "neutral", "sad", "anger", "happy", "disgust")):
        name = f"{i}.wav"
        freq = 160 + 40 * i
        samples = [round(3000 * math.sin(math.tau * freq * t / RATE)) for t in range(RATE)]
        with wave.open(str(tmp_path / name), "wb") as f:
            f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            f.writeframes(struct.pack(f"<{RATE}h", *samples))
        manifest.append(
            dict(file=name, emotion=label, clip=f"{1000 + i}_IEO", text="It's eleven o'clock.")
        )
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    return tmp_path


def _samples(path: Path) -> tuple[int, ...]:
    with wave.open(str(path)) as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (RATE, 1, 2)
        return struct.unpack(f"<{f.getnframes()}h", f.readframes(f.getnframes()))


def _frequency(pcm: tuple[int, ...]) -> float:
    crossings = sum(a <= 0 < b for a, b in zip(pcm[:-1], pcm[1:], strict=True))
    return crossings * RATE / len(pcm)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="Audio controls require ffmpeg")
def test_control_audio_and_answer_keys(recordings: Path):
    probes = cases(recordings)
    assert len(probes) == len({p["id"] for p in probes}) == 16
    assert [p["expected"] for p in probes[:6]] == [
        "fear",
        "neutral",
        "sad",
        "anger",
        "happy",
        "disgust",
    ]
    assert all(p["axis"] == "emotion" and len(p["files"]) == 1 for p in probes[:6])
    pairs = probes[6:]
    assert Counter(p["expected"] for p in pairs) == {"accept": 5, "reject": 5}
    audio = {p: _samples(p) for case in pairs for p in case["files"]}
    for case in pairs:
        assert len(case["files"]) == 2 and case["brief"]
        assert sum(len(audio[p]) for p in case["files"]) <= RATE * 12
    assert max(max(map(abs, samples)) for samples in audio.values()) == 24000

    ref = audio[pairs[0]["files"][0]]
    higher, octave, louder, gain, other, same, correct, wrong, unchanged, delayed = [
        audio[p["files"][1]] for p in pairs
    ]
    assert _frequency(ref) == pytest.approx(200)
    for pcm, factor in [(higher, 2 ** (2 / 12)), (octave, 2)]:
        assert _frequency(pcm) == pytest.approx(200 * factor, rel=0.02)
        assert len(pcm) == pytest.approx(len(ref), rel=0.05)
    assert louder == gain
    assert all(abs(2 * a - b) <= 1 for a, b in zip(ref, gain, strict=True))
    assert same == ref
    assert other == correct == wrong
    assert _frequency(other) == pytest.approx(320)
    assert unchanged == ref + (0,) * (RATE // 10) + other
    assert delayed == ref + (0,) * (7 * RATE // 10) + other


@pytest.mark.parametrize(
    "field, message", [("clip", "actors"), ("emotion", "emotion"), ("text", "line")]
)
def test_reject_unreliable_labels(recordings: Path, field: str, message: str):
    path = recordings / "manifest.json"
    rows = json.loads(path.read_text())
    rows[0][field] = rows[1][field] if field != "text" else "Something else"
    path.write_text(json.dumps(rows))
    with pytest.raises(ValueError, match=message):
        cases(recordings)
