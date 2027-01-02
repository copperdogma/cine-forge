"""Reject clear technical defects in normalized generated dialogue.

This is not speech recognition, an acting judge or a hearing safety guarantee.
Pauses, soft voices and high pitch alone are allowed. Short bursts, broadband
noise, softer distortion or unintelligible performances still need a listener.
"""

import math
import struct
import wave
from pathlib import Path

_RATE = 24000
_WINDOW = _RATE // 20  # 50 ms


def _tone_hz(samples: tuple[int, ...]) -> float | None:
    """Test a single sinusoid's recurrence, not a speaker's fundamental pitch."""
    # A pure sine satisfies x[n-1] + x[n+1] = 2 cos(omega) x[n].
    # Fit that coefficient over the window and measure the unexplained energy.
    middle = samples[1:-1]
    energy = sum(x * x for x in middle)
    if not energy:
        return None
    neighbors = [a + b for a, b in zip(samples[:-2], samples[2:], strict=True)]
    cross = sum(x * y for x, y in zip(middle, neighbors, strict=True))
    cosine = cross / (2 * energy)
    if not -1 < cosine <= math.cos(math.tau * 1500 / _RATE):
        return None
    residual = sum(y * y for y in neighbors) - cross * cross / energy
    if residual > 0.001 * energy:
        return None
    return math.acos(cosine) * _RATE / math.tau


def validate_generated_wav(path: Path) -> None:
    """Require complete 24 kHz mono PCM16 and reject gross signal faults."""
    try:
        with wave.open(str(path), "rb") as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (_RATE, 1, 2):
                raise ValueError("Expected normalized 24 kHz mono PCM16 speech.")
            remaining = wav.getnframes()
            audible = False
            tone = None
            run = 0
            while remaining:
                size = min(_WINDOW, remaining)
                data = wav.readframes(size)
                if len(data) != 2 * size:
                    raise ValueError("Generated speech is truncated.")
                remaining -= size
                samples = struct.unpack(f"<{size}h", data)
                audible |= any(samples)
                # Repeated full-scale plateaus, not isolated full-scale peaks.
                rails = sum(
                    x == y and x in (-32768, 32767)
                    for x, y in zip(samples[:-1], samples[1:], strict=True)
                )
                if rails >= _WINDOW // 50:
                    raise ValueError("Generated speech contains hard clipping.")
                hz = _tone_hz(samples) if size == _WINDOW else None
                if hz is None:
                    tone, run = None, 0
                elif tone is None or abs(hz - tone) > 10:
                    tone, run = hz, 1
                else:
                    run += 1
                if run >= 10:  # At least half a second with near-constant frequency.
                    raise ValueError("Generated speech contains a sustained high pure tone.")
            if not audible:
                raise ValueError("Generated speech contains only digital silence.")
    except (wave.Error, EOFError, OSError) as exc:
        raise ValueError("Cannot read generated speech.") from exc
