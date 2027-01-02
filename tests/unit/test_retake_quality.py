"""Deterministic controls for advisory retake triage. No listening service calls."""

import math

import pytest

from cine_forge.ai.retake_quality import assess
from cine_forge.schemas.retake_quality import ListeningOpinion, RetakeReview
from tests.unit.test_measure_voice_pitch import _tone
from tests.unit.test_speech_quality import _tone as pure
from tests.unit.test_speech_quality import _wav

pytestmark = pytest.mark.unit


def _opinion(model, decision="accept"):
    return ListeningOpinion(model=model, decision=decision, evidence="Lift on the last word.")


BOTH = [_opinion("first"), _opinion("second")]


@pytest.fixture
def original(tmp_path):
    return _tone(tmp_path / "base.wav", 150, 24000)


def test_two_semitones_with_stable_level_and_timing(original, tmp_path):
    raised = _tone(tmp_path / "raised.wav", 150 * 2 ** (2 / 12), 24000)
    report = assess(original, raised, pitch_step=2, judgments=BOTH)
    assert report.action == "pass" and not report.reasons
    assert report.metrics.duration_seconds == report.metrics.reference_duration_seconds == 1
    assert report.metrics.duration_ratio == 1
    assert report.metrics.pitch_delta_semitones == pytest.approx(2, abs=0.04)
    assert report.metrics.level_delta_db == pytest.approx(0, abs=0.05)
    assert RetakeReview.model_validate(report.model_dump(mode="json")) == report


@pytest.mark.parametrize("shift", [0, -2, 7.21, 12])
def test_unanimous_acceptance_cannot_override_wrong_pitch_step(original, tmp_path, shift):
    # Pilot 072 listeners both accepted a +7.21 semitone shift for a +2 request.
    take = _tone(tmp_path / "take.wav", 150 * 2 ** (shift / 12), 24000)
    report = assess(original, take, pitch_step=2, judgments=BOTH)
    assert report.action == "review"
    assert report.judgments == BOTH
    assert any("pitch" in reason for reason in report.reasons)


@pytest.mark.parametrize(
    "judgments",
    [
        [],
        BOTH[:1],
        BOTH[:1] * 2,
        [_opinion("first", "unsure"), BOTH[1]],
        [_opinion("first", "reject"), BOTH[1]],
        [_opinion("first", "reject"), _opinion("second", "reject")],
    ],
)
def test_listener_evidence_alone_cannot_trigger_retry(original, judgments):
    report = assess(original, original, judgments=judgments)
    assert report.action == "review" and report.reasons
    assert report.judgments == judgments


def test_gain_is_measured_independently_of_pitch(original, tmp_path):
    louder = _tone(tmp_path / "louder.wav", 150, 24000, gain=10000)
    report = assess(original, louder, judgments=BOTH)
    assert report.action == "review"
    assert report.metrics.level_delta_db == pytest.approx(20 * math.log10(2), abs=0.01)
    assert report.metrics.pitch_delta_semitones == pytest.approx(0, abs=0.01)


def test_missing_and_unusable_reference_cannot_condemn_a_good_candidate(original, tmp_path):
    silence = _tone(tmp_path / "silence.wav", 0, 24000)
    for reference in (None, silence, tmp_path / "gone.wav"):
        report = assess(reference, original, pitch_step=2, judgments=BOTH)
        assert report.action == "review"
        assert report.metrics.pitch_delta_semitones is None
        assert report.metrics.pitch_hz == pytest.approx(150, abs=1)


@pytest.mark.parametrize("hz", [0, 2500])
def test_broken_signal_warrants_retry_even_with_agreement(original, tmp_path, hz):
    broken = _wav(tmp_path, pure(hz, 120))
    report = assess(original, broken, judgments=BOTH)
    assert report.action == "retry" and report.reasons
    assert report.judgments == BOTH
    assert report.metrics.pitch_delta_semitones is None


def test_abrupt_timing_change_is_review_only(original, tmp_path):
    short = _wav(tmp_path, pure(150, 5000, duration=0.4))
    report = assess(original, short, judgments=BOTH)
    assert report.action == "review"
    assert report.metrics.duration_ratio == pytest.approx(0.4)
    assert any("Duration" in reason for reason in report.reasons)


def test_short_unvoiced_take_has_no_reliable_pitch(original, tmp_path):
    brief = _wav(tmp_path, pure(150, 5000, duration=0.05))
    report = assess(original, brief, pitch_step=2, judgments=BOTH)
    assert report.action == "review"
    assert report.metrics.pitch_hz is None
    assert report.metrics.pitch_delta_semitones is None
    assert any("Pitch" in reason for reason in report.reasons)
