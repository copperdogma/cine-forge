"""Independent actor briefs paired with frozen director briefs for audition 085."""

import argparse
import fcntl
import random
from contextlib import contextmanager
from unittest.mock import patch

import perform084 as base
from perform084 import cast, old, panel

OUT = cast.ROOT / "output/evals/audio085"
MEDIA = cast.FIX / "perform085"
REPORT = cast.ROOT / "benchmarks/results/perform085.json"
ROSTER = [
    (m, v)
    for (m, _), v in zip(
        base.ROSTER, ["george", "daniel", "sarah", "alice", "Kore", "Aoede"], strict=True
    )
]
LINES = [
    "The delivery is at the side entrance. There's a second box on the step with a "
    "piece of paper taped to it.",
    "They've moved the table over by the window. There are still four places on "
    "each side and one at the end.",
    "I checked the recording this morning. The first few seconds are just the "
    "sound of someone walking across the room.",
]
SCENES = {
    "signal": (
        "There it is again. Three quick flashes and then a long one. Get the "
        "children up and meet me at the truck.",
        "You've spotted the warning signal. Your partner is trying to keep the children asleep.",
        "Start in a tense whisper. Turn urgent and decisive on the last "
        "instruction without raising your voice.",
        "tense, whispering",
        "urgent, firm whisper",
    ),
    "garden": (
        "I thought that was the last of them. Look under that leaf by your thumb. "
        "There's a whole row of little green ones.",
        "You're helping a small child find the first peas of spring.",
        "Speak gently to the child. Let a little burst of shared wonder escape at the discovery.",
        "gentle, encouraging a child",
        "delighted, a little laugh of wonder",
    ),
    "station": (
        "I took the early train so I could get here before you left. I even packed "
        "a lunch for the two of us.",
        "Your best friend has already gone. You're leaving a message after seeing "
        "the empty platform.",
        "Try to sound matter-of-fact. Let your composure crack as you mention lunch.",
        "trying to sound composed",
        "voice breaking with grief",
    ),
    "chair": (
        "Take the chair by the door. I'll pour us both a drink and then you can "
        "tell me exactly where you were last night.",
        "You suspect the visitor betrayed you. You want them to admit it.",
        "Offer a smooth welcome. Let the last question turn cold and quietly threatening.",
        "suave, welcoming",
        "cold, quietly menacing",
    ),
    "audition": (
        "They asked me to do it again. Then the whole room stood up and started "
        "clapping. I have to go back on Monday.",
        "You just got your first big break and are calling your closest friend.",
        "Start in stunned disbelief. By Monday you can barely contain your excitement.",
        "stunned, disbelieving",
        "laughing with excitement",
    ),
    "cup": (
        "That was my grandmother's cup. She kept it on the shelf above the stove. "
        "Could you give me a minute with the pieces?",
        "A frightened child has broken something precious. You want to spare them any blame.",
        "Let sadness show while remembering her, then make the request tender and reassuring.",
        "wistful, grieving",
        "gentle, reassuring a child",
    ),
}
ALTERNATES = {
    "signal": (
        "loud, commanding",
        "shouting orders",
        "Sound the alarm loudly and shout the final command.",
    ),
    "garden": (
        "detached, distracted",
        "flat, bored",
        "Stay bored throughout as if reading a list to yourself.",
    ),
    "station": (
        "upbeat, chatting",
        "amused chuckle",
        "Sound thrilled about the trip and amused about the lunch.",
    ),
    "chair": (
        "welcoming",
        "warm, genuinely curious",
        "Stay kind and genuinely curious through the final question.",
    ),
    "audition": (
        "anxious",
        "dreading Monday",
        "Keep the tension building. You dread returning on Monday.",
    ),
    "cup": (
        "grieving",
        "sharp and accusatory",
        "Start sadly, then turn sharply on the child with blame.",
    ),
}
PAIRS = [
    (
        (
            "I've put the spare batteries in the top drawer. They should last us "
            "through the weekend.",
            "relaxed, conversational",
        ),
        (
            "Wait for me at the bend in the road. If you see lights behind you, keep moving.",
            "hushed, breathless urgency",
        ),
    ),
    (
        (
            "There's a row of shops just past the bridge. I think the bakery is still open.",
            "casual, friendly",
        ),
        (
            "I waited outside that building for six hours. Nobody even came down "
            "to tell me it was over.",
            "seething, contained anger",
        ),
    ),
    (
        (
            "The last time I was here there was a piano where that bookcase is now.",
            "quietly nostalgic",
        ),
        (
            "We made it! Look at the view from up here. You can see the whole valley.",
            "joyful, laughing",
        ),
    ),
]
KEYS = [*base.RANGE, *SCENES, "opening", "return"]


def alternative(i, key):
    return key in SCENES and (list(SCENES).index(key) + i // 2 + i % 2) % 2 == 1


def script(i, k):
    if k in SCENES and alternative(i, k):
        return SCENES[k][0], ALTERNATES[k]
    return original(i, k)


original = base.script


@contextmanager
def cohort():
    contract = old.routes.load_contract()
    for idx in (0, 2):
        contract[ROSTER[idx][0]]["voices"] = [v for _, v in ROSTER[idx : idx + 2]]
    with (
        patch.multiple(
            base,
            OUT=OUT,
            MEDIA=MEDIA,
            REPORT=REPORT,
            ROSTER=ROSTER,
            LINES=LINES,
            SCENES=SCENES,
            PAIRS=PAIRS,
            KEYS=KEYS,
            script=script,
        ),
        patch.object(old.routes, "load_contract", return_value=contract),
        base.coordinates(),
    ):
        yield


def run(live, billing):
    OUT.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True)
    order = [(i, k) for i in range(len(ROSTER)) for k in KEYS]
    random.Random(85085).shuffle(order)
    with cohort(), (OUT / "lock").open("w") as lock, patch.object(cast.api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old.freeze(
            cast.FIX / "perform085.json",
            dict(
                roster=ROSTER,
                lines=LINES,
                labels=base.LABELS,
                emotions=base.RANGE,
                scenes=SCENES,
                pairs=PAIRS,
                order=order,
                alternates=ALTERNATES,
                assigned={old.stem(i, k): script(i, k) for i, k in order},
            ),
        )
        if billing:
            with patch.multiple(old, ENGINES=[m for m, v in ROSTER], NOTES=KEYS):
                panel.billing()
            return
        for i, k in order:
            base.generate(i, k, live)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--billing", action="store_true")
    args = cli.parse_args()
    run(args.live, args.billing)
