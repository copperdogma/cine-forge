"""No network. Validate blind scoring boundaries and selection contract."""

import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.unit


@pytest.fixture
def calibration(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "benchmarks/scripts"))
    return importlib.import_module("calibration076")


def test_selection_keeps_original_if_better(calibration):
    select = importlib.import_module("iteration076").select
    good = dict(decision="accept", acting=4)
    uncertain = dict(decision="unsure", acting=5)
    bad = dict(decision="reject", acting=5)
    assert select([good, bad, uncertain], 1) == 0
    assert select([bad, uncertain, good], 1) == 2
    assert select([good, good, good], 1) == 1
    assert select([bad, uncertain, bad], 0) == 1
    assert select([bad, good, good], 0) == 1


@pytest.mark.parametrize("task", ["perception", "compliance", "artistry"])
def test_private_labels_not_in_judge_requests(calibration, task):
    panel, _ = calibration.freeze(task)
    assert len(panel["cases"]) == 8
    for row in panel["cases"]:
        assert set(row) == {"id", "axis", "brief", "hashes"}
        assert len(row["hashes"]) == (1 if task == "artistry" else 2)
        assert row["id"] not in row["brief"]
    ratings = {
        r["id"]: SimpleNamespace(revealed=False, blind_call="reject", preference=4)
        for r in panel["cases"]
    }
    session = SimpleNamespace(panel=calibration.SESSION, revision=165, ratings=ratings)
    expected = "accept" if task == "artistry" else "reject"
    assert set(calibration.labels(panel, session).values()) == {expected}
    session.revision = 166
    with pytest.raises(ValueError, match="snapshot"):
        calibration.labels(panel, session)


def test_no_partial_or_duplicate_scores(calibration):
    data, sha = calibration.freeze("perception")
    rows = [
        dict(id=c["id"], model=m, response_id=c["id"] + m, decision="unsure")
        for c in data["cases"]
        for m in calibration.MODELS
    ]
    result = dict(panel=sha, results=rows)
    assert len(calibration.verify(data, sha, result)) == 2
    with pytest.raises(ValueError, match="Incomplete"):
        calibration.verify(data, sha, dict(result, results=rows[:-1]))
    rows[0]["response_id"] = rows[1]["response_id"]
    with pytest.raises(ValueError, match="duplicate"):
        calibration.verify(data, sha, result)


def test_full_three_take_panel_fits_prepaid_audio_budget(calibration, tmp_path):
    import wave

    files = []
    for i, length in enumerate((2.95, 9.5, 4.5)):
        p = tmp_path / f"clip{i}.wav"
        with wave.open(str(p), "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(round(length * 24000) * 2))
        files.append(p)
    _, _, reserve, _ = calibration.api.prepare(
        calibration.NEON, files, "Compare these three takes."
    )
    assert reserve == 4096 * 18 / 1e6
    with pytest.raises(ValueError, match="budget"):
        calibration.api.prepare(calibration.NEON, [files[1]] * 3, "Too long")


def test_complete_directed_revisions_and_selection_chain(calibration):
    report = importlib.import_module("report_iteration076")
    result = report.audit()
    assert result["requests"] == 56 and result["scenes"] == 8
    assert 0 < result["initial_cost"] < result["cost"] < 5
    panel = report.json.loads((report.FIX / "iteration076.json").read_text())
    row = report.json.loads(report.RESULT.read_text())["cases"][0]
    original = row["selected"]
    row["selected"] = (original + 1) % 3
    with pytest.raises(ValueError, match="Winner"):
        report.check(row, panel["cases"][0])
    row["selected"] = original
    row["voices"][1]["direction"] = row["brief"]
    with pytest.raises(ValueError, match="chain"):
        report.check(row, panel["cases"][0])
