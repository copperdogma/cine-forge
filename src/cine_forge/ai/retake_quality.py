"""Compare normalized, isolated takes of the same line without spending or selecting.

Only an unusable candidate signal warrants a retry recommendation. The other
limits are deliberately broad prompts for human review. Whole-take RMS includes
pauses and does not measure perceived loudness. Median pitch can miss a local
change or reflect different phrasing, as in listening pilot 072.
"""

import math
import struct
import wave
from pathlib import Path

from cine_forge.ai.speech_quality import validate_generated_wav
from cine_forge.ai.voice_pitch import pitch
from cine_forge.schemas.retake_quality import ListeningOpinion, RetakeMetrics, RetakeReview


def _measure(path: Path) -> tuple[float, float, float | None]:
    validate_generated_wav(path)
    with wave.open(str(path), "rb") as audio:
        count = audio.getnframes()
        duration = count / audio.getframerate()
        energy = 0
        while block := audio.readframes(8192):
            energy += sum(x * x for (x,) in struct.iter_unpack("<h", block))
    level = 10 * math.log10(energy / (count * 32768**2))
    hz = None
    # This estimator tracks a short utterance in memory, never a whole scene.
    if duration <= 30:
        try:
            hz = pitch(path)
        except ValueError:
            pass  # Whispered and unvoiced takes may have no measurable fundamental.
    return duration, level, hz


def _compare(metrics: RetakeMetrics, reference: Path | None) -> list[str]:
    if reference is None:
        return ["No reference take is available for comparison."]
    try:
        duration, level, hz = _measure(reference)
    except (ValueError, OSError, EOFError, wave.Error):
        return ["The reference take is unavailable or has an unusable signal."]
    metrics.reference_duration_seconds = duration
    metrics.reference_level_dbfs = level
    metrics.reference_pitch_hz = hz
    assert metrics.duration_seconds is not None and metrics.level_dbfs is not None
    metrics.duration_ratio = metrics.duration_seconds / duration
    metrics.level_delta_db = metrics.level_dbfs - level
    reasons = []
    if not 0.5 < metrics.duration_ratio < 2:
        reasons.append(f"Duration is {metrics.duration_ratio:.2f}× the reference. Check timing.")
    if abs(metrics.level_delta_db) >= 6:
        reasons.append(f"RMS level changed by {metrics.level_delta_db:+.1f} dB. Check volume.")
    if hz is None or metrics.pitch_hz is None:
        reasons.append("Pitch change could not be measured reliably.")
        return reasons
    delta = metrics.pitch_delta_semitones = 12 * math.log2(metrics.pitch_hz / hz)
    target = metrics.requested_semitones
    if target is not None:
        # Allow normal variation across readings. A change in the wrong
        # direction, no discernible movement or a gross overshoot needs review.
        if abs(delta - target) > max(1.0, abs(target) / 2) or (
            abs(target) >= 0.5 and math.copysign(1, target) * delta < 0.25
        ):
            reasons.append(
                f"Median pitch changed by {delta:+.2f} semitones for a {target:+g} request."
            )
    elif abs(delta) >= 9:
        reasons.append(f"Large median pitch change of {delta:+.2f} semitones. Check the voice.")
    return reasons


def _listen(judgments: list[ListeningOpinion]) -> list[str]:
    reasons = []
    if len({item.model.casefold() for item in judgments}) < 2:
        reasons.append("Fewer than two distinct listeners supplied evidence.")
    decisions = {item.decision for item in judgments}
    if len(decisions) > 1:
        reasons.append("The listeners disagree. Review their evidence.")
    elif "unsure" in decisions:
        reasons.append("Listening evidence is uncertain.")
    elif "reject" in decisions:
        reasons.append("Listeners raised concerns. Review the performance before deciding.")
    return reasons


def assess(
    reference: Path | None,
    candidate: Path,
    *,
    pitch_step: float | None = None,
    judgments: list[ListeningOpinion],
) -> RetakeReview:
    """Triage measured signal and supplied listener evidence. Pitch steps are semitones."""
    metrics = RetakeMetrics(requested_semitones=pitch_step)
    try:
        metrics.duration_seconds, metrics.level_dbfs, metrics.pitch_hz = _measure(candidate)
    except ValueError as exc:
        return RetakeReview(
            action="retry", reasons=[str(exc)], metrics=metrics, judgments=judgments
        )
    reasons = _compare(metrics, reference) + _listen(judgments)
    return RetakeReview(
        action="review" if reasons else "pass",
        reasons=reasons,
        metrics=metrics,
        judgments=judgments,
    )
