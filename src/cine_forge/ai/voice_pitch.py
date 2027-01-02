"""Estimate median voiced F0 in Hz on short, isolated, signed PCM16 WAV takes.

Adapted from the YIN normalized difference and parabolic interpolation method
(de Cheveigné and Kawahara, 2002, https://doi.org/10.1121/1.1458024).
Unlike a continuous pitch tracker, this drops quiet and irregular frames.
Use for coarse direction and magnitude checks on matched lines only. Changes in
voicing or phrasing can move the median. Noise, creaky or breathy delivery,
overlapping voices and pitches outside 60–550 Hz can produce octave errors.
It cannot establish identity, emotion, vocal quality or listening preference.
"""

import math
import statistics
import struct
import wave
from pathlib import Path


def _candidates(frame: list[float], rate: float) -> list[tuple[float, float]]:
    # Compare equal-length windows across all candidate periods. Running
    # energies avoid building a samplewise difference array for every lag.
    last = math.ceil(rate / 60)
    width = len(frame) - last - 1
    base = frame[:width]
    energy = shifted = math.sumprod(base, base)
    total = 0.0
    scores = [1.0]
    candidates = []
    for lag in range(1, last + 2):
        shifted += frame[lag + width - 1] ** 2 - frame[lag - 1] ** 2
        cross = math.sumprod(base, frame[lag : lag + width])
        difference = max(0.0, energy + shifted - 2 * cross)
        total += difference
        scores.append(lag * difference / total if total else 1.0)
        # Keep plausible troughs and penalize longer subharmonic periods.
        if lag - 1 < rate // 550:
            continue
        a, b, c = scores[-3:]
        if a > b <= c and b < 0.6:
            offset = 0.5 * (a - c) / (a - 2 * b + c)
            period = lag - 1 + offset
            trough = max(0.0, b - (a - c) * offset / 4)
            hz = rate / period
            if 60 <= hz <= 550:
                candidates.append((trough + 0.02 * math.log2(550 / hz), hz))
    return candidates


def pitch(path: Path) -> float:
    """Return median pitch in Hz, raising ValueError for insufficient voiced audio."""
    with wave.open(str(path), "rb") as audio:
        rate = audio.getframerate()
        channels = audio.getnchannels()
        if audio.getsampwidth() != 2 or rate < 8000:
            raise ValueError("Expected PCM16 WAV sampled at 8 kHz or higher")
        data = audio.readframes(audio.getnframes())
    samples = [sum(row) / channels for row in struct.iter_unpack(f"<{channels}h", data)]
    # Reduce octave errors from higher harmonics before estimating periodicity.
    # Filtering and tracking adapted from
    # https://www.fon.hum.uva.nl/praat/manual/pitch_analysis_by_filtered_autocorrelation.html
    sigma = 0.0004 * rate
    radius = math.ceil(4 * sigma)
    kernel = [math.exp(-0.5 * (i / sigma) ** 2) for i in range(-radius, radius + 1)]
    step = rate // 4000
    samples = [
        math.sumprod(samples[i : i + len(kernel)], kernel)
        for i in range(0, len(samples) - len(kernel) + 1, step)
    ]
    rate = rate / step
    width = round(0.05 * rate)
    hop = round(0.02 * rate)
    starts = range(0, len(samples) - width + 1, hop)
    energies = []
    for start in starts:
        frame = samples[start : start + width]
        energies.append(math.sumprod(frame, frame))
    # Relative energy gate at -30 dB keeps uniform gain edits comparable.
    floor = max(energies, default=0) / 1000
    # Track a coherent contour through competing harmonics. This is a short
    # utterance estimator, so skip irregular frames and cap jump penalties.
    tracks = [(0.0, [])]
    for start, energy in zip(starts, energies, strict=True):
        if energy <= floor:
            continue
        choices = _candidates(samples[start : start + width], rate)
        if not choices or min(choices)[0] > 0.45:
            continue
        updated = []
        for score, hz in choices:
            best, path_hz = min(
                (cost + (0.3 * min(1, abs(math.log2(hz / history[-1]))) if history else 0), history)
                for cost, history in tracks
            )
            updated.append((best + score, [*path_hz, hz]))
        tracks = updated
    voiced = min(tracks)[1]
    if len(voiced) < 3:
        raise ValueError("Too few periodic speech frames to estimate pitch")
    return statistics.median(voiced)
