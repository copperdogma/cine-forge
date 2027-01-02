"""Controlled counter-directions, using the 084 rubrics without exposing actor instructions."""

import argparse
import fcntl
from contextlib import contextmanager
from unittest.mock import patch

import listen084 as listener
import perform085 as e
import score084 as score


@contextmanager
def cohort():
    with (
        e.cohort(),
        patch.multiple(
            score, MEDIA=e.MEDIA, REPORT=e.REPORT, KINDS={**score.KINDS, "direction": e.SCENES}
        ),
    ):
        yield


def run(live):
    with (
        (e.OUT / "lock").open("w") as lock,
        cohort(),
        patch.multiple(listener.p.it.api, OUT=e.OUT, LONG_DIALOGUE_PAIR=True),
        patch.object(listener.p.it, "OUT", e.OUT),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        listener.run(live, "listen085.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    run(cli.parse_args().live)
