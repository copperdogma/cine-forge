"""Technical rejection controls only. These waveforms are not an acting evaluation."""

import math
import struct
import wave

import pytest

from cine_forge.ai.speech_quality import validate_generated_wav

pytestmark = pytest.mark.unit

RATE = 24000


def _tone(hz, level, duration=1.0):
    return [
        round(level * math.sin(math.tau * hz * i / RATE)) for i in range(round(duration * RATE))
    ]


def _wav(tmp_path, samples):
    path = tmp_path / "take.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return path


def test_digital_silence_is_unusable(tmp_path):
    with pytest.raises(ValueError, match="silence"):
        validate_generated_wav(_wav(tmp_path, [0] * RATE))


def test_hard_clipping_is_unusable(tmp_path):
    clipped = [max(-32768, min(32767, n)) for n in _tone(290, 50000)]
    with pytest.raises(ValueError, match="clipping"):
        validate_generated_wav(_wav(tmp_path, clipped))


def test_extended_quiet_shrill_tone_is_unusable(tmp_path):
    samples = [0] * 1303 + _tone(2500, 120) + [0] * 902
    with pytest.raises(ValueError, match="tone"):
        validate_generated_wav(_wav(tmp_path, samples))


def test_pitch_or_pauses_alone_never_block(tmp_path):
    high = _tone(850, 2023)
    harmonics = [x + y for x, y in zip(_tone(1650, 1500), _tone(3300, 1100), strict=True)]
    samples = high + [0] * RATE + harmonics + _tone(2500, 120, 0.1) + [-32768, 32767]
    validate_generated_wav(_wav(tmp_path, samples))


def test_empty_and_unreadable_takes_fail_closed(tmp_path):
    path = _wav(tmp_path, [])
    with pytest.raises(ValueError):
        validate_generated_wav(path)
    path.write_bytes(b"no audio")
    with pytest.raises(ValueError):
        validate_generated_wav(path)


def test_truncated_pcm_cannot_pass_with_a_valid_prefix(tmp_path):
    path = _wav(tmp_path, _tone(425, 600))
    path.write_bytes(path.read_bytes()[:-2])
    with pytest.raises(ValueError, match="truncated"):
        validate_generated_wav(path)
