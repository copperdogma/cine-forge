"""Known frequencies for the offline voice pitch diagnostic."""

import math
import struct
import wave
from pathlib import Path

import pytest

from cine_forge.ai.voice_pitch import pitch

pytestmark = pytest.mark.unit


def _tone(path: Path, hz: float, rate: int, gain: int = 5000, channels: int = 1) -> Path:
    with wave.open(str(path), "wb") as audio:
        audio.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
        pcm = bytearray()
        for i in range(rate // 2):
            phase = math.tau * hz * i / rate
            sample = round(gain * (math.sin(phase) + 0.4 * math.sin(2 * phase)))
            pcm.extend(struct.pack("<h", sample) * channels)
        silence = bytes(rate // 4 * channels * 2)
        audio.writeframes(silence + pcm + silence)
    return path


@pytest.mark.parametrize("hz,rate", [(75, 8000), (128, 16000), (320, 24000), (520, 22050)])
def test_harmonic_pitch_with_silence(tmp_path, hz, rate):
    assert pitch(_tone(tmp_path / "tone.wav", hz, rate)) == pytest.approx(hz, rel=0.02)


def test_stereo_gain_and_pitch(tmp_path):
    path = tmp_path / "stereo.wav"
    base = pitch(_tone(path, 175, 44100, channels=2))
    for change in (0, 2, 12):
        changed = pitch(_tone(path, 175 * 2 ** (change / 12), 44100, gain=10000, channels=2))
        assert 12 * math.log2(changed / base) == pytest.approx(change, abs=0.2)


def test_silence_is_unmeasurable(tmp_path):
    with pytest.raises(ValueError, match="Too few periodic"):
        pitch(_tone(tmp_path / "silence.wav", 0, 16000))
