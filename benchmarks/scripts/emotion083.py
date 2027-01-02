"""Move one cue, preserving both cue strings, the speaker and all spoken text."""

import argparse
import fcntl
import random
from unittest.mock import patch

import emotion082 as prior
from emotion082 import cast, old, panel

OUT = cast.ROOT / "output/evals/audio083"
MEDIA = cast.FIX / "emotion083"
REPORT = cast.ROOT / "benchmarks/results/emotion083.json"
ROSTER = prior.ROSTER[:4]
ARMS = ("front", "middle")
LABELS = {
    "warm": "Warm",
    "delighted": "Delighted",
    "surprised": "Surprised",
    "relieved": "Relieved",
    "amused": "Amused",
    "sarcastic": "Sarcastic",
    "aloof": "Aloof",
    "bored": "Bored",
    "irritated": "Irritated",
    "angry": "Angry",
    "nervous": "Nervous",
    "afraid": "Afraid",
    "sad": "Sad",
    "disappointed": "Disappointed",
    "other": "Something else",
    "flat": "No discernible emotion",
    "unclear": "Unclear",
}
SCENES = {
    "station": (
        "sarcastic",
        "Your teammate arrives after you have finished the entire job.",
        "Start with exaggerated gratitude. Let the last remark land as a dry sarcastic jab.",
        "Well, I have to say it's a good thing you managed to get here when you did,",
        "because I was just about to put the last chair away all by myself.",
    ),
    "cake": (
        "sarcastic",
        "Someone who did none of the work is taking credit.",
        "Offer mock admiration. Finish with a dry sarcastic dig.",
        "That's quite an achievement. You really ought to tell everyone how you managed it.",
        "I spent all night in the kitchen and I still couldn't get the box open quite like that.",
    ),
    "keys": (
        "irritated",
        "A guest who keeps losing the keys asks again.",
        "Remain gracious. Let irritation briefly slip through near the end.",
        "Of course I can get you another set from the desk downstairs,",
        "and if you leave them in the little bowl by the door this time "
        "we'll both know where to look.",
    ),
    "coffee": (
        "irritated",
        "A visitor interrupts your lunch for the third time.",
        "Keep a polite welcome. Let a trace of irritation escape in the final phrase.",
        "Come on in and take a seat by the window. There's still some coffee in the pot.",
        "I'll just put my lunch back in the fridge for a little while longer.",
    ),
}
KEYS = [f"{a}-{s}" for a in ARMS for s in SCENES] + ["neutral"]


def parts(key):
    if key == "neutral":
        return "The parcel arrived this morning. I left it on the table beside the window.", (
            "neutral, conversational",
            "",
            "",
        )
    arm, name = key.split("-")
    tone, _, _, first, last = SCENES[name]
    a, b = prior.NOTES[tone][3:5]
    return first + " " + last, (a, b, arm)


def render(model, voice, key):
    line, (first, second, arm) = parts(key)
    if arm == "middle":
        start, end = SCENES[key.split("-")[1]][3:]
        line = f"{start} [{second}] {end}"
    elif second:
        first += f"] [{second}"
    with patch.multiple(cast, BEATS=[(line, "")], TAGS=[[first], [first]]):
        return old.routes.router(model, voice, line, "")


def coordinates():
    return patch.multiple(old, OUT=OUT, MEDIA=MEDIA, REPORT=REPORT)


def run(live, billing):
    OUT.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True)
    order = [(i, k) for i in range(len(ROSTER)) for k in KEYS]
    random.Random(83083).shuffle(order)
    old.freeze(
        cast.FIX / "emotion083.json",
        dict(
            roster=ROSTER,
            scenes=SCENES,
            labels=LABELS,
            prompts={k: parts(k) for k in KEYS},
            order=order,
        ),
    )
    with (OUT / "lock").open("w") as lock, coordinates(), patch.object(cast.api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if billing:
            with patch.multiple(old, ENGINES=[m for m, v in ROSTER], NOTES=KEYS):
                panel.billing()
            return
        for i, key in order:
            line, note = parts(key)
            with patch.multiple(old, LINE=line, NOTES={key: note}, render=render):
                old.generate(i, *ROSTER[i], key, live)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--billing", action="store_true")
    args = cli.parse_args()
    run(args.live, args.billing)
