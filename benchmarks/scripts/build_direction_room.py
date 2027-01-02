"""Build the second blind audition from the frozen direction panel and verified judgments."""

import argparse
from pathlib import Path

from audio_listener import digest
from build_audition import RESULTS, ROOT, opinion, read, render_room
from director_listening import FIX, MODELS

HOME = ROOT / "output/evals/director-audition075"


def pairs(panel, report, audio):
    cases = panel["cases"]
    expected = {(c["id"], m) for c in cases for m in MODELS}
    reviews = {(r["id"], r["model"]): r for r in report["results"]}
    if (
        not cases
        or len(expected) != len(cases) * len(MODELS)
        or reviews.keys() != expected
        or len(reviews) != len(report["results"])
    ):
        raise ValueError("Missing, repeated, or unexpected judgment")
    for case in cases:
        name = case["id"]
        paths = [audio / f"{name}-{i}.wav" for i in range(2)]
        if [digest(f.read_bytes()) for f in paths] != case["hashes"]:
            raise ValueError(f"Audio differs from judged pair {name}")
        line, brief = case["line"], case["brief"]
        yield dict(
            id=name,
            group="Direction",
            files=paths,
            line=line,
            brief=brief,
            axis=case["axis"],
            truth=case["truth"],
            source=case["source"],
            expected=case["expected"],
            reviews=[opinion(m, reviews[name, m], "direction") for m in MODELS],
            judgeBrief=f"First is the reference. Second is the retake. Line: {line} {brief}",
        )


def build(home, audio):
    key = FIX / "listening075.json"
    panel = read(key)
    report = read(RESULTS / key.name)
    if report["panel"] != digest(key.read_bytes()):
        raise ValueError("Judgments belong to a different panel")
    rows = list(pairs(panel, report, audio))
    render_room(home, [rows], {"direction": panel["prompt"]}, blind_first=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", default=HOME, type=Path)
    parser.add_argument("--audio", default=Path("/tmp/cf075"), type=Path)
    args = parser.parse_args()
    build(args.home, args.audio)
