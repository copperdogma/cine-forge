"""Frozen single-line performance sweeps, one independent request per reading."""

import argparse
import fcntl
import json
import time
from unittest.mock import patch

import cast079 as cast
import routes079 as routes
from crossover080 import freeze

from cine_forge.ai.speech_quality import validate_generated_wav

OUT = cast.ROOT / "output/evals/audio081"
MEDIA = cast.FIX / "emotion081"
REPORT = cast.ROOT / "benchmarks/results/emotion081.json"
LINE = "Oh, you're here. I wasn't expecting you until tomorrow."
ENGINES = {
    "elevenlabs/eleven-v4": "sarah",
    "elevenlabs/eleven-v4-turbo": "sarah",
    cast.GOOGLE: "Kore",
}
# Label, dramatic situation, audible direction, native tag.
NOTES = {
    "delighted": (
        "Warm and delighted",
        "Your closest friend has come home early.",
        "Burst into delighted surprise, then welcome them with genuine warmth.",
        "delighted, warmly surprised",
    ),
    "bored": (
        "Dry and bored",
        "This is the fourth routine appointment of a long day.",
        "Sound dry, weary and bored. Make the effort of responding audible.",
        "dry, bored, weary",
    ),
    "aloof": (
        "Aloof",
        "Someone wants to make up after an argument. You want distance.",
        "Be cool and deliberately distant. Stay alert and withhold affection.",
        "cold, aloof, dismissive",
    ),
    "sarcastic": (
        "Sarcastic",
        "They are hours late, again. Tomorrow is a pointed exaggeration.",
        "Let the mock surprise turn into a sharp sarcastic dig on tomorrow.",
        "sarcastic, mocking surprise",
    ),
    "terrified": (
        "Terrified",
        "The person you escaped has found your hiding place.",
        "Let the shock catch your breath. You are terrified and struggling to speak.",
        "terrified, trembling voice",
    ),
    "furious": (
        "Furious but controlled",
        "Someone who betrayed you just walked into your office.",
        "Barely contain your fury. Let the anger cut through without shouting.",
        "seething, controlled anger",
    ),
    "heartbroken": (
        "Heartbroken",
        "Your former partner is here to collect the last of their belongings.",
        "Sound heartbroken. Your composure starts to break as the sentence ends.",
        "heartbroken, voice breaking",
    ),
    "deceptive": (
        "Nervously deceptive",
        "You were caught searching their desk and need an excuse.",
        "Bluff your way through an awkward lie. Let nervous hesitation give you away.",
        "nervous, awkwardly pretending",
    ),
    "irritated": (
        "Polite with irritation",
        "A difficult guest arrived a day early. You must be a gracious host.",
        "Keep the welcome polite throughout. Let a trace of irritation slip through at the end.",
        "polite, thinly veiled irritation",
    ),
    "afraid": (
        "Confident with fear",
        "A dangerous rival surprised you. You need them to think you are in control.",
        "Project calm confidence. Let one small breath or tremor betray the fear underneath.",
        "confident, barely hiding fear",
    ),
    "disappointed": (
        "Enthusiastic with disappointment",
        "A friend has interrupted your last evening alone. You want them to feel welcome.",
        "Greet them enthusiastically. Let a brief dip reveal disappointment, "
        "then recover the smile.",
        "enthusiastic, masking disappointment",
    ),
    "flat": (
        "Flat or emotionless",
        "A sound check.",
        "Read mechanically with no feeling, inflection or reaction.",
        "monotone, emotionless",
    ),
    "neutral": (
        "Neutral reference",
        "A routine exchange at work.",
        "Use your ordinary conversational voice. No strong emotion.",
        "neutral, conversational",
    ),
}
LABELS = {
    **{k: v[0] for k, v in NOTES.items() if k != "neutral"},
    "other": "Something else",
    "unclear": "Unclear",
}
TONES = list(NOTES)[:11]
FIX = cast.FIX / "emotion081.json"


def stem(idx, tone):
    return f"engine{idx}-{tone}"


def render(model, voice, tone):
    _, context, direction, tag = NOTES[tone]
    if model == cast.GOOGLE:
        return cast.direct(model, voice, LINE, context + " " + direction)
    with patch.multiple(cast, BEATS=[(LINE, direction)], TAGS=[[tag], [tag]]):
        return routes.router(model, voice, LINE, direction)


def generate(i, model, voice, tone, live):
    name = stem(i, tone)
    path = OUT / (name + ".json")
    raw = OUT / (name + ".bin")
    dest = MEDIA / (name + ".wav")
    config = dict(model=model, voice=voice, line=LINE, note=list(NOTES[tone]))
    if live and not path.exists():
        maximum = 0.31 if model == cast.GOOGLE else 0.04
        cast.api.reserve(name, maximum, config)
        d = json.loads(path.read_text())
        start = time.monotonic()
        data, meta = render(model, voice, tone)
        if not 0 < meta["cost_usd"] <= maximum or model != meta["model"]:
            raise ValueError("Unverified render")
        with raw.open("xb") as f:
            f.write(data)
        d.update(
            meta=meta,
            sha=cast.api.digest(data),
            seconds=time.monotonic() - start,
            exposure=meta["cost_usd"],
        )
        path.write_text(json.dumps(d))
    d = json.loads(path.read_text())
    if any(d[k] != v for k, v in config.items()) or d["sha"] != cast.api.digest(raw.read_bytes()):
        raise ValueError("Source drift")
    tmp = OUT / (name + ".wav")
    cast.scale(cast.audio(raw.read_bytes()), tmp, -26)
    validate_generated_wav(tmp)
    if not dest.exists():
        dest.write_bytes(tmp.read_bytes())
    if dest.read_bytes() != tmp.read_bytes():
        raise ValueError("Audio drift")
    print(name, "verified", flush=True)


def run(live):
    OUT.mkdir(parents=True, exist_ok=True)
    MEDIA.mkdir(exist_ok=True)
    freeze(FIX, dict(engines=ENGINES, line=LINE, notes=NOTES, labels=LABELS))
    with (OUT / "lock").open("w") as lock, patch.object(cast.api, "OUT", OUT):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for i, (model, voice) in enumerate(ENGINES.items()):
            for tone in NOTES:
                generate(i, model, voice, tone, live)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    run(cli.parse_args().live)
