"""Measure technical dialogue edits independently of listener preference (attempt 076).

The 12 calibrated controls are the scored benchmark. Signal checks on the
iteration takes are observations without an independent answer key. Run offline
with FFmpeg and the repository's Python environment. Do not submit provider calls.
"""

import hashlib
import json
import shutil
import struct
import tempfile
import time
import wave
from itertools import groupby
from pathlib import Path

from retake_panel import RATE, SOURCES, _filter, _write, panel

from cine_forge.ai.retake_quality import assess
from cine_forge.ai.speech_quality import validate_generated_wav

ROOT = Path(__file__).resolve().parents[2] / "benchmarks"
FIX = ROOT / "fixtures"
KEY = FIX / "technical076.json"
REPORT = ROOT / "results/technical076.json"
ITERATION = ROOT / "results/iteration076.json"
AXES = ("pitch_semitones", "speed_factor", "level_db", "pause_ms", "gap_ms", "signal")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pcm(path: Path) -> bytes:
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, RATE):
            raise ValueError("Unexpected signal format")
        return wav.readframes(wav.getnframes())


def materialize(root: Path) -> dict:
    """Reuse the pinned 073 edits, plus one 6% tempo edit and exact silence."""
    for model in SOURCES:
        src = FIX / "retakes" / f"trial-{model}-0.wav"
        shutil.copyfile(src, root / src.name)
    pairs = {row["id"]: row["files"] for row in panel(root)}
    ref = pairs["retake-00"][0]
    other = pairs["retake-03"][0]
    pairs["same"] = [ref, ref]
    pairs["same-level"] = [other, other]
    pairs["faster"] = [ref, _write(root / "fast.wav", _filter(pcm(ref), "atempo=1.06"))]
    pairs["silence"] = [ref, _write(root / "silent.wav", bytes(len(pcm(ref))))]
    return pairs


def internal_zero_ms(path: Path) -> float:
    """Digital gaps in these aligned PCM edits only. Tail padding is excluded."""
    samples = (value for (value,) in struct.iter_unpack("<h", pcm(path)))
    runs = [(silent, sum(1 for _ in run)) for silent, run in groupby(samples, key=lambda x: x == 0)]
    longest = max((length for silent, length in runs[1:-1] if silent), default=0)
    return 1000 * longest / RATE


def measure(axis: str, reference: Path, candidate: Path) -> float | None:
    if axis == "signal":
        try:
            validate_generated_wav(candidate)
        except ValueError:
            return 0
        return 1
    if axis in ("pause_ms", "gap_ms"):
        return internal_zero_ms(candidate) - internal_zero_ms(reference)
    metrics = assess(reference, candidate, judgments=[]).metrics
    if axis == "speed_factor":
        return 1 / metrics.duration_ratio if metrics.duration_ratio else None
    if axis == "pitch_semitones":
        return metrics.pitch_delta_semitones
    if axis == "level_db":
        return metrics.level_delta_db
    raise ValueError("Unknown axis")


def check(rows: list[dict], pairs: dict) -> list[dict]:
    expected = {(a, label) for a in AXES for label in ("accept", "reject")}
    if (
        len(rows) != len(expected)
        or {(r["axis"], r["expected"]) for r in rows} != expected
        or len({r["id"] for r in rows}) != len(rows)
    ):
        raise ValueError("Missing or duplicate controls")
    if len({(r["axis"], r["min"], r["max"]) for r in rows}) != len(AXES):
        raise ValueError("Different tolerances within an axis")
    result = []
    for row in rows:
        paths = pairs[row["edit"]]
        if [sha(p) for p in paths] != row["hashes"]:
            raise ValueError("Changed control audio")
        start = time.perf_counter()
        value = measure(row["axis"], *paths)
        duration = time.perf_counter() - start
        decision = (
            "unmeasurable"
            if value is None
            else ("accept" if row["min"] <= value <= row["max"] else "reject")
        )
        result.append(
            dict(
                id=row["id"],
                value=value,
                decision=decision,
                correct=decision == row["expected"],
                seconds=duration,
            )
        )
    return result


def signals(rows: list[dict], folder: Path) -> list[dict]:
    if len(rows) != 8 or {r["id"] for r in rows} != {f"scene-{i:02}" for i in range(1, 9)}:
        raise ValueError("Incomplete iteration panel")
    result = []
    for row in rows:
        for take, digest in zip(range(3), row["hashes"], strict=True):
            path = folder / f"{row['id']}-{take}.wav"
            if sha(path) != digest:
                raise ValueError("Changed generated audio")
            reason = None
            try:
                validate_generated_wav(path)
            except ValueError as exc:
                reason = str(exc)
            result.append(dict(file=path.name, sha256=digest, valid=reason is None, reason=reason))
    return result


def controls() -> list[dict]:
    key = json.loads(KEY.read_text())
    if key["source_sha256"] != sha(FIX / "retakes/panel.json"):
        raise ValueError("Retake panel changed")
    with tempfile.TemporaryDirectory() as tmp:
        return check(key["cases"], materialize(Path(tmp)))


def run() -> dict:
    iteration = json.loads(ITERATION.read_text())
    if iteration["panel"] != sha(FIX / "iteration076.json"):
        raise ValueError("Iteration panel changed")
    takes = signals(iteration["cases"], FIX / "iteration076")
    results = controls()
    return dict(
        key_sha256=sha(KEY),
        iteration_sha256=sha(ITERATION),
        controls=results,
        signals=takes,
        correct=sum(c["correct"] for c in results),
        signal_passes=sum(c["valid"] for c in takes),
        mean_measurement_ms=sum(c["seconds"] for c in results) * 1000 / len(results),
    )


if __name__ == "__main__":
    data = run()
    if not REPORT.exists():
        REPORT.write_text(json.dumps(data, indent=2) + "\n")
    saved = json.loads(REPORT.read_text())
    for row in (data, saved):
        del row["mean_measurement_ms"]
        for control in row["controls"]:
            del control["seconds"]
    if saved != data:
        raise ValueError("Technical benchmark replay diverged")
    print(f"{data['correct']}/12 controls matched, {data['signal_passes']}/24 signal checks passed")
