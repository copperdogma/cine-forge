"""Offline recognition score from tracked recordings, assignments and both frozen reviews."""

import argparse
import json
from pathlib import Path

import audience086 as trial


def read(path: Path):
    return json.loads(path.read_text())


def verify(rows, report, fixture, root):
    calls = report["calls"]
    if len(calls) != 24 or len({c["response_id"] for c in calls if c["response_id"]}) != 24:
        raise ValueError("Incomplete review receipts")
    for n, (row, (i, target)) in enumerate(zip(rows, fixture["order"], strict=True)):
        stem = trial.old.stem(i, target)
        source = report["records"][stem]
        actual = trial.cast.api.digest((root / source["file"]).read_bytes())
        if (row["group"], row["target"], row["path"], row["id"], source["sha256"]) != (
            i,
            target,
            source["file"],
            actual,
            actual,
        ):
            raise ValueError("Changed assignment or recording")
        for offset, name in enumerate(("astra", "neon")):
            c = calls[2 * n + offset]
            if c["model"] != fixture["judges"][offset] or row["judges"][name] != {
                "choice": c["choice"],
                "evidence": c["evidence"],
            }:
                raise ValueError("Changed review")
    summary = trial.score(rows)
    if summary != report["summary"]:
        raise ValueError("Changed score")
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--round", choices=("086", "087"), default="086")
    cohort = cli.parse_args().round
    rows = read(trial.RESULTS / f"listen{cohort}.json")
    summary = verify(
        rows,
        read(trial.RESULTS / f"perform{cohort}.json"),
        read(trial.cast.FIX / f"perform{cohort}.json"),
        trial.cast.ROOT,
    )
    if cohort == "087":
        clean = trial.clean_performances(rows)
        summary = {
            "all_recordings": summary,
            "dialogue_failures": len(rows) - len(clean),
            "intact_only": trial.recognition(clean),
        }
    print(json.dumps(summary, indent=2))
