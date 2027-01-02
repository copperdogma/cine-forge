"""Independent range, direction and continuity recordings with a shared reservation ledger."""

import argparse
import fcntl
import random
from unittest.mock import patch

import emotion082 as prior
from emotion082 import cast, old, panel
from emotion083 import LABELS

OUT = cast.ROOT / "output/evals/audio084"
MEDIA = cast.FIX / "perform084"
REPORT = cast.ROOT / "benchmarks/results/perform084.json"
ROSTER = prior.ROSTER
LINES = [
    "There's a blue car by the gate. I can see two people in the front and someone "
    "getting out of the back.",
    "I spoke to Morgan this morning. They're going to leave the envelope at the "
    "front desk for us to collect on Friday.",
    "The boat is coming around the point. If you stand over here you can see the name on the side.",
]
RANGE = {
    "delighted": ("strong", "bursting with joy, laughing with delight"),
    "afraid": ("strong", "terrified, shaking with fear, struggling to breathe"),
    "angry": ("strong", "furious, voice rising with anger"),
    "sad": ("strong", "heartbroken, almost crying"),
    "bored": ("moderate", "bored and distracted, going through the motions"),
    "nervous": ("subtle", "outwardly casual with a faint nervous hesitation"),
}
SCENES = {
    "radio": (
        "I'm still here. Put your hand on the wall and follow it all the way down "
        "to the stairs. I'll meet you at the bottom.",
        "You're guiding your child out of a smoky building by phone.",
        "Steady the child with quiet, clear instructions. Let your own fear slip "
        "out briefly on the last promise.",
        "softly reassuring a child, clear and calm",
        "strained promise, faint tremor",
    ),
    "result": (
        "They read the list twice. When they got to the last page I started "
        "putting my coat on. Then they called my name.",
        "You're telling your sister how you won a place in the orchestra.",
        "Start resigned to losing. Pause before the last sentence and let the joy burst through.",
        "resigned, quietly disappointed",
        "pause, sudden delighted disbelief",
    ),
    "cover": (
        "The meeting went very well. We spent forty minutes deciding where to sit. "
        "Next week we might even get around to opening the folder.",
        "You and an exhausted colleague are sharing a private joke after an endless meeting.",
        "Play it completely straight and conversational. Let the words carry the "
        "joke without a wink or punchline emphasis.",
        "low key, conversational, sincere deadpan",
        "",
    ),
}
PAIRS = [
    (
        (
            "The north entrance is open now. Leave your bikes by the fence and "
            "come through in pairs.",
            "matter of fact",
        ),
        (
            "I looked down and the entire floor was gone. I could see the river "
            "right between my feet.",
            "shaken, breathless",
        ),
    ),
    (
        (
            "Hold still for a second. You've got a little bit of paint just under your ear.",
            "gentle, affectionate",
        ),
        (
            "I gave you the address three times. How am I supposed to get across "
            "town in ten minutes?",
            "frustrated, impatient",
        ),
    ),
    (
        (
            "We can try the other path after lunch. It should be dry enough by then.",
            "quiet, reflective",
        ),
        (
            "I got the part! They're flying me out on Sunday and we start "
            "rehearsing first thing Monday morning.",
            "ecstatic",
        ),
    ),
]
KEYS = [*RANGE, *SCENES, "opening", "return"]


def script(i, k):
    if k in RANGE:
        return LINES[i % 3], (RANGE[k][1], "", "")
    if k in SCENES:
        line, context, direction, first, last = SCENES[k]
        return line, (first, last, context + " " + direction)
    line, cue = PAIRS[i // 2][int(k == "return")]
    return line, (cue, "", "")


def render(i, k):
    model, voice = ROSTER[i]
    line, (cue, last, brief) = script(i, k)
    if model == cast.GOOGLE:
        return cast.direct(model, voice, line, brief or cue)
    if last:
        a, b = line.rsplit(". ", 1)
        line = f"{a}. [{last}] {b}"
    with patch.multiple(cast, BEATS=[(line, "")], TAGS=[[cue], [cue]]):
        return old.routes.router(model, voice, line, "")


def coordinates():
    return patch.multiple(old, OUT=OUT, MEDIA=MEDIA, REPORT=REPORT)


def generate(i, k, live):
    line, note = script(i, k)

    def perform(m, v, key):
        return render(i, key)

    with patch.multiple(old, LINE=line, NOTES={k: note}, render=perform):
        old.generate(i, *ROSTER[i], k, live)


def run(live, billing):
    OUT.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True)
    order = [(i, k) for i in range(len(ROSTER)) for k in KEYS]
    random.Random(84084).shuffle(order)
    old.freeze(
        cast.FIX / "perform084.json",
        dict(
            roster=ROSTER,
            lines=LINES,
            labels=LABELS,
            emotions=RANGE,
            scenes=SCENES,
            pairs=PAIRS,
            order=order,
        ),
    )
    with (OUT / "lock").open("w") as lock, coordinates(), patch.object(cast.api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if billing:
            with patch.multiple(old, ENGINES=[m for m, v in ROSTER], NOTES=KEYS):
                panel.billing()
            return
        for i, k in order:
            generate(i, k, live)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--billing", action="store_true")
    args = cli.parse_args()
    run(args.live, args.billing)
