"""Paired natural-language and inline acting cues on the same new scripts."""

import argparse
import fcntl
from unittest.mock import patch

import emotion081 as old
import listen081 as panel

cast = old.cast
OUT = cast.ROOT / "output/evals/audio082"
MEDIA = cast.FIX / "emotion082"
REPORT = cast.ROOT / "benchmarks/results/emotion082.json"
ROSTER = [(m, v) for m in old.ENGINES for v in (cast.OR | cast.DIRECT)[m]]
LINES = [
    ("There you are.", "I thought you were going home."),
    ("You found it.", "I left it right there."),
    ("Oh, it's you.", "I didn't hear the door."),
]
TONES = ["terrified", "sarcastic", "irritated"]
LABELS = {**old.LABELS, "relieved": "Relieved"}
NOTES = {
    "terrified": (
        "The intruder who threatened you is back.",
        "Terror catches your breath. Struggle to get the last words out.",
        "terrified, trembling voice",
        "terrified gasp, frozen in fear",
        "voice shaking, barely able to speak",
        "Cut off your first breath. Stay in danger through the last word. "
        "Let the second phrase shake and stall. No release or relief.",
    ),
    "sarcastic": (
        "Your boastful colleague has just stated the obvious.",
        "Make the first remark mock admiration. Land a dry sarcastic sting at the end.",
        "sarcastic, mocking surprise",
        "exaggerated mock admiration",
        "dry sarcasm, pointed emphasis",
        "Overplay the first remark as if impressed, pause, then drop "
        "into a dry cutting finish. Make the joke audible without a friendly smile.",
    ),
    "irritated": (
        "An unwelcome visitor has interrupted your work again.",
        "Stay outwardly courteous. Let a flash of irritation show near the end.",
        "polite, thinly veiled irritation",
        "forced polite smile",
        "still polite, irritation leaks through",
        "Start with a gracious smile. Briefly tighten your jaw and "
        "clip a stressed syllable late in the line. Keep the polite surface intact.",
    ),
    "neutral": (
        "An ordinary conversation.",
        "Speak naturally without strong emotion.",
        "neutral, conversational",
        "",
        "",
        "",
    ),
}
KEYS = [f"{arm}-{k}" for arm in ("short", "rich") for k in TONES] + ["neutral"]


def script(i, key):
    if key == "neutral":
        return ("The meeting is upstairs.", "It starts at ten.")
    return LINES[(TONES.index(key.split("-")[1]) + i // 2 + i % 2) % 3]


def render(model, voice, tone):
    context, direction, tag, start, end, extra = config(tone)
    if model == cast.GOOGLE:
        return cast.direct(model, voice, old.LINE, " ".join([context, direction, extra]).strip())
    text = old.LINE
    if extra:
        tag = start
        text = text.replace(". ", ". [" + end + "] ", 1)
        if "[" not in text:
            raise ValueError("Missing second cue")
    with patch.multiple(cast, BEATS=[(text, direction)], TAGS=[[tag], [tag]]):
        return old.routes.router(model, voice, text, direction)


def config(key):
    tone = key.split("-")[-1]
    note = NOTES[tone]
    return note if key.startswith("rich") else (*note[:3], "", "", "")


def generate(i, key, live):
    model, voice = ROSTER[i]

    with patch.multiple(
        old, LINE=" ".join(script(i, key)), NOTES={key: config(key)}, render=render
    ):
        old.generate(i, model, voice, key, live)


def coordinates():
    return patch.multiple(old, OUT=OUT, MEDIA=MEDIA, REPORT=REPORT)


def run(live, billing):
    OUT.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True)
    old.freeze(
        cast.FIX / "emotion082.json",
        dict(
            roster=ROSTER,
            lines=LINES,
            tones=TONES,
            notes=NOTES,
            labels=LABELS,
            assignments=[[script(i, k) for k in KEYS] for i in range(6)],
        ),
    )
    with (OUT / "lock").open("w") as lock, coordinates(), patch.object(cast.api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if billing:
            with patch.multiple(old, ENGINES=[m for m, v in ROSTER], NOTES=KEYS):
                panel.billing()
            return
        for i in range(len(ROSTER)):
            for k in KEYS[:: 1 if i % 2 == 0 else -1]:
                generate(i, k, live)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--billing", action="store_true")
    args = p.parse_args()
    run(args.live, args.billing)
